# Findings

Marked **(console)** when seen in a log from the console, **(code)** when read from a game's or the system's code on the PC,
**(guess)** when neither.

## The console and the host

- System 20.0.0, kaiHEN 20261202.1. The only host is Civilization VII (`0100c3601518c000`, a Switch 1 title), started with R
  held: kaiHEN serves nx-hbloader in its place, the homebrew menu starts `nx2-flow.nro`, which starts `nx2-game.nro` (the game
  loader) with a NUP file. **(console)**
- **The process has 6869 MB**, not the ~9100 MB of a Switch 2 title. About 671 MB are in use when the loader starts (the
  system's Switch 1 compatibility code and the loader), so a game has about **6194 MB** ("MB given back to the kernel" in the
  log). **(console)**
- **The Switch 1 compatibility area is a fixed 512 MB budget.** After Civ VII's own modules, the system's loader mounts
  system title `0400000000000837` as code (three unnamed modules, 44 MB code / 160 MB data, and a no-access block). Replacing
  those modules freed nothing: the no-access block grew by as much (294 → 508 MB). **(console)**
  - What did work: the loader claims that block through two added kaiHEN RO commands (65020 ProtectSpareCode, 65021
    WriteSpareCode) and keeps its own tables and the game's modules there, so the heap is the game's. The host's part of the
    heap went from 320–460 MB to 132–200 MB. **(console)**
- **System resource** comes from the `main.npdm` of the title's *ExeFS mod view* (`/kaihen/contents/<id>/exefs/main.npdm`),
  not from the homebrew view: the system's loader reads the npdm on an earlier mount. Civ VII's own is 2 MB; Welcome Tour needs
  16 MB and OoT 48 MB; peak use seen was 5.4 MB of the 24 MB now set. **(console)**
- **Stubs for the host's own modules** (`/kaihen/contents/<id>/homebrew/main.stub`, `sdk.stub`) remove Civ VII's main and SDK
  from the process (~155 MB). **(console)**
- **A new kaiHEN RO is only loaded when HEN is started again** by the acquisition tool; copying `bin/ro/main` to the card is
  not enough. **(console)**
- **No faults are handed to a program by the retail kernel.** nx2-flow's lazy memory (map on first touch) ended the program
  in its own self-test. So: no lazy heap, no swap, no compressed memory, no copy-on-write. **(console)**
- A refused `MapPhysicalMemory` (results 0x10801 / 0xD001) is *returned* to the game by its SDK; games handle it (OoT frees
  and retries). What ended games "out of memory" for a day was the loader itself: a C library call on a game thread, which
  libnx ends the program for (`svcBreak(0, 1959, 4)`). **(console)**

## How a Switch 2 game sizes its memory

- At its start (`nninitStartup`) a game asks `nn::os::QueryMemoryInfo` and calls `nn::os::SetMemoryHeapSize` once. Run in an
  emulator on the PC (`emu/startup.py`), each game's rule equals what the console logged: **(code, console)**

  | Game | Its heap | Its table of heaps says |
  |---|---|---|
  | Ocarina of Time (`0400486024dec000`) | told − 2802 MB (hard-coded, main+260bbb0) | VirtualAddressMemory 2802 MB |
  | Tears of the Kingdom S2 (`0400f2c0115b6001`) | told − 1076 MB (main+ca7110) | VirtualAddressMemory **2076** MB |
  | Bananza (`040074a01bf12000`) | all it is told of | no VirtualAddressMemory |
  | Silksong (`040013c00e930000`, Unity) | sets none there | no table |
  | Welcome Tour (`040057c02159a000`) | never asks how much there is | no table |

- The figure a game takes off is the memory it means to map *beside* its heap (textures, GPU pools). The table's
  `VirtualAddressMemory` is the address space for that; it is not always the same figure (TotK).
- The table of heaps (`romfs/System/HeapSize/Product.Nin_Ounce_NVN2.HeapDef.byml.zs`) gives fixed sizes made for the console's
  8992 MB. With a smaller heap, the heaps don't fit and the game ends at its start, with **no mapping refused**. A NUP can carry
  a Switch 1 table too (`Product.Nin_NX_NVN`): the loader takes the Switch 2 one ("Ounce") first.
- **"As on its console" rule**: tell the game `free − 64 MB` (6130 here), let its heap be what is left after its own figure,
  and take what the heap is smaller by than on its console from the heap of textures and the heaps it lies in (a quarter of it
  stays, 512 MB at least). `prepare.py` and the loader (`fit.c`, `own_table`) both do this and give the same bytes.
- What the loader answers a game about memory (`svc.c`, GetInfo): before the first heap, total = 128 MB + told and used =
  128 MB; afterwards total − used = what is really free.

## Sound

- A Switch 2 game's SDK opens `aud:u`, which the host title is refused (result 1015). The loader gives it a session of its own
  that hands out the two managers the host *is* given, `audout:u` and `audren:u` ("[audio-compat]" in the log). From there the
  SDK talks to the console's real audio renderer, as the host's process. **(console)**
- `auddmg:u` (virtual devices, used by `nn::audio::ListVirtualInputDevices` and by FMOD's Switch 2 output) is refused too; the
  loader answers it with "none". OoT's SDK ended the game on the refusal before that. **(console)**
- **Low volume (reported 2026-12-10, cause not proven).** Read from the SDK and the games: **(code)**
  - `nn::audio::SetDeviceOutputVolumeAutoTuneModeEnabled`, `IsDevice…Enabled`, `GetActiveAudioDeviceChannelCountForOutput`,
    `ListAudioOutputDeviceName`, `GetActiveAudioOutputDeviceName` are Switch 2 additions; they are requests to the audio device
    session (opened with the process's applet resource user id and the SDK's revision), and none was refused in any log.
  - OoT turns the auto tune mode **on** at its start (main+f52ac4 → main+f529c0) and keeps the names of three devices
    (`AudioTvOutput`, `AudioExternalOutput`, `AudioBuiltInSpeakerOutput`).
  - Welcome Tour sets the output volume of `AudioTvOutput` to **0.5** (main+32f268) and of no other device.
  - The SDK's `nn::audio::server::…` functions are empty stubs in a retail SDK: the renderer is the system's.
  - **(guess)** The level a Switch 2 game expects comes from the system's per-device tuning, which the service doesn't apply
    (or applies differently) for a process that is a Switch 1 title. Not excluded: the channel count the game is told and a
    down-mix; a device volume applied to the wrong device.
  - What is in place: the loader logs every one of these calls with its values (`[audio]`), and `volume=` in game.cfg (menu:
    Advanced > Volume boost) multiplies the final mix. The next console log decides between the guesses.
  - **What the logs of 2026-12-10 08:13–08:34 say (console):** the games' audio renderer plays to "MainAudioOut" over 6
    channels; the service lists three devices (`AudioBuiltInSpeakerOutput`, `AudioTvOutput`, `AudioExternalOutput`), says the
    one playing is **the built-in speaker, with 6 channels**, and that the auto tune mode is off. **Tears of the Kingdom and
    Bananza set the output volume of the built-in speaker and of the external output to 2.0, and of the TV to 1.0** (the
    service gives 2.0 back when asked). TotK then turns the **auto tune mode on** and sets all three back to 1.0; OoT sets
    none and turns the auto tune mode on as well: with that mode the console itself is to set the level of each device.
    So on their own console these games play twice as loud through the speaker and headphones as through the TV. A Switch 1
    title's audio service is known to apply a device's output volume for the TV only: if that is what this process gets, the
    speaker plays at half the level the game means. **Not proven**: whether the 2.0 is applied here was not measured. The test:
    is the sound right on the TV and quiet handheld, and does Volume boost 200 % make handheld right? If yes, the loader can
    apply the game's own figure for the device that plays, by itself.
- Unity / FMOD (Silksong): FMOD's default output is type 0x25 "FMOD Ounce Output" (lists devices through `auddmg:u`); type
  0x24 "FMOD NX Output" uses the plain AudioOut a Switch game's SDK has. With no device listed Unity turns sound off, and a
  movie timed by the sound clock (VideoPlayer mode 0, the DSP clock) never advances — the black screen after the intro text
  is taken to be that. **(code; the black screen's cause is a guess)**

## Per game

### Welcome Tour (`040057c02159a000`) — runs **(console)**
- Ignores what it is told; asks ~6.3 GB of GPU memory for 4K buffers and is refused, always on a request of 0xaac000 bytes.
- Fix: a 201-byte IPS of 22 words found by code pattern: the display mode table and the renderer settings' defaults
  (3840×2160 → 1920×1080) in both copies of the code, two hard-coded 4K textures, shadow maps 1640/2048 → 1024. Its named
  render buffers go from 1140 MB to 338 MB (emulated from the game's own registration code).
- Still large and not patched: `boot.nbinit`'s ParticleFxGpuBufferSize 192 MB, command/control memory defaults.

### Ocarina of Time (`0400486024dec000`) — boots, loads a save, then black with music **(console)**
- Its real tree of heaps: RootHeap 4816 MB → sead::TaskMgr → "ModuleSystem" arena. One heap per module, made in module order in
  two passes at its table size and then **cut to what its init took**. So a module's table size only has to cover its init;
  never-written memory inside a heap is mostly pools taken at init, not spare. Cutting a module heap below its init need ends
  the game at boot (Graphics needs 838 MB; the Sound heap must never be cut).
- Memory beside the heap is a budget of 2802 MB; with told 6998 it ran short at ~2025 MB mapped there, nearly all written
  (real need). 880 MB of it are mappings ≥ 8 MB, the rest small per-resource mappings.
- After the refusals stop it renders black at 59 fps: something it needs was not loaded.
- Staged: table with TextureHeap 640 MB (told 6998), and as a trial for the next start told 6654 (game-graphics −264 MB,
  Foliage −80 MB) with an IPS of four words (Foliage Scene Heap 248 → 168 MB; a 12288² texture that stays all zero → 6144²).
  No further cut is known to be safe from the logs.
- Sizes that come from parameter files, not code (not yet dug out): Bake ProbeHeap, Terrain Resource Heap, Graphics' 350 and
  49 MB pools.

### Tears of the Kingdom S2 Edition (`0400f2c0115b6001`) — died at its first heap **(console)**, fix staged, not run
- Told by the table's 2076 MB it asked for a heap 1000 MB larger than the process had. With `heap-less` = 1076, told 6130 and
  TextureHeap 4480 → 1618 MB (its module 4589 → 1727 MB) the first heap is 5054 MB.
- Its 29 "missing" `porter::` symbols are in `romfs/.nro/libPorterDll`, bound late: not a fault.

### Bananza (`040074a01bf12000`) — crashes after the first menu **(console)**, a first guess staged
- Table: Stationed(−1) > fixed heaps 2877 MB + Sequence(−1) > SceneResource + Scene 3810 MB > SubScene 2830 MB (voxel heaps
  910 MB inside). Here Scene only gets 2112 MB, and the stage load asks for SubScene's 2830 MB inside it: null. **(code,
  inferred; there is no crash report of it)**
- Staged: SubScene 1500 MB. It may need measured rounds, or may not fit 6.1 GB at all. A mapping is never refused for it, so
  the loader's fit never starts by itself; `heaps.txt` from a run is what to read. Its heaps keep their lists at +0xD0.

### Silksong (`040013c00e930000`, Unity) — no sound, black after the intro text **(console)**, fix staged, not run
- main+c1320: `mov w8,#0x25` → `#0x24` (FMOD NX Output). main+1b5a644/648: VideoPlayer mode 0 loads mode 2's clock (unscaled
  game time). Both on trial; if the game ends at its start with both, the next start uses the video change alone.

## The round of 2026-12-10 (08:13–08:34, console)

- **Tears of the Kingdom runs** with the first-table rule alone (told 6130, heap = told − 1076, TextureHeap 1618 MB). The rule
  "as on its console, the texture heap pays" is right for it. **(console)**
- **Language:** a game asks `nn::oe::GetDesiredLanguage` (the only language or region function any of the five games imports),
  and the console answers for the host title: Japanese on a console set to Japanese. The loader answers game.cfg's `language`
  now (`en-US` by default). **(code; the fix has not run yet)**
- **Silksong:** with FMOD's output made the plain AudioOut one, Unity keeps its sound on and the intro movie plays; both patches
  held 90 s. What is heard is noise and buzzing. Read from its code: the output is opened for 2 channels at the service's rate,
  its buffers are sized by the service's channel count and sample size, the engine is told 16-bit samples, and it mixes as
  many channels as its speaker mode has (stereo, by what this output reports). Nothing there disagrees, so the cause is not
  known; candidates are a channel count or sample format the service answers differently, or where the samples lie. The log
  had no line about the service's answer; the loader writes those now. **(code; cause unknown)**
- **OoT:** with told 6654 the game still maps all there is beside its heap (2316 of 2342 MB at the refusal). Right after
  `slot_00/progress.sav` the level's files are mapped while the title's are still held; one request of 19,800 KB is refused
  with 14 MB free, and the screen stays black at 59 pictures a second. Beside the heap there are only resource files (about
  915 MB in 38 mappings of 8 MB and more, about 1400 MB in some 17,000 smaller ones): **no render target is there and nothing
  is 4K** (targets are 1440×810 and 2560×1440, in the heap), so a resolution patch gives nothing. Free through the whole run
  in the heaps: ProbeHeap 90 MB, CreateModelScene 57 MB (made with size 0 at main+31be9d0: all that ゲームグラフィックス has
  left), Foliage Scene Heap 41 MB and smaller ones. The 6144² depth texture (72 MB) stayed all zeros with the title scene
  drawn. DynamicTextureAllocatorMem (305 MB, a table entry read at main+f27050, code default 96 MB) is two thirds zeros but
  has written spots up to 240 MB in: not cut. The host keeps 132 MB of the heap, about 90 MB of it idle. **(console log; what
  the level needs after that file is unknown)**
- **Bananza:** shows its menus at 56 pictures a second and ends with a data abort when the stage loads; no mapping is refused
  and the log has no address of the fault. The last reading of its heaps: the stage's SceneHeap 1961.8 MB with 12.8 MB free;
  SceneResource 460 MB (the opening stage, GroundLevelStage). **(console)** "SubScene" in the table is the size of
  VoxelSceneHeap, made inside the scene heap unclamped and unchecked (main+40115c: at 2830 MB it isn't made, and the game
  faults at address 0xc8 — the end of 2026-12-09). At 1500 MB its pools take 1129 MB, and a 450 MB graphics block asked of it
  later ("VoxelGeometryCulling", a constant at main+3c7cb0) is not given; 1580 MB is the least that gives it. So the scene heap
  needs 1580 + 449 MB = 2029 MB and had 1962. **(code, emulated)** Unused at both readings of the run: GSys 280 MB,
  StationedResource 121 MB, VoxelSystem 157 MB, SequenceResource 29.7 MB. Later stages need SubScene 1770 MB
  (UnderLevelStage) to 2139 MB (the largest level): sizes from RSDB / VoxelHeapSize rows, not reachable by the table alone.
  The loader's reader was full (2048 rows) during the stage load and missed 1039 heaps. **(console, code)**
  Which cuts were taken for the trial, and why not all four: GSys is taken from directly and ForStationedResource is "all of
  its parent but the 10 MB at its end" (the readings' addresses), so a smaller table size reaches them as it should, and what
  is cut was never written. VoxelSystemDataHeap is 157.5 of 160 MB by a size the readings don't explain (fixed, or a part),
  and it holds voxel data before any stage ran: not cut. SequenceResource (20 MB) is the stage's: not cut.

## Other
- LayeredFS gives nothing for loading these games: the loader already serves every file of the NUP, and no failure was about
  files.
- nx2-flow was reported to crash at its first start after a boot and work from the second (2026-12-09). No log of it; open.
