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
  - **The user tests handheld only** (said 2026-12-10): "quiet" was heard on the built-in speaker, and the TV was never
    tried. That is the case the lead above is about (the speaker is the device the games ask twice the TV's level for, or
    leave to the auto tune mode). Still not proven: the test left is Volume boost 200 % on one game, handheld.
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

## The second round of 2026-12-10 (about 09:05–09:16, console)

- **Language works**: each game's log has "the console says "ja", it is told "en-US"". **(console)**
- **Silksong's noise: the engine mixes 32-bit float into buffers played as 16-bit.** Read from its code: FMOD's
  `System::init` hands the output plugin the address of the engine's own sample format (main+6ed70: x5 = system+0x7d4); the
  "FMOD NX Output" start-up function (main+c13bc) only reads it into a field nothing reads (output+0x420) and never writes it;
  its helper (main+c15e0) opens the AudioOut, writes the rate and the speaker mode (2, stereo) back, and sizes each buffer as
  channels × sample bytes of the *AudioOut's* format × block length = 2 × 2 × 1024 = 4096 bytes, in an allocation one page
  larger. Unity reads the engine's format and hands it back unchanged (main+1581e58, main+1581ed8), and the engine's
  constructor sets it to 5, float (main+6d56c). The mixer (main+49c20) writes samples × channels × the bytes of *that*
  format: 8192 bytes of float into 4096-byte buffers. **(code)** The console agrees in all it measured: 48000 Hz, 2 channels,
  format 16-bit, 4096 bytes, buffers 8192 bytes apart. **(console)** The six buffers logged were all zeros (silence at 0 s
  and 12.8 s), so the float samples themselves were not seen. The change: two words, the output says 16-bit through that
  address. **(not run yet)**
- **Corrected 2026-12-10 (emulator): the cut table IS why it is black: its texture pool.** With TextureHeap 640 MB (and 770)
  the game never finishes a load; 900 and 1024 MB do, also with the console's 6192 MB (`docs/emulator.md`, "Ocarina of Time's
  black screen, on the PC"). The cut to 640 MB was made on 2026-12-09 as "a bet that it is a streaming budget": it is not one;
  actors wait for room in it. What follows is what the console showed, and its heading is wrong.
- **OoT: memory is not why it is black.** With the third table (told 6574) and the 3072 depth texture nothing is refused:
  2340 MB mapped beside the heap and 128 MB free after `slot_00/progress.sav`; 59 pictures a second; black for at least a
  minute. The game sets up `nn::movie` (MediaExtractor, a VideoDecoder) before the save is loaded, and has a MultimediaHeap
  with a decoder's heap in it. **(console)** Followed up from the same files:
  - the movie is not it: its decoder is stopped and ended at look 250–255, before `account.sav` and `progress.sav`
    (look 260–265), and MovieHeap and Title_00 are gone at the end. **(console)**
  - what is on the screen is the loading fade: `LoadingFade_00` is there for the last 30 looks and at the end. **(console)**
  - the player: a heap "Player" of 5563 KB is there for 2 looks, then one of 194 KB for 1 look, then none. Other actors are
    made large, filled and cut to what they hold too, and stay (Npc_Navi 645 -> 635 KB, there for 25 looks). In Tears of the
    Kingdom the player's heap stays, at 2355 KB. **(console)** That the load waits for a player that never comes is
    inferred, not seen; why the player ends is not known (a file refused, the save of earlier broken runs, an answer of the
    loader's). The log of this run could not tell: it has no line for a refused file, and its lines for slow reads stop at
    48, before the save.
  - in the second round the load gets less far than in the first (three menu heaps of the first are missing): the smaller
    graphics heap may play a part. **(console; weak)**
  - how long the black screen was watched: about 40 s. Whether the game is stuck or slow is not settled either.
- **Bananza, read whole at the crash (3717 heaps):** VoxelSceneHeap (SubScene, 1500 MB) had 224 MB free, 184 at the least:
  its pools take 1159 MB and about 117 to 157 MB more are taken from it directly, which the PC run of the set-up code alone
  did not show. With the 450 MB block the stage asks of it, it needs 1766 MB, not 1580. The scene heap (a frame heap, 1962
  MB) had 36 MB free: 462 MB outside the voxel heap, 426 taken. Free at every look: GSys 280 MB (it never moved: 226 MB taken
  since the title), ForStationedResource 121 MB, VoxelSystemDataHeap all 157.5 MB, MultimediaHeap all 80 MB. **(console)**
  VoxelSystemDataHeap is made as "all its parent can give, less 2.5 MB" (main+545b54). **(code)**
- **The loader refused Bananza's staged table**: fit.c took a table for the next start only if the game is told of less
  memory with it. The PC check compared sums and figures and didn't know that rule. Both are changed: the rule allows the
  same figure, and `prepare.py` runs fit.c itself over a copy of the folder. **(console, then PC)**
- **A trial times out while a game is being tested for something else**: OoT's table and patches were "on trial" and the runs
  were ended by hand after about a minute of black screen, before 80 and 90 s: three such starts would have taken a table
  back that had done its work. A trial is ended from the PC by deleting its files on the card.

## The evening round of 2026-12-10 (console, setup of 18:48)

**Ocarina of Time plays** (the user loaded their save and played to the Kokiri Sword's chest, about seven minutes; logs and
the save folder copied by hand, `logs/0400486024dec000/`).

- **Memory beside the heap ran out once, and the game lived with it.** The game is told 7026 MB and keeps 2802 MB of them
  apart from its heap (heap 4224 MB); the process has 6869 MB, so 1971 MB were free after its heap was set. 9 to 18 s after
  the save was loaded it had mapped 1960 MB beside the heap and was refused (0x10801) 16 to 31 times (the loader says the
  first 16 and then each power of two: no 32nd), in pieces of 32 KB to 1.7 MB. No line after that; near the end it had 1842 MB
  mapped and 125 MB free. Its resource heap takes what is free and gives back when refused.
- **No heap of the game's failed an allocation**: `allocs.txt` (rewritten every 30–40 s, the last near the end) says
  `couldnt 0` for the sead heaps it watches. `heaps.txt`: ActorInstanceHeap 200 MB with 957 actors' heaps, 105 MB in them,
  the furthest ending 171.5 MB in; heaps with room all along (one area only): ProbeHeap 90 of 240 MB, Foliage Scene Heap
  41 of 168, ModuleSystem's own 44.5, CreateModelScene 31 of 367, Sound 73 of 126 (never cut).
- **The chest that doesn't open** is not explained by the logs: nothing failed that the loader can see, and memory had
  room near the end. OoT opens a chest only with Link straight in front of it, facing it; the button shows and goes as
  Link turns. To try again, standing so. If it still won't, the time it happened would place it in the log.
- **The stutter, and the loader's part in it.** 84 stretches of 256 pictures, 58–59 a second on the whole; 18 had a wait of
  100 ms or more between two pictures (the longest 900 ms, as the loader read all memory when the game was first refused),
  29 a wait of 50–99 ms, and most a wait of about 45 ms, also in stretches where nothing else was logged. Two things of the
  loader's take time from the game:
  - its **heap reader** (heaps.c) looks at some 2700 heaps each second, about 0.3 s of a core a look (`looks 300 … seconds
    395`), on the process's default core (`-2`: cores 0–2) at priority 44, which is the game's main priority. The game's
    threads have cores 0–2 unless they ask for more (`cores 7`); the process may use 0–5 (a thread of the game's asked for
    `3f` and got it).
  - its **log**: a line's caller waits until the writer thread has it on the card (open, write, sync, close: tens of ms).
    The game changes its resolution as it plays and makes a texture of each new size; the loader logs each new kind of
    texture of 4 MB and more: 133 lines from the drawing thread in seven minutes.
  The loader of 19:41 moves the reader to core 4 below every game thread, and `<folder>/nowait` lets a logging thread go on.
- The `[watch]` thread's looks (the main thread stopped a moment to read where it is) are every 0.1 s, but only for the
  first 1200 looks (about two minutes).

**Silksong**: the patches with the output's sample format held 90 s and the loader kept them; the user: sound right.

**Bananza** faults (2168-0002, data abort) about 45 s in, just after the game makes six worker threads (priority 54), in two
starts: the first with the old table (the trial's files were "not put in place", fit.c), the second with the trial table in
place. The same place both times: **the table is not what stops it.**

## Other

- **A known slip in the loader's reader, not fixed yet** (`heaps.c`, `root_find`; seen 2026-12-10 when writing `memtest.c`): after
  half a minute without a first heap it looks at every word of the first 256 MB, but it also takes that 256 MB as the end of
  the game's heap, so a first heap larger than that (all of them so far: 3.7 to 6 GB) is refused there. The way by pages,
  used first, has found the first heap in every run on the console, so nothing was lost; to be fixed with the next change to
  the loader (`sz > hi - q` in place of `sz > base + size - q`). **(code)**
- LayeredFS gives nothing for loading these games: the loader already serves every file of the NUP, and no failure was about
  files.
- nx2-flow was reported to crash at its first start after a boot and work from the second (2026-12-09). No log of it; open.

## The night round of 2026-12-10/11 (setup of 23:18, console)

- **OoT, table with ActorInstanceHeap 262 MB and ゲームグラフィックス −24 MB:** the same abort (a load's handle in state 4,
  main+3b37c08 → main+34fc280), after 3 minutes instead of 28. **(console)** CreateModelScene's 31.4 MB "free at every reading"
  was not spare: allocs.txt of 19:30 has a 32 MB request of it met when its largest free block was 32.0 MB. Readings once a
  second miss what is taken and given back between them; "free least" is not the peak. **(console)**
- **OoT's texture pool is used to its end:** its one block (1056.7 MB) had 10.3 MB of pages never written after 7 minutes
  (allocs.txt, 19:30). No heap of the common kind refused anything in that run (the missing sword's), and no mapping was refused
  in the gem run: what went missing came from somewhere the reader can't see into, and the pool is it **(inferred)**.
- **The ~540 MB "lost" beside OoT's heap was a counting artifact:** the loader adds and subtracts each Map/UnmapPhysicalMemory's
  whole size, and the game maps and unmaps ranges that are partly mapped. The kernel's free figure stayed at ~130 MB all along.
- **Staged (00:4x):** OoT told 7026 → 7426 (the cache beside the heap 1971 → 1571 MB; it keeps 128 MB free whatever it has),
  TextureHeap 1024 → 1424 MB, ゲームグラフィックス put back (CreateModelScene 31.4 MB free), ActorInstanceHeap 238 MB, `allocs`
  on. Emulator, console memory, the user's save: the scene loads, 378 mappings refused in one burst at the save's load, then none.
- **Bananza with the 180 MB trial:** further than before (threads 92–98, the stage's set-up, the code the emulator faulted in),
  then the end some 45–55 s in; the emulator with the same table and heap ran 280 s past it. The last heaps.txt was the
  title's. The loader's `<folder>/heapsoften` (new) writes heaps.txt at every look for five minutes; staged for Bananza.

## The morning round of 2026-12-11 (setup of 00:44, console)

- **OoT, told 7426 (texture pool 1424 MB):** the abort after 4.5 minutes, just after 28 mappings beside the heap were refused
  with the process at 0 KB free. The cache beside the heap wants ~1840 MB whatever it gets; the 128 MB left at told 7026 were
  only what it didn't want. The texture pool was written to its end at 1457 MB as at 1024: it fills what it is given, so its
  fullness says nothing. No heap refused a request (allocs.txt: couldnt 0). **(console)** Back to the 28-minute table (the
  known-good set's, same bytes), `allocs` on. OoT wants more memory than the process over Civ VII has (6869 MB); a native
  Switch 2 host (~9100 MB, [nx2-flow-lazy-memory] note) is the lever that is left.
- **Bananza with heapsoften:** the last reading was written as the game ended (58 s): no heap short (the scene heap 257 MB
  free; every heap as in the emulator's run that went on; VoxelSceneTempResourceHeap, only on the console at that moment, 277.7
  of 279 MB free). The end at the same line as the run before: the 512x512x46 3D texture, threads 92–98. Deterministic, not
  in the emulator. `gpu=48` in game.cfg is the game's own figure (the host gives 320 MB). Staged: `nowatch` (no stops of the
  main thread by the loader's watch). Faults can't be caught on the retail kernel, so its address stays unknown.

## The emulator round of 2026-12-11 (no console; the user has only Civ VII to host with)

- **OoT can't be played on this PC.** With no graphics card the emulator draws with lavapipe; once the 3D scene of a save is
  up it draws garbage at a few pictures a minute. Rejecting the 21 compute programs made last, and a new emulator switch that
  drops all draws and dispatches (`EDEN_NX2_SKIP_GPU_FILE`, local), didn't change that: the work already handed to lavapipe
  never ends. What the emulator can do: the title (drawn right), loading a save to its first scene with the console's memory,
  and reading memory there.
- **What is beside the heap** (NinVirtualAddressHeap, `[main+4e7f460]`, its list at +0x40, nodes 0x58 into each entry, size at
  +0x30, the file's path at +0x20): the game's files as loaded. 9305 of them, 1944 MB at the first scene: models 911, the shader
  archive 306 (one file), the UI's common textures 233 (one file), effects 88, Bake probes 90. About 380 MB are of the title's
  places (Hyrule Field, Lon Lon Ranch, Lake Hylia, the Temple of Time, Kaepora, Malon, Epona), still there in the forest.
- **The texture pool is full right after the save is loaded:** with the console's table and memory, 1024.2 of the pool's
  1066.9 MB written at the first scene (the emulator gives memory zeroed: written 64 KB pages, `poolscan.py`). The heap reader
  can't see inside it (agl's own heap: free shows 0). A pool full from the start fits the missing NPCs, the seller, the token,
  the scrub's nut, the textures and the glare, and the load that failed at the Kokiri Emerald (state 4: failed).
- **A mod: the textures without their largest level** (`adhoc/oot/texmip.py`). The game's textures are
  BNTX 4.1.1 (platform "Ounc"), 20667 files in romfs/Tex (9 GB packed). In the block-linear form level 1 of a W×H texture is
  laid as level 0 of a W/2×H/2 one, so the smaller texture is the old one's bytes from level 1 on; only its description, the
  places of its levels, the data block's size and the relocation table change. A texture is changed only when the model gives
  back its own table of levels and its size (15168 changed; 1334 left as they are because the model didn't; the rest are
  arrays, cube maps, single-level ones such as the baked lighting `RBake_*`, or under 512). Their memory: 8048 -> 2100 MB.
  **With it the first scene writes 527.4 MB of the pool instead of 1024.2.** The title, drawn from those files, looks right.
  The files are 1.7 GB (`cache/0400486024dec000/texmip/`, made again by the command in prepare.py's recipe), on the
  card under `nx2-flow/0400486024dec000/mods/Tex/`. The loader lays any number of files over the game's (game.c, tables that
  grow; rom.c's 8192 is for ports only).
- **Bananza:** the console's end is a CPU data abort (2168-0002); the threads asked for cores 0–5 and got them, so the cores
  aren't it. The emulator runs the game without the loader and Civ VII around it, which is all that differs: it can't show
  this end. Nothing new staged for it.

## The textures made smaller as OoT loads them (2026-12-11 midday; emulator, not the console yet)

The user didn't want to copy 1.78 GB of texture files (mods/Tex). The same change is now made by the loader in memory, as
the game loads each texture file: `<folder>/texhalf` (nx2-flow `loader/runtime/texhalf.c`).

- **Where the game can be caught:** a texture file is read and unpacked into a buffer (none of them sit whole in the texture
  pool: `poolscan.py` found 0 BNTX headers in it), then the game has the SDK relocate it, `nn::util::RelocationTable::Relocate`,
  imported by main (its link at main+0x3c424f0, five calls: main+436394, 439c4c, 439c90, 772e14, 129d1b4; no jumps), and only
  after that reads its textures' descriptions to take room in the pool. main has no "BNTX" of its own to look for: the
  relocation call is the one place every texture file goes through.
- **What texhalf does:** the loader answers that import (gl2.c's `nx2_override` -> `nx2_texhalf_override`, only when the game's
  folder has `texhalf`). Before the SDK's Relocate runs, a BNTX 4.1.1 "Ounc" file is changed exactly as texmip.py changes it,
  in place (the data moved down over the level taken out, the relocation table after it), then the SDK's Relocate is called
  with the table's new place. A file is marked in its relocation table's word at +0x0C (the SDK's Relocate and Unrelocate read
  only +4, +8 and the sections) so a file relocated again isn't changed twice. No C library on the game's threads: its own loops.
  About 4 KB of stack for the textures of one file (64 at most; more and the file is left as it is).
- **Checked against texmip.py:** `adhoc/oot/texhalf_test.py` builds texhalf.c for the PC and gives it every
  one of the 20667 Tex files: 15168 changed to the same bytes as texmip.py's, 5499 left as they are, none changed a second time.
  The ARM build of the same code under Unicorn (`cave/cavetest.py`, one file in 25): 607 the same, 220 left, none different.
  The other texture files (991 outside Tex, the UI's) are all left as they are (one level each), and models and packs carry
  no texture files inside them (one in seven of 16556 looked at). So it changes the same 15168 textures as the files did.
- **In the emulator** (which runs the game without the loader): the same C code compiled into the 3328 spare bytes after main's
  code (main+3c46300, 2836 bytes; the emulator's own built-in routines end at main+3c462cc), the five calls pointed at it
  (`adhoc/oot/cave/`: cave.c, cave.ld, mkcave.py; the mod `kept/oot-night/mods/cG` = cF's table and
  that). Stock texture files, the console's memory, the user's save: **the pool's use at the first scene 527.6 MB** (stock
  1046.9, the files 523.6); CreateModelScene 131.4 MB free; nothing refused; the game moving; the title drawn right.
- Not known: how the textures look in play (the PC can't draw it), and whether a later place needs more than the pool's 967 MB.

## Bananza through the loader, hosted as on the console (2026-12-11 afternoon; emulator)

The user asked whether the console's setup (the loader inside Civ VII) could be reproduced on the PC. The Civ VII NSP isn't
needed: kaiHEN replaces its code, and only its `main.npdm` is left, which is on the card. What the emulator now gives the
loader (`emu/hostrun.sh`, docs/emulator.md): kaiHEN's process description, Switch 2 mode, kaiHEN's `ldr:ro` session,
the 508 MB of code without access and kaiHEN's two commands for it, remote memory 320 MB, and the console's 6195 MB free.
The loader's own lines then match the console's: `[spare]` 451 MB its memory and 56 MB for the modules, `main` and `sdk` in
place inside the block, the same room figures, the same system calls (also Switch 2's 0x80 and the uncached 2-page block
after it), threads 92–98 on cores 0–2.

- **The game goes on past the console's end** (the 512x512x46 texture and threads 92–98): the 960x540, 1920x1080 and
  1368x1368 targets that come next are made, and no memory access of the CPU's is bad (no "Unmapped" read or write in the
  emulator's log). Same as without the block (run h2) and without the loader.
- **So the end comes from what only the console has:** its kernel, its GPU and driver behind the game's own NVN, the memory
  hardware (cache kinds; an uncached page behaves differently for some instructions), or its speed (the emulator draws 1
  picture a second here). The emulator can't show which.
- **kaiHEN has no debugger part** (`attach` hands the game's process to plugins through RO; nothing uses the debug system
  calls), so the fault's address can't be read on the console either: the retail kernel hands no fault to the program.
- Found on the way: the console gives the program cores 0–5 whatever kaiHEN's npdm says (0..2); the emulator needed the npdm
  widened. An emulator run where a program faulted at every instruction wrote 18.8 GB of console output and filled the shared
  drive: the output is now cut at 300 MB.

## The recorder for Bananza (2026-12-11 afternoon; emulator, not the console yet)

The user agreed to one more thing for Bananza, in the same setup as OoT's test. `<folder>/recorder` (nx2-flow
`loader/runtime/recorder.c`): a thread of the loader's on core 3, every 10 ms, asks the kernel how long each game thread has
run (GetInfo ThreadTickCount); each that ran, or was outside a wait at the last look, and every thread every 200 ms, is stopped
for an instant and its pc, the game's own return address (the loader's system call entry keeps x29/x30 at sp+144/152) and three
callers up its frame chain (read only inside the stack's mapping, while stopped) are written; and the newest 16 of the graphics
calls nvnwatch.c keeps in its ring each look. All into `recorder.dat`, 8 MB written over in turn (64-byte records after a page
of modules and the watched calls' names), flushed every 50 ms: the last ~2 minutes survive the end. `recorder.py` reads
it: the busiest threads of the last seconds with where they were, the waiting ones with where they wait, the graphics calls
begun and not ended.

- **Tried in the emulator, hosted as on the console:** Bananza past the console's end; 56537 looks of threads and 30793
  graphics calls in 74 s; the report names each thread's place in main/sdk with its callers. The emulator answered 0 for
  another thread's running time (only its own), so the recorder falls back to every thread every 50 ms when no thread shows
  any in a second; the emulator now answers as the console's kernel does (a local change), and the console's path was tried so.
- A kernel keeps a running thread's time as of its last switch: a thread that runs on without being switched shows none, so a
  thread outside a wait is looked at again whatever its time says.
- Found on the way: the loader's table of the game's threads held 96 (Bananza makes 98 before its end): now 256.
- OoT with this loader, hosted in the emulator (first time texhalf runs in the real loader, not the code cave): starts with
  6195 MB free, textures made smaller as they load, draws, no refusal. The line "the port's own side ends the program:
  svcExitThread" after the watch's look 1195 is the watch thread ending: the console's log has it too, and the game goes on.

## Bananza's recorder on the console (2026-12-11, 17:58 run)

`recorder.dat` came back whole: 103239 records (58114 places of threads, 45125 graphics calls) from 0.69 s to 71.59 s after the
recorder started. The batches are written every 50 ms and the next one never came: the game died within 50 ms after 71.593 s.
In that last second:

- Every thread of the game waited (frame, workers, loaders) except **thread 58** (priority 47, core 1), busy ~250 ms in one job:
  the code at main+e95c0..e9da4 (called from main+d1bd0 < main+3f06ec < main+3c8ebc), a loop of float work that reads 64-byte
  entries through 16-bit indices, one of them made from a float (`fcvtzs w11, s4` then `ldrsh x12, [x12, w11, sxtw #1]`).
- The six workers of priority 54 (threads 86-91) ran ~200 ms each until 71.359 s, then waited.
- Graphics went on to the end at 60 a second (window texture acquired, commands submitted); the main thread waited for the frame.
- In the emulator (hosted as on the console, the r4 run) thread 58 ran the same job at the same point (72.11 -> 72.68 s, 570 ms)
  and the game went on (main+3c8ebc, ...).

The console's record of these ends is 2168-0002 (data abort). If thread 58 is the one that faulted, it is in that job: an index
made from a float out of range would read where there is no memory. Not proven: a thread woken in those 50 ms could be the one.
Next (loader of 2026-12-11 evening): `report.txt`, the fields of the console's own report of the fault (erpt_fields.c), which may
say where the program was.

## OoT with only texhalf and the game's own table (emulator, hosted, the console's memory; 2026-12-11)

Asked by the user. The game's own table: 6026 MB of heaps and 2802 MB kept beside them, 8.8 GB, where the process over Civ VII has
6.2 GB. Run so: the loader tells it 8226 MB, its heap is 5424 MB, 771 MB stay free; it asks the graphics driver for its texture
pool (2432 MB) at the start, can't have it, and ends itself (Break). The textures being smaller doesn't help there: the pool is
taken whole before a texture is read. Only the texture heap made smaller (all else the game's own) would need it at 475 MB, under
the 524 MB the first scene writes with texhalf. So the other heaps' changes are needed; the user asked not to try such again when
the numbers rule it out.

## The console's report of Bananza's fault, and the log's waits (2026-12-11, 18:26 run)

- `report.txt` (loader 024025a): the report is MessagePack, 15846 bytes, 398 fields: the console, its settings, its storage, the
  program (Civ VII's id: the host), `ErrorCode 2168-0002`, `CrashReportFlag`, `CrashReportHash`, `NxdmpIsAttached`,
  `SyslogIsAttached`, `GpuCrashDumpIsAttached false`. **No registers, no callers in the report itself**: if anywhere, in an
  attached crash dump ("nxdmp"). That first reader's filter matched words as parts of names and let through values it wasn't
  meant to (PCIe counters, parental-control settings): now whole names only, a list of 32.
- The 18:26 run (recorder on again) ended the same way: thread 58 202 ms into main+e8f60's job (the 17:58 run: 234 ms; the
  emulator: through it in 561 ms). The job is the function at main+e8f60, called through an object's table (main+d1bcc).
- In the 17:58 run the game's threads were caught 1783 times waiting in the loader's log writer for the card (`nx2_log` ->
  svcSleepThread: a line waits for the card's open, write, sync and close): the main thread 1.5 s at once at the start, 1 s,
  0.7 s; thread 58 0.6 s at 47 s, logging a texture it made (`texture_seen`). In the emulator's run: never. A thread of the
  game's held that long where no other is is a timing the game never has on its own, and only the console has it.
- Next (loader 2026-12-11 evening, the 18:40 setup): Bananza with `nowait` (no thread of the game's waits for a line) and without
  `heapsoften`; and at the start, the report's attachments listed in report.txt, those not a log copied to
  `<folder>/report-<name>.dat`.

## Bananza with nowait (2026-12-11, 18:42 run)

- No wait in the log any more (the texture watch's lines: 0 looks there), and the game got to the same place sooner (42.9 s in
  place of 70-71 s): it ended 239 ms into main+e8f60's job, as twice before (202, 234 ms). The log's waits weren't it.
- The report: `NxdmpIsAttached true`, `SyslogIsAttached true`; `ApplicationAliveTime 72`; OsVersion 23.0.1; the system's
  counts far from their limits. The list of attachments: 0xf601 (the session closed) to all three ways asked: a service closes
  a session sent a command it doesn't know or whose arguments don't fit, so the second and third were asked on a closed one.
  Each way now on a manager of its own (5 ways of commands 6 and 5; the manager's others delete reports, never asked).
- The game's threads have the same cores on the console and in the emulator (97 on cores 0-2, one on core 5), the process the
  same memory (25-27 MB free after the heap, nothing refused): what differs is the machine (its processor, its graphics, their
  speed).

## The report's attachments (2026-12-11, 18:51 run)

The list came by the manager's command 6 with a buffer the service chooses (a count of 2); the first way (a mapped buffer) closed
its session as expected. Entries of 0x3c bytes: the attachment's id (16), two words (0, 2), its size (a word), its name (32):
`syslog.bin.lz4` (50711 bytes) and `nxdmp.gz` (33946 bytes): the crash dump, compressed. The loader looked for the report's own
id in the entries (a guess at the layout) and found none, so it copied nothing. Now (loader of 2026-12-11, the 18:55 setup): the entries
read so, `nxdmp.gz` copied to `<folder>/report-nxdmp_gz.dat` (each attempt on sessions of its own; read into a mapped buffer,
else one the service chooses); the system's log only named. Bananza ended as before (the same job).

## Opening the crash dump (2026-12-11, 18:59 run)

The list again (command 6, a buffer the service chooses): `syslog.bin.lz4` 32351 bytes, `nxdmp.gz` 34260 bytes (the 18:59
run's own crash: 217 ms into main+e8f60's job, the fourth time). The attachment service (the session's command 2) opened, and
its command 0 with the attachment's id alone (its Open before 20.0.0) closed the session (0xf601). The list's entries no longer
hold their report's id: the opening may want both. Loader of the 19:03 setup: three ways of opening (the report's id then the
attachment's, the other way round, the attachment's alone), two of reading, each on sessions of its own; the size not asked.

## The crash dump is encrypted (2026-12-11, 19:05 run)

Opened by the attachment's id then the report's (32 bytes; the report's id first: 0x1093; the attachment's alone: 0xf601), read
into a mapped buffer: `nxdmp.gz`, 33724 bytes, copied whole. It is not gzip: no header, 7.8 bits a byte in every KB of it,
nothing in it inflates. The report carries `EncryptionKeyGeneration` and `EncryptionKeyV1`: the console encrypts a dump for
Nintendo's servers, and the key is theirs. Not readable here: no more asked of the console. (How to ask, for the record: erpt:r,
the manager's command 6 with a count and a buffer the service chooses for the list, entries of 0x3c bytes; the session's
command 2 for the attachment service, its command 0 with the attachment's id and the report's, command 1 to read.)

## Bananza's loading thread on the console (from the 17:58 recorder)

Thread 6 (priority 47), the game's loading thread, was inside the loader's reads of the NUP (`nx2_rom_ipc` -> `rom_image_read`
-> `nx2_fs_file_read` -> svcSendSyncRequest) in ~60% of the looks for the 20 s before the job, steadily; in the emulator, 55
looks in all. No read took 100 ms (none logged): many short ones. A console reads a microSD (Sdr104) with the processor at its
own speed; the game was made for faster storage, and in the emulator the processor is the slow one. Tried on the PC with
`<folder>/slowread` (loader, 2026-12-11 evening): each read of the game's own files as slow as a card.
- Run so (hosted, `slowread` 10 MB a second and 2 ms a read, the console's memory; kept/bananza-host/s-1): the game got
  to the job at 164 s (72 without), the loading thread in reads 85% of the time before it; thread 58 ran the job through in 585 ms
  and the game went on to 418 s; no bad access of the processor's (the graphics' "Unmapped Device" reads, 11, are in every run).
  The card's speed alone doesn't make the end. Nor the graphics memory: no call of the driver's failed on the console (21 pools,
  27 of 320 MB in use), as in the emulator.

What is left that differs: the console's processor itself (its order of memory accesses between cores, its speed) and its
graphics chip (what it writes that the processor reads). Not seen from here without a debugger; the one way left from the
loader: thread 58's registers every millisecond while it is in that job, each written as it is taken.
- The register recorder (`recorder` reading `hot main e8f60 ec890`, 2026-12-11 night): in the emulator, hosted, 272 looks of
  thread 58 from 64.909 to 65.509 s (one every 2.2 ms there), the job's loop at main+e95c0..e96bc, every register readable
  (kept/bananza-host/h-2). Only thread 58 is ever seen in that code (three recordings), so following it costs nothing else.

## Bananza: the job ends; the game ends just after (2026-12-11, 19:35 run, regs.dat)

72 looks of thread 58's registers from 43.040 to 43.282 s: in the job (main+e9680, e96ec, e96f8 most) up to look 71, and at
look 72, 1 ms later, at main+3cfb68 with its stack 0x300 above the job's: the job had returned. The console runs it in ~240 ms
(the emulator 600 ms): the "200-250 ms into the job" of the four runs before was the job's whole length, not an end in it.
The game ended within a few ms of look 72 (no look 73 on the card; looks are flushed every third). main+3cfb28 (reached by a
jump from main+3cf514): under a lock at x0+0x58, a walk of a list at x0+8 whose nodes' objects (node+0x10) with bit 4 of +0x40
get, for each of +0x30 entries, a float found through five pointers ([obj+0x10]+0x70 -> +0x40 -> +0x18[...] -> +0x18) turned
to an int (fcvtzs) and stored at [obj+0x38]. Any of those pointers bad would be this end (a data abort). Not yet known: which
thread faulted (the follower looks at thread 58 only), and what of it differs from the emulator, where thread 58 goes on to
main+355ff0 and others after the job.

## OoT, 2026-12-11 evening: out of memory beside the heap with texhalf

Three runs: 19:08-19:12 (4.4 min; taken for a fault by mistake: the report was Bananza's of 19:05, same OccurrenceTick), 19:12-19:26
(14 min, closed from HOME: the soft lock at Hyrule Castle after Impa left), 19:26-19:34 (7 min, fine). The long one had the
mappings beside the heap refused at 13-22 s and from 727 s to the end (0-6 MB of the process free); the 7-minute one at 17 s
and 43-82 s. The 28-minute run of 2026-12-10 had the same told (7026) and the same 1969 MB beside the heap and none refused.
Texture pool written to 957 of 967 MB (it fills what it gets). CreateModelScene: at least 99.4 MB left after every request
(allocs.txt), so its most was 368 MB of 467. The "KB mapped so" of the loader's lines is not the total mapped (an unmap of a
range not all mapped is taken whole): it falls to 0. Change: told 6826, the pool 788 MB, CreateModelScene 403 MB.
- The register recorder, more (2026-12-11 night; emulator h-3, h-4): each look after the job flushed, `points` (what x0-x30
  and pc point at: heap rw-, stack, code, or nothing; a plain number in the address range shows as nothing too), the other
  threads every tenth look (22 times each over the 610 ms there). In the emulator thread 58 can't be looked at a few looks
  after the job (50 failures in a row: a wait, likely): it is followed 9 looks past it there.

## OoT, 2026-12-11 20:10-20:17 (told 6826)

200 MB more beside the heap didn't stop it: 22 refusals in 382 s (at 22, 60, 86, 219-241 and 344 s), the process at 0 MB free
at each; no heap request refused (allocs.txt: couldnt 0). Whatever maps beside the heap grows until it is refused. The big
mappings (8 MB and more) all come through one allocator of the game's, main+7ed640 < main+7efdc4: from main+9c011c (1006 MB asked
in 22, the largest 305 MB, 652 MB still there) and main+9bf77c (197 MB in 9). The loader of the 20:52 setup tallies every mapping
by caller and says it with the refusals. Not yet known: whether the refusals hurt (the user didn't say how this run went).

## Bananza's voxel block (2026-12-11 late; emulator, hosted, the console's memory and table)

- With the allocation log on for Bananza (h-5): the stage set-up (main+6908c0 -> main+3c8dd4 -> main+3ca718 -> main+480a9c)
  asks the voxel heap (VoxelSceneHeap, the table's SubScene, 1770 MB) for one block of 450 MB, and is refused: its largest free
  piece was 415 MB (467 MB free). The game then records an empty heap in its place (main+480b50: pointer 0, size 0) and goes
  on. The game's own SubScene is 2830 MB: on a console of its own that block is always there. **(emulator, code)**
- The console's end (main+3cf510..3cfc1c, a list walk) is voxel code too, as are the block's callers (main+3c8dd4, 3ca718).
  In the console's last heap reading (~40 s, before the end at 43.6 s) the voxel heap has 498.5 MB free and its 200 MB octree
  heap isn't made yet: the block is asked for after the octree heap, so after that reading. That the refused block is the
  cause is **not proven**: the emulator goes on without it.
- SubScene 1810 (h-7): the block given (largest piece 455 MB); then the stage's loads into the voxel heap, 40+40+20+20 MB at once
  (main+641c28, main+643ae8; from main+5fe9cc and main+3cb84c), refused 155 times with 57 MB left (the game retries them).
  Without the block (h-5) they took the voxel heap from 467 to 350 MB free.
- SubScene 1890 (h-8): the block given; the loads refused 76 and 75 times and then given (85 MB in one piece, 137.5 free); the
  game on to the end of the run (200 s, 49 a second), no fault. The scene heap around the voxel heap: 2553 MB, 642 needed beside
  it: 21 MB to spare. Least free in h-8 of the heaps cut for it: GSys 15.6, ForPlayerResourceHeap 37.8, FontHeap 7.0,
  ForSequenceResource 8.7, VoxelSystemDataHeap 57.5 (all; 38.7 in h-5 and h-7).
- The game's own size would also fit the four loads at once: 40 MB more than 1890. Not taken: the heaps left have margins
  of 7-38 MB over three minutes of play only.
- recorder.c's list read (walk_read): checked on garbage pointers in the emulator (walk ranges of all of main, h-5 and h-6):
  unaligned or unmapped pointers are marked, never read.


## Bananza's second stage, and its textures halved (2026-12-11, 21:09-21:16 run and the emulator)

- The console (the 20:52 setup): the 450 MB voxel block given, thread 58's job passed at 43.6 s, the first stage played 7
  minutes. Then the second stage (UnderLevelStage): a new voxel heap of 1890 MB whose pools are larger than the first stage's
  (VoxelSceneFixed 300 not 160, TempResource 330 not 280, and its octree heap 250 not 200, by the game's own table of stages,
  `romfs/RSDB/VoxelHeapSize.Product.200.rstbl.byml.zs`): 532 MB free before the octree heap and the 450 MB block. The game
  ended 424.6 s in. The first stage ended with 137.8 MB free in its voxel heap; the second needs some 240 MB more than it.
- The other heaps around it weren't short: the stage's scene resource heaps 80-200 MB free, the trimmed heaps all with room.
- The texture pool (StationedResourceTexture 700 MB, agl::TextureDataMgr's): written 345 MB deep at the first stage in the
  emulator (p-3), 355 MB on the console (the allocation log's zero pages at 150 s). With texhalf (as OoT's) 199 MB (p-5):
  42% less. `texhalf` "dry" counted 750+ files at the first stage, 167 MB of textures that would be 43 MB.
- So the pool 700 -> 400 MB and the voxel heap 1890 -> 2190 MB (p-7: the scene heap around it 300 MB larger, exactly; the
  block given with 875 MB in one piece; 0 of the stage's loads refused, 151 before). The second stage should keep some 200 MB.
- Not enough for every stage: by the same sum the main levels (Forest, Island, Storm in the game's table: Raw, Hermite,
  octree and fixed heaps 530-560 MB larger than the first stage's) would be some 100-130 MB short with 2190. Room left to
  take: the pool further (199 used at the first stage; what a larger stage puts there is not known), or a heap moved out
  into the loader's spare code pages (380 MB free, outside the game's heap): not done.
- This PC draws the 2D screens only (the loading screen with texhalf is as without); how the stage looks with halved textures
  is seen on the console first.

## Metroid Prime 4: the black screen (2026-12-11, 21:17 run)

No recipe; told 6126. The SDK started, the save mounted, the language asked; then `nv::InitializeGraphics` made one transfer
memory of 12 MB (access 0), where OoT and Bananza make two small ones (0x1000 access 3, 0x2000 access 1): the older way of
starting the graphics driver. The main thread then waited in a message to a service for the two minutes watched (the loader's
send_sync). `ipclog` names it next time. If the driver won't take the older start inside Civ VII's process, it may not be
fixable from the loader.

## Bananza's second stage: the scene heap, not the voxel heap (2026-12-11, two runs after 22:40)

- Two console runs reached the second stage: one with the 20:52 table (voxel heap 1890 MB) and one with the 22:54 setup (2190
  MB, textures halved). Both ended seven seconds into its load, after the game's 164th thread, by the game's own abort:
  `MapMemory ... 100000 bytes of 0x0 ... REFUSED`, then `Break` from nn::os::CreateThread (the loader's create_thread_watched
  between). The thread is `SceneGraphicsDrawer::Calc` (main+471a54; the object made at main+461de0, its stack asked of a heap
  passed in, at main+461eb4: main+1949e0(size, heap, 0x1000)). The heap gave nothing.
- That heap is the stage's scene heap (a frame heap: allocs.c doesn't see it; heaps.c says "another kind of heap"). The scene
  heap is what is left of the sequence heap (2549.8 MB at the first stage, 2594.8 at the second, with the 20:52 table). In it,
  in order: MultimediaHeap 80 MB, PhiveDynamics 8, the voxel heap, six ActorCreateHeaps of 20 MB: 2163 MB to their end; the
  rest is the stage's own pieces: 388 MB at the first stage (it used some 367), 432 at the second, which ran out before its
  load was over. The 22:54 setup gave the voxel heap all of the 300 MB the pool gave, so the room beside it didn't change.
- The 1 MB stacks of the voxel code's own workers come from SceneInitializeTempHeap (15 MB, 2 MB each, five a stage).
- The halved textures looked blocky on the console (most of Bananza's texture memory is ASTC 5x4, 815 MB, and 8x8, 490 MB, of
  1864 MB in romfs/Tex; OoT's mostly ASTC 5x5 and BC). Halving only textures of 1024 and more would take 233 MB off all of
  them (13%%), of 2048 and more 57 MB (3%%).
- Now: no texhalf, the pool 450 MB, the voxel heap 2060 MB: the second stage should keep some 68 MB in the voxel heap, and
  has 80 MB more beside it (512). How much beside it needs in all is not known.
- Beyond: the main levels want the voxel heap 300 MB or more larger again. The process has 6869 MB; the game is told of 6168;
  the loader's large pieces sit in Civ VII's spare code pages (452 MB, some 380 MB of them free), which the game's heap can't
  take: only a heap of the game's made there in place of its parent (the allocation hook) could use them. Not done.

## Metroid Prime 4: the request it waits on (2026-12-11, 23:00 run, ipclog)

The last message sent is to sm: (the service manager), command 1 (a service by name), right after nv::InitializeGraphics's
12 MB transfer memory; it is never answered. sm holds a request for a service no one has registered yet, so the service the
game asks for isn't there for this program. The next log names it.

## Bananza plays the second stage; GameShare; Metroid Prime 4 is of the older kind (2026-12-11, 23:27-23:34 runs)

- Bananza, the setup of 23:25 (no texhalf, pool 450, voxel heap 2060): into the second stage and on ("bananza works now"). Its
  voxel heap there 195.3 MB free at the least, 182.5 in one piece (the first stage 307.5): the second stage takes 112 MB more of
  it than the first, not the 240 the stages' table suggested. The 40 MB loads into it were refused 49 and 46 times and given
  later, as before. No mapping refused.
- The run ended when the user tried GameShare (local): the game calls nn::streamplay::Initialize (main+186f7f0), the service
  stpl:u, which Civ VII's process isn't given; the loader's stand-in answers commands 1 and 9 with nothing, and the SDK ends the
  program (result 2a2, Break from sdk+6ac46c). GameShare needs the console's own streaming service: not something a stand-in
  can give.
- Later levels: the main levels' pools in RSDB/VoxelHeapSize are larger again (Forest, Island, Storm: Raw, Hermite, octree and
  fixed some 530-560 MB over the first stage's, where the second stage's table said 240 and took 112). With the second stage's
  ratio they would want some 120-250 MB more than the 2060 MB here; and their room beside the voxel heap is not known.
- Metroid Prime 4: the request it waits on is sm: for "nvdrv", the Switch's own graphics service: its program (the Switch 2
  Edition too) draws as a Switch game does (NVN over nvdrv, a 12 MB transfer memory for nv::InitializeGraphics). sm holds the
  request, never refuses it: nvdrv is in Civ VII's signed list (Civ VII 0100c3601518c000 is itself a Switch 1 program: nvdrv,
  vi:u; 49 services; `adhoc/npdmsvc.py`), so no one has registered it. Likely (not proven): on a Switch 2 a Switch 1
  program's graphics are served by the compatibility modules loaded into its process (system title 0400000000000837), the
  very block kaiHEN replaces for the loader (the 508 MB spare code pages). Metroid Prime 4's package holds only 010019a01e2f2000,
  a Switch 1 program (nvdrv, vi:u, no stpl:u), despite its name; Tears of the Kingdom's holds 0400f2c0115b6001, a Switch 2
  program (stpl:u, ngc:u, no nvdrv), as OoT's and Bananza's do: the kind the loader runs.
- GameShare: stpl:u is not in Civ VII's signed list (the console said 1015, not allowed); the list is signed by Nintendo.

## Metroid Prime 4: the Switch 2's code for Switch games (2026-12-11, night)

- kaiHEN's launch report (logs/kaihen/layeredfs/r-launch.txt): for Civ VII, the system loader mounts a second program,
  0400000000000837, with three modules (compat0 9 KB, compat1 66 KB, compat2 29 MB, compressed) and its own main.npdm.
  These are the "three unnamed modules" of 2026-12-08, loaded where subsdks go (between main and sdk). kaiHEN serves
  hbloader for all three while `all.stub` is there: their place became the loader's 508 MB of spare code pages.
- Civ VII is a Switch 1 program; under it nvdrv is allowed but never answered: no process serves it. The likely reading
  (to be proven from their code): a Switch game's graphics on a Switch 2 go through these modules, in its own process.
  So a Switch game (Metroid Prime 4) under the loader needs them loaded with it, in the order the system gives them.
- No copy of them was on the PC (census.c's dump, never called since, took only 256 KB of each piece's code).
  A one-time dump copies them off the console. Next, on the PC: what they export and import, which
  services they ask for; then the loader loads them beside a Switch game's modules (main, compat*, subsdk*, sdk).

## Metroid Prime 4: the Switch 2's code for Switch games, read and loaded (2026-12-12)

From the console's own memory (a one-time dump, `logs/nx2-flow/0100c3601518c000/hostcode*`; the modules never ran:
kaiHEN's hbloader stood in for rtld, so they are as the system loader mapped them, unrelocated). PC tools in
`adhoc/compat/`: `modules.py` (images and layouts), `linkcheck.py`, `dis.py`, `uses.py`, `svcnames.py`,
`mknso.py` (the card's files).
- **Three modules, after main, before the subsdks and the SDK** (the console's order): compat0 nnCompatTrampoline (8 KB code;
  per-game patches, `nnCompatPatchFor<code>*`, and two tables with markers a system loader would read), compat1 nnCompatThin
  (48 KB code: 773 `pfnc_nvn*`, nn::fs/nn::os overrides, its own `nnosInitialize` and `nninitInitializeSdkModule`), compat2
  nnCompat (44 MB code, 17 MB read-only, 4.6 MB data, 152 MB bss: nv::InitializeGraphics, nvnBootstrapLoader, nn::vi, movie,
  album, oe, its own GPU client). Their names come first in the lookup order and take over 383 of the SDK's, 139 of subsdk0's
  and 6 of main's. With Metroid Prime 4's modules every name they ask for is found (only two weak ZSTD trace names aren't).
- **How the Switch game's graphics get there**: the SDK's nv::InitializeGraphics asks sm for "nvdrv", which no one serves on
  a Switch 2 (the black screen: sm holds the request). nnCompat's own nv::InitializeGraphics takes its place; nnCompat answers
  the nvdrv names inside the process (its service wrapper looks a name up in a table of its own before asking sm).
- **Its settings** (`nn::compat::CompatibilityParameter`): nnCompatThin's nnosInitialize takes the SDK's place, asks the kernel
  whether its second argument is memory the program may write, and if so reads a pointer at +8 of it: the settings. That
  argument is what rtld hands nn::init::Start, the program's arguments block (u32 size, u32 length, 0x18 reserved, the
  arguments); the SDK's nnosInitialize reads the same block. The settings: 11 entries of {pointer, s32 size} (stretches of the
  game's modules, their api_info, where "SDK MW+Nintendo+NintendoSdk_nnSdk-<version>" is: Metroid Prime 4's sdk has
  19_3_15; without such a name the code ends the program), a count at +0xB0, and four u64 of flags at +0xB8 (graphics),
  +0xC0 (movie), +0xC8 (audio), +0xD0 (the rest), read by nn::compat::Get*ControlData; nnCompat tests single bits of them.
  **The console's own block was not seen**: in the dump the arguments block (after rtld's memory: 0x1000 bytes, length 1)
  had 0 at +8, with kaiHEN's code in rtld's place. The loader now makes the block, with the two api_info stretches and no flags
  (0: none of the console's per-game changes). Not known: whether Metroid Prime 4 gets flags on a console of its own.
- **Its modules' records** (rtld's ModuleObject): nnCompat's nn::ro::LookupNextSymbolForCompat walks g_pAutoLoadList from the
  list's +8 to the module after (the SDK walks it so too), and finds the caller's module by base (+0x28) and size (+0xB8),
  the Switch 2 layout (Metroid Prime 4's SDK 19.3 uses it as well: its modules begin with the word 1). It reads its own
  record's +0x20 to choose: a word there means the older layout (base at +0x20, the caller's memory asked of the kernel).
  The loader's list ran the other way (its +8 is the module before) and left the size at 0; for a game with the compat modules
  it now links the list the console's way and gives the size; for every other game nothing changed.
- **The applet service**: nnCompat opens its own object on appletOE with command 2000
  (`IApplicationProxyServiceForNxCompat` -> `INxCompatApplicationFunctions`), then asks it commands 2020 and 2030 (2030 must
  hand back a handle). The loader refused 2000 (it answers the root object's commands itself); now it sends 2000 on to the
  system, on the host library's session, as the other applet objects are.
- **In the emulator** (hosted as on the console, Metroid Prime 4 with the three modules; `kept/mp4-host/c3-log.txt`):
  six modules linked with nothing missing, compat2 in the spare code pages, nnCompatThin's start read the settings and found
  the SDK 19.3.15, the SDK's start ran (a 3 GB heap), nnCompat reached the applet service, the system answered 2000 and 2020;
  2030 got no handle (the emulator's object for it is an empty stand-in) and the code ended the program there.
- **Console, 2026-12-12 07:36** (the 01:00 setup): everything as in the emulator up to nnCompat's own request for appletOE,
  which sm refused: 0x615, out of sessions. The console gives appletOE two sessions to a program, the host library's and the
  SDK's were open (the emulator gives more). The loader now closes the SDK's own session at that request (it is never used:
  every message on it goes to the host library's; its handle stays redirected, and closing it again is answered "done"), asks
  sm again for up to half a second while the applet service hasn't yet seen it closed, and leaves the code's session its own
  (not redirected). Only for a game with `compat`.
- **Emulator after that** (`kept/mp4-host/c5-log.txt`, c6 with the final loader; the emulator given an
  INxCompatApplicationFunctions whose 2030 hands back an event, `emu/lichii-nxcompat.patch`, local only): nnCompat
  attached the event, waited for the message that the program has the screen (given by the loader as for every game),
  asked 2010, the SDK's start went on (aoc:u, ectx:aw, pctl, time:u; pctl:s/a/r are not in Civ VII's list: refused on the
  console as for OoT, which goes on), the heap was set (5858 MB), **nnMain ran**, the ROM and the save were mounted, and
  `nv::InitializeGraphics` (nnCompat's) asked the INxCompatApplicationFunctions object command 2000 for a handle, the GPU's
  as it looks. The emulator has none to give (a Switch 2 GPU service it doesn't have): **that is where the PC stops; the
  console's applet service is the one to answer it.**
- **Console, 2026-12-12 08:05** (the 08:01 setup): the second appletOE session was given (the SDK's closed first, no retry
  needed). The applet service answered INxCompatApplicationFunctions' 2000 with the GPU's session (`appletOE.000` in the
  log: its requests are TIPC-shaped, types 20-1518, every one answered 0). nnMain ran, hid was set up (npad, six-axis,
  vibration, touch), nn::vi opened the default display, the game asked nnCompat for all of nvn's functions and began
  nvnDeviceInitialize: NvOsDrvOpen and ioctls over the GPU's session, an event, svc 0x80 (a Switch 2 call on memory the GPU
  driver uses: set then cleared an attribute 0x20 on 8 KB, both 0). **The log stops there**, some 12 s into the run, with no
  fault told to the loader (the main thread was waiting in a system call). The console's own report of that end is read at
  the next start of the game (crash.txt, report.txt); the recorder is on for it from the 08:10 setup.
- **Console, 2026-12-12 08:11** (the 08:10 setup): the console's report of both ends: **2168-0002, a data abort** (not a GPU
  error; `GpuCrashDumpIsAttached: false`), 13 s in. The same place as at 08:05. In nnCompat's GPU memory manager
  (compat2+1a97a0): pin the range (1adcc0: svc 0x80 sets attribute 0x20), map it (1adae0 -> 1ae3c0: TIPC 0x77, cmd 103, an
  address, a size, a byte and a word; the answer's word at +8 is the result), unpin (1acde0) on failure or when unmapping
  (1aca80). The log: pin, TIPC 28 (a handle back) and 119 on the GPU's sessions, both 0, unpin. The recorder: the GPU thread
  (thread 12, the one that made the svc 0x80) was inside a request to a service at the end (svc.c's SendSyncRequest), the
  main thread waiting on an address (main+27b0c8), every other thread waiting; the thread that faulted wasn't seen (10 ms
  between looks). The loader's own fault handler is never called on this kernel. Next: the bytes of the GPU's messages.
  (Corrected at 08:22: "both answered 0" was the system call's result, not the message's. 119 was refused, see below.)
- **Console, 2026-12-12 08:22** (the 08:17 setup, ipcbytes on the GPU's sessions; 2168-0002 again, 16 s in): the bytes show the
  sessions are the Switch 2's GSV ones (Switchbrew, "Switch 2: GSV services"; command = TIPC type - 16):
  - UserSession (from INxCompatApplicationFunctions 2000): 4 BootWithRemoteMemory (process handle, ARUID 0x115, version
    0x8000000000000007), 497 CreateGpuSessionWithRemoteMemory (version 4, as Bananza's SDK in the emulator), 1402
    CreateNvDrv2UserSessionWithRemoteMemory (a CMIF nvdrv for the game's own SDK: Open, Ioctl, Ioctl3, QueryEvent, all 0),
    434 ExistsAddressSpace.
  - GpuSession: 11 GetEventIdRange (0-31), 12 CreateEvent, 21/22 the KUserWorkerSession, 41 CreateGraphicsDevice "NvRmGpu"
    (device 2), 33 CreateGpuAddressSpace (0x2000000), 203 (kind 1, GPU addresses 0x800000000-0xbfffffffff), 202 the gsv
    partition (0xc800000000-0xc8ffffffff). All 0.
  - KUserWorkerSession: **103** with [0x26faf05000, 0x26faf06fff], the byte 2 (the graphics device's number, compat2+1a93d0
    keeps it) and the event 1 (made by 12 just before; nnCompat waits for it after the answer, compat2+1adba0, and went on at
    once). **Answer: 0x2f3** (module 243, the GSV/GPU one; description 1). Then nnCompat unpinned the 8 KB and the game
    crashed. Switchbrew lists no 103 for that session; 101 CreateGpuMemory takes the same two addresses and two bytes (the
    memory passed to svc 0x80 with 0x20 first), and a Switch 2 game's own SDK asks 101 (OoT's sdk+468430: byte 0x18 = 0, byte
    0x1c = its kind) which the console grants. nnCompat has no 101 of that shape.
  - Not known: why the console refuses 103. nnCompat is the console's own code (read from its memory), so its GSV service
    knows 103; something the system sets up for a Switch game it starts itself (nnCompat runs from the process's start there)
    is likely missing.
- **The loader from the 08:41 setup**: for a game with `compat`, a 103 refused with 0x2f3 is asked again as 101 (byte 0x1c the
  device byte, then 0); a grant is handed to nnCompat as its 103's answer. The log says the memory's type and attribute and
  the remote memory then (`[gpu]` lines). Not tried on the PC: the emulator has no GSV service for a Switch program.
- **Console, 2026-12-12 08:43** (the 08:41 setup): the same refusal (0x2f3) and crash (2168-0002, 19 s in), and **no `[gpu]`
  line: the fallback never ran.** My test for a TIPC message was "no CMIF payload found", and the loader's payload() looks for
  "SFCI" anywhere in the buffer: an earlier CMIF message had left one at +0x40 (the log called the request "command 12" for
  the same reason). The 08:46 loader tests only the request's own words (type 119, six words, an appletOE.* session),
  checked against the bytes the console logged.
- **Console, 2026-12-12 08:49** (the 08:46 setup): **every 103 was asked again as 101 and granted** (memories 0x1000001 on;
  the memory: type 5, attribute 0x20, rw; remote memory 320 MB, 19 MB in use), the GPU maps (211) of them answered, **no
  crash**. The native SDK passes the same byte in 101 (sdk+4683c4 `ldrb w7, [x1]`, the device's number), so the 101 asked
  is the one a Switch 2 game makes. The game then ran for two minutes: two native images (the window's, UserSession 423,
  429, 315), the display opened (UserSession 305 InitializeDisplayContext with version 0x300040000, a native game's SDK
  0x300020000; DisplaySession 101 "default", 201, 212, 251, 111, 5, 51, 351, 359, and 231 again and again, which
  Switchbrew doesn't list: newer than its page), nnCompat's applet command 2001 at nvnWindowInitialize, and the recorder
  saw 343 nvnQueuePresentTexture (6-9 a second) and 1041 fence syncs. **The screen stayed black.**
  - Its threads were mostly asleep in the loader's log (log.c, waiting for the card): ipclog logged every message, the
    controllers' 1552 times. So it ran slowly.
  - The loader's "result" of a TIPC answer was read from a leftover "SFCO" (the same payload() trouble): every answer of
    the GPU's and the display's sessions read 0, the refused 103 too. A refusal on the display can't be seen in this log.
  - The same leftover decided whether a TIPC message went the short way (straight to the system) or the long way (where
    the 101 fallback is): with ipclog off it would have been chance.
- **The 09:xx loader**: for a game with compat, a message's type alone says TIPC (16 and up), never the short way, so the
  fallback always runs and a refusal is logged with its true result (300 at most); ipcbytes logs at most 8 messages of each
  kind. Metroid Prime 4's folder: no ipclog (deleted from the card), nowait, nowatch.
- **Console, 2026-12-12 09:05** (the 09:02 setup): **the game starts and shows its picture**, after 2-3 minutes of black (the
  loader unpacks the NUP's packed files in memory on every start, its thread waits for that: packed_read, game.c; nothing
  of it is kept on the card), and plays its first movie. Then it ended: the GPU worker's **104** (giving back GPU memory:
  (its number 0x100004d, event 2), the shape of 102 DestroyGpuMemory, as the SDK's sdk+46bf94) was refused, 0x2f3, and
  nnCompat aborted at once (compat2+1acdb4). The 09:13 loader asks a refused 104 again as 102; before that it takes away
  the event's signal (svcResetSignal; the handle from the GPU session's 12 CreateEvent), since 102 signals the event once
  the memory is given back and nnCompat waits for it.
- **Console, 2026-12-12 09:14** (the 09:13 setup): **Metroid Prime 4 plays**, 60 pictures a second at the end, 104 of 320 MB
  of graphics memory in use; the 103s granted as 101 again; no [gpu] 104 line (no 104 refused in this run).
  - **It runs as the Switch game, not the Switch 2 Edition**, and can't do otherwise: the NUP holds one package, the Switch
    program 010019a01e2f2000 v0, its data the Switch's ("NX" paks, Z_198_NXPatch); main asks nothing of nn::aoc and has
    nn::ec::ShowShopApplicationInformationForUpgrade (the shop page of the upgrade). nnCompat's nn::pl::IsRunningOnOunce is
    `mov w0, #1`, so the game knows it is on a Switch 2. Nintendo sells the Switch 2 Edition as an upgrade pack (DLC); in
    Tears of the Kingdom's NUP that is two more packages: 0400f2c0115b6001 (a Switch 2 program, kind 0) and 0100f2c0115b7001
    (data, kind 2). A NUP with Metroid Prime 4's upgrade pack would be needed; if it holds a Switch 2 program, that runs
    as the native games do, without nnCompat.
  - **The menu's "Switch 2 Edition" name and cover are labels of the NUP's**, not the game's: a NUP package carries facts
    (1 NPDM, 2 NACP, 3 icon, 4 display version, 5 title, 6 publisher, 7 a 32-byte hash, 8 a label of its maker's, e.g.
    "tar_to_nup_totk_sw2_v143", "base"); the menu shows 5 and 3. Metroid Prime 4's package has only 1, 3 (a 256x256 JPEG
    with rounded corners, store art), 5 ("Metroid Prime 4: Beyond - Nintendo Switch 2 Edition") and 8 ("131072"): no NACP,
    no display version, no publisher, so they were written by whoever packed it. The other NUPs' come with their NACP's.
- Not done: the trampolines (per-game patches the system would apply; whether Metroid Prime 4 has one is not known).

## kaiHEN's sysres setting proven; Ocarina of Time ends when Link hums (2026-12-12, 18:36-18:39 runs)

- kaiHEN 23e59c7 on the console (setup of 18:25): `kaihen/layeredfs/r-launch.txt` lists Civ VII's `main.npdm` in the view as
  `source 0` (the native file; the two 87-byte notes in `exefs/` and `homebrew/` were ignored), and the loader's line says
  "the title this was started over has 24 MB" (GetInfo: 24576 KB). No edited copy of the game's file is needed any more.
- OoT, 216 s, ended 2168-0002 after the SDK aborted with 0xa99 (audio module, 5). The chain (where.py over the cached modules):
  main+f48128 calls `nn::audio::ListVirtualInputDevices` (the microphone list, asked when Link hums), whose
  `detail::` part aborts when `nn::audio::devmgr::Initialize()` fails; `devmgr::detail::InitializeImpl` returns 0xa99 when
  `ConnectToHipcService` (auddmg:u) fails. auddmg:u is not in Civ VII's list (1015); the loader stands in for it, and did so at
  the game's start (the same call, answered "none"). devmgr connects for each look and closes after.
- Why the second connect was refused: the request to sm: is TIPC (type 17), but the loader looked for "SFCI" anywhere in the
  buffer and found one the thread's earlier, longer requests had left; the request was not seen as one for a service, the
  stand-in was not given, and the system's refusal went to the SDK. The same misreading was found in Metroid Prime 4's log
  (2026-12-12) and fixed then for compat games only. Fixed for every game in nx2-flow 0d4111b (send_sync, stood_answer,
  family_given), and a service stood in for before now reuses its stand-in slot (24 in all), so repeated looks can't use them up.
- Emulator (hosted as on the console, auddmg:u refused by `<folder>/refuse`): OoT 300 s with the new loader, the stand-in at
  its start, nothing refused, no break. The second request (humming) is beyond what the emulator reaches. Not proven on the
  console yet. What humming then does: the game is told there is no microphone; whether it plays the song another way or does
  nothing is not known.
- The emulator hangs at boot every other start while it builds its saved shaders (`lichii-cache.v2.bin.booting` absent): an
  empty `.booting` file beside the cache makes it skip that (`run/user/cache/shader/<title>/`). Two runs of the new loader that
  hung so were taken for the loader's fault until the old loader was run the same way.

## Ocarina of Time's humming: the stream it never opened (2026-12-12, 19:09 and 19:32 runs)

- 19:09 (setup of 19:06, nowait on): ended again; the log stops long before the end (nowait: the last lines are lost), no break.
  Console report: 2168-0002.
- 19:32 (setup of 19:13: nowait off, recorder on; the start is slow without nowait): the second look at the microphones went
  through the stand-in (`the port stands in for "auddmg:u" again`, commands 0 answered), so 0d4111b works. The log's last lines
  are the game's first calls of `GetInputStreamState` (main+336ee48) and `PurgeInputStream` (main+336ee7c), then nothing.
- main+336ee20 (when the flag at +0x13aa0 is 1): if stream +0x53a8 or +0x5708 is not in state 2, both are purged, the game's
  pitch state reset (main+f48ae0: memsets only), and both started; no check that they were opened. `nn::audio::InputStreamType`
  is one pointer to the SDK's stream, set by OpenInputStream only when it opens; Close and GetState check it (null: state 0),
  Start/Stop/Purge/Read/GetFilledFrameCount/GetStatistics/gain don't (`ldr x0, [x0]` and on: Purge reads [null+0x340]).
  Told of no microphone (main+f480c0 returns when the list is empty), the game opened none, and the purge read address 0x340.
- Fix (nx2-flow, `mic.c`): those ten imports go to wrappers that, on a stream never opened, answer as a stopped stream (0, no
  frames, zero statistics, gain 1) and say so once in the log (`[mic]`); an open stream goes to the SDK's own. For any game.
  Humming then gets no sound in, so it should do nothing; the console has no microphone for a game started over Civ VII.

## A microphone through audin:u? The check (2026-12-12 evening)

- Civ VII's signed service list (ACI and ACID, 49 each) has `audin:u`, `audout:u`, `audren:u`, and not `aud:u` or `auddmg:u`. OoT's
  sound already reaches the console through the loader's local `aud:u` factory backed by audout:u and audren:u (svc.c), which
  the same audio service registers; libounce notes that `aud:u` command 0 gives the audio *input* manager, the one registered as
  audin:u. A Switch 2 game's microphone, though, goes through `auddmg:u` (devmgr: the list) and the Switch 2 streams (sysmix).
- Metroid Prime 4 (a Switch 1 game, nnCompat loaded) calls `nn::compat::GetAudioControlData`; nnCompatThin gives
  `nn::audio::GetAudioInName`: the Switch 1 audio input path exists on a Switch 2 for Switch 1 programs.
- `micprobe.c` (nx2-flow; `<folder>/micprobe`, OoT's only): on its own thread at start (the game doesn't wait), sm: on a session
  of its own (a request for a service no one registered is held by sm: until one does: nothing else waits behind it), audin:u,
  ListAudioInsAuto (or ListAudioIns, also when the first names none), OpenAudioInAuto (or OpenAudioIn) on the first input or
  the default, at 48 kHz 2 channels, start, two 32 KB buffers, up to four pieces with the loudest and mean sample of each, stop.
- Emulator (hosted as on the console): audin:u given at once, 1 input listed, OpenAudioInAuto refused by the emulator (its
  command 3 reads map-alias buffers only: "Invalid buffers"), OpenAudioIn "DeviceIn", 48000 Hz, 2 channels, format 2 (16-bit),
  started; no piece in 1 s (no microphone on the PC). OoT as before (look 1195, 24 textures), no fault.
- What the console's log will decide: if audin:u is given and pieces come back with sound (louder when one speaks), a game's
  microphone can be given through it (the next step: OpenInputStream and the rest on top of audin, behind a switch file).
- Console, setup of 20:06 (two runs, 20:06 and 20:07): Link hummed in both; `[mic]` answered PurgeInputStream, StartInputStream,
  GetInputStreamFilledFrameCount and GetInputStreamStatistics on the streams never opened, and the game went on (the first run
  was later closed from the HOME menu with no fault; the second played on at 59 a second). **The humming crash is fixed.**
- The check itself failed at its first step: `sm: audin:u: f601`. Not the console's answer about audin:u: the check had sent
  RegisterClient as TIPC with libnx's 8-byte PID placeholder (TIPC's RegisterClient has no data), and the console's sm: closed
  the session; the emulator's sm: took it. Fixed (nx2-flow): RegisterClient and GetServiceHandle as CMIF, as libnx sends them
  (the loader's own library, on the console), TIPC's correct form if that is refused. Lesson: a request the emulator takes
  proves nothing about its form: send the forms the library already sends on the console.
- Console, 20:15 (the corrected check): `RegisterClient 0; audin:u: 0`, one input `"BuiltInHeadset"`, opened `"DeviceIn"`
  48000 Hz, 2 channels, 16-bit; four 8192-frame pieces in 0.87 s, the loudest 6876, 931, 472, 383 of 32768 (means 762 to 46):
  **the console gives this program its microphone through audin:u.**
- OoT's request: StreamFormat {sample format 2, channels 1, rate 48000} (main+3f11464; the SDK reads the rate at +8 and keeps
  the 12 bytes at +0x114), 4800 frames; the game reads one 16-bit sample a frame (`ldrh`, then Q15 to float). State: Open 1,
  Start 2, Stop 1, Close 0 (+0x110). The second stream is opened on `GetTrueRawAudioInputDevice`'s name, "TrueRawAudioIn".
- The bridge (nx2-flow `mic.c`, `<folder>/mic`): the game's microphone calls answered from a ring the capture thread fills from
  audin while a stream is started; `mic_ring.c` (ring, rate and channel conversion) tested on the PC under ASan/UBSan.
- Console, setup of 20:25: **humming works in Ocarina of Time** (the user's report, 2026-12-12 evening; logs not looked at).

## Tears of the Kingdom and Welcome Tour, 2026-12-12 evening (console, the user)

- **Tears of the Kingdom plays:** a shrine played through without problems, with the first-table rule alone (`heap-less`).
- **Welcome Tour plays:** no problems so far, with its 1920×1080 patch.

## HDR and refresh rate on the console (2026-12-14)

The tester confirmed a visible HDR difference in Ocarina of Time and Tears of the Kingdom
and reported seeing 120 Hz with HDR enabled. The available Zelda logs predate that confirmation.
Welcome Tour's log records the loader requesting HDR, the SDK subsequently reporting HDR active
(format 1, 450 nits), and a separate call from the game to `SetDisplay120HzRefreshRateCapability`.
Welcome Tour had already reached 119 fps in earlier handheld tests. The HDR code reads the
supported refresh rates and requests HDR only. The log does not establish the active refresh
rate at the time of the HDR transition.

## Automatic heap redistribution over Civ VII (2026-12-14)

The loader can now handle a failed allocation within a heap even when no OS mapping was refused.
The process limit stays at 6869 MiB on the recorded hardware. This is a next-launch change to
the heap table, with the loader's existing trial and recovery checks. It does not move live game
objects or change the game's texture files.

* With `allocs` enabled, the loader looks for one unresolved large allocation class. For fixed
  sibling leaf heaps it checks name, parent, live size, observations, free-block size and
  untouched pages. It requires repeated failures, keeps half the donor's spare space and its
  normal growth margin, and caps the transfer at a quarter of either heap. The first qualifying
  donor with the most spare space supplies the entire transfer. The existing mapping fitter
  takes priority. Trials use `fit-next.txt`, `fit-before.zs` and `fit-state.txt`.
* Bananza's SubScene sits inside a variable-size scene. The 1770 MiB table from h-5 and h-6
  failed a 450 MiB request with about 415 MiB contiguous. The special rule checks that exact
  table, the surrounding scene size and five donor watermarks. Its 120 MiB increase comes
  from 70 MiB of measured cuts and 50 MiB of existing scene space. Both archived runs
  reproduced the h-8 table byte for byte. The 40 MiB requests that later succeeded in the
  current 2060 MiB setup should leave it alone.
* On a clean Bananza 3.2.0 folder, a separate starting profile uses the original table
  fingerprint `8530a053453d4548`, the previous automatic budget and the two observed amounts
  returned to the kernel (6190 or 6192 MiB). The second launch tries the p-8 layout
  (`9b6c8a0867714b14`, unpacked), with 6168 MiB reported and 2060 MiB for SubScene.
  It skips an existing table, manual memory settings, `noauto`, `nofit` and disabled mods.
  This is a profile based on earlier measurements. The loader does not infer arbitrary
  nested heap layouts.

**Verification.** The PC harness ran with AddressSanitizer and UndefinedBehaviorSanitizer.
`rowtest.c` passed, including retry detection. `balancetest.py` passed 15 synthetic checks,
two archived Bananza replays and nine starting-profile checks. `statetest.py` passed with
synthetic top-level measurements for the step-1 table, including two successive fits and
rollback. The Tears of the Kingdom fixture in `owntest.py` now uses the staged budget of
6192 MiB and matches the staged table. Its unrelated Silksong comparison still fails as it
did before this work. The loader generates a 17-byte audio patch and the PC setup has 35 bytes.

**Hosted emulator.** At 6194 MiB free, the clean Bananza measurement reported 6128 MiB,
then the next launch used the 6168 MiB profile and reached presentation call 32. The
resulting table matched p-8 exactly. Tears with the staged settings reached presentation
call 128. These were short startup runs without input. Gameplay and console validation of
the new loader remain open.

## Ocarina of Time: the game closed after the Weird Egg hatched (2026-12-14 and 15, console)

**What happened.** With the memory table of 2026-12-11 night (told of 6826 MB, TextureHeap 788 MB) the game ended with a
fault (error 2168-0002) within about 9 seconds of the Weird Egg hatching at Hyrule Castle, in every run that got there,
shortly after the game took its save picture.

**What it was not.**
- HDR: the same end with `nohdr`.
- The figure the game is told: the same at 6794 and at 6826 MB.
- The hatched item's textures: the same with them halved and with them at full size.
- A heap or a mapping running out at that moment: no heap had refused a request (`allocs.txt` of two of the runs:
  couldn't 0), no mapping was refused near the end, and the heaps read 13 s before it had room (CreateModelScene: 67 MB
  never written).

**What it was: the texture pool.** On 2026-12-11 the hatch had passed, with a larger pool. The same save, the same three
minutes, with the pool larger again:

| run | told, texture pool | files opened by the hatch | the loading thread ran | at the hatch |
|---|---|---|---|---|
| 2026-12-14 22:29 | 6794 MB, 831 MB | 10009 | not recorded | the game ends |
| 2026-12-14 23:49 | 6794 MB, 831 MB | not counted | 74% of the time | the game ends |
| 2026-12-15 00:08 | 6826 MB, 831 MB | 9260 | 51% of the time | the game ends |
| 2026-12-15 00:38 | 7026 MB, 1067 MB | 7371 | 0% | passes |

With 831 MB the game never stopped loading at the castle, and ended when the hatch added the item's files. Not proven:
that the game sizes this by the pool and not by the figure it is told, since both moved together.

**How the game splits its graphics heap** (the same in three tables):
- the texture pool (`agl::TextureDataMgr::InitializeHeap`) = the table's TextureHeap + 42.9 MB;
- CreateModelScene = the game graphics heap (ゲームグラフィックス) less the pool, less 34.6 MB.

CreateModelScene's fixed use is 336 MB. Two places ask it for 32 MB when its largest free piece has that, and for 18 MB
when not.

| table | told | texture pool | CreateModelScene | on the console |
|---|---|---|---|---|
| 2026-12-10 to 12-11 early | 7026 MB | 1067 MB | 367.5 MB | actors, items and effects went missing (full-size textures then) |
| 2026-12-11 midday | 7026 MB | 967 MB | 467.5 MB | played well, the hatch passed; one soft lock 14 minutes into a run |
| 2026-12-11 night | 6826 MB | 831 MB | 403.5 MB | sessions of hours; ends at the hatch |
| 2026-12-15 | 6962 MB | 967 MB | 403.5 MB | the hatch passes, with HDR asked for |

**The setting now** (`prepare.py`'s recipe): told of 6962 MB, TextureHeap 924 MB, the game graphics heap 1405 MB, the
other sizes as before. The pool has the size the hatch passed with on 2026-12-11, CreateModelScene the size of the long
sessions, and the 136 MB come from beside the heap (still 64 MB more there than at 7026). The recipe also puts `nofit`
in the game's folder: in each of these runs the game had 12 mappings refused beside its heap in its first three minutes,
and the loader's own fitting answers a refused mapping by taking from the heaps and lowering the figure, which is what
the pool can't give. In the emulator with the console's memory the game takes the table and nothing is refused; on the console the egg
hatched and the game went on.

**Not proven:** a long session at this figure.

## Splatoon Raiders: the ground drawn wrong, and the memory it took to draw it right (2026-12-15 and 16, console and emulator)

**What happened.** On the tutorial beach the ground in front of the player showed patches of ink colours for a moment
(texture reduction off), or was flat yellow all over (texture reduction on). Rocks, water, sky and characters were right.
The process had 0 to 2 MB free, and 15 or 16 mappings for texture files had been refused in the scene before.

**What it was: the ink maps were never made.** The game paints into maps of 8 texels to a unit of ground (`lsl #3` in
main+2b236a0 and in the code that makes them). For the first scene that is 1600 by 1600; for the beach seven textures of
6400 by 6400, 880 MB, in a heap of 915 MB of their own (main+2b39940, which goes on with another heap when its own can't be
made). In every run with the ground wrong, that set was never made and no request for its heap reached the kernel. In the
first run with memory to spare in the first scene the set was made, and the game then ran out loading the beach and ended
with a fault. Stock, in the emulator with all its memory, the same place is drawn right. Not proven: what the ground's
shader read in place of the ink maps.

**How much the beach needs.** With the loader hosted in the emulator and 8848 MB for the process: 7513 MB in use on the
beach, steady. Over Civ VII the process has 6869 MB: 644 MB short.

**Where the memory is.**
- The game keeps every resource file in an address region of its own (main+31cb780: one mapping a file, about 3080 of
  them, 3283 MB) and uses a texture file in place: the graphics pool is made over the file, by the size its BRTD block
  says (main+10b2980). So a texture made smaller in the file (`texhalf`) saved nothing here: the region stayed as it was.
  With `release` the loader hands the pages the cut file no longer uses back to the kernel (UnmapPhysicalMemory of a part
  of a mapping; the game frees the region whole later, and the kernel takes the hole). 436 MB for each 1000 files cut by
  one level, 544 MB by two (`two=512`). It works on a console.
- The baked light (`RBake_...`, 300 files, some 8008 by 7992) is left whole. Whether the game draws right with it smaller
  was not tried by itself.
- The loader's spare pages: 300 of its 413 MB idle while the game runs. With `lend` the game's requests for an address
  region of 6 MB and more are answered from them: 177 MB, taken by two shader archives and the graphics library's
  resources, which stay for the whole run. The graphics driver takes these pages for memory pools on a console.
- The table: ActorInstanceHeap 192 MB smaller (56 MB free on the beach after it), MountRomCache 40 MB smaller (never
  written in any run), and the figure told 128 MB lower besides (the end of the root heap, which no run wrote).
- A module's heap larger after its start than its entry in the table ends the game at its start (main+3e06b70: the entry
  less the heap's size, negative). Sound is 325 MB after its start whatever the table says (a pool of 300 MB is a number
  in the code), so the table can't take from Sound.
- Nearly 1.8 GB of the heap is never written by the scene, but it is pools taken whole at the start. A retail console's
  kernel gives no way to leave them unbacked.

**The setting now** (`prepare.py`'s recipe): told of 8632 MB; Actor 393 MB, ActorInstanceHeap 378 MB, MountRomCache 8 MB;
`texhalf` with `512 release two=512`; `lend`; `nofit` (the loader's own fitting had taken the table before this one back
after three short starts). In the emulator with the console's memory: the beach with its ink maps, 50 to 53 MB free, no
mapping refused. On the console (2026-12-16): the ground is right and the game plays, by the tester's word; no log of that
run was read.

**Not proven:** any scene after the opening ones; a long session. The margin is small, and the actor heap has 56 MB left
on a quiet beach.

## Ocarina of Time: loading models and dialogue (2026-12-17)

Two console crashes and a run with missing walls and NPCs all showed `MapPhysicalMemory`
failures (`10801`). The last logged totals were at least 1,024, 32,768 and 262,144 requests
respectively, including retries. These counts do not identify a particular missing file or
establish the cause of either crash.

Keep the 6962 MiB profile and the texture pool that passed the Weird Egg hatch. `texhalf`
now contains `512 release`: the loader returns unused whole pages after removing the largest
level of eligible textures. `lend` requests 208 MiB of spare pages. The loader can lend this
much when another contiguous block can hold the unpack cache and its 32 MiB margin.

Hosted emulator, 2033 MiB free after the game heap: no refusals on the Castle or Hyrule
Field saves with both changes. At the Market, the last logged refusal count fell from
65,536 to 32. The resident files included 40 Market NPC event scripts instead of 16.
With another 880 MiB available the updated profile had no refusals and the same 40 scripts.
These were memory checks with rendering skipped. They do not verify a particular conversation,
the ranch scene or stability over a long play session.

### Market actor loading (OoT 1.1.1, 2026-12-18)

The console still aborted when talking to the wizard. The 208 MiB loan and `512 release`
were active. The log shows at least 64 rejected mappings during that session. At
`main+3b37c3c` the actor task calls the abort wrapper after its load handle reports
failure (state 4). The log cannot identify the actor or establish why that load failed.

The released loader stays unchanged. The OoT profile writes the actor task's two
inline names to the log on the failure
path and then calls the original abort wrapper. A forced failure in the emulator
recorded `EventSystemActor` in both logs and kept the original return address.
The forced failure was confined to the emulator test.

`prepare.py` extends the 6962 MiB profile via `oot_market.py`. Both free-space queries
in `NinVirtualAddressHeap` report 256 MiB less to the resource manager, floored at
zero, to leave room for concurrent loads. The texture threshold falls from 512 to
256 pixels on both axes. This reduces 2,580 additional textures and may soften them.
The game heap, texture pool and 208 MiB loan stay unchanged.

| Headroom (MiB) | Texture threshold | Rejected mappings during Market load |
| ---: | ---: | ---: |
| Original | 512 | at least 32 |
| Original | 256 | 1 |
| 128 | 512 | 8 |
| 256 | 512 | 1 in each of two runs |
| 256 | 256 | 0 in each of two runs |

With 2033 MiB free after heap setup, the last combination also passed the six-slot
save list, Castle and Field loads without a rejected mapping or abort. The Market
snapshot included all 40 NPC event scripts seen with extra memory. Fewer Ranch models
were cached in the Field snapshot. These tests skipped rendering and used an older
save at the Market entrance. The console tester reported that the update worked.
Ranch visuals and long-session stability remain unverified.

## Metroid Prime 4: Beyond, Switch 2 Edition: a new game in Civ VII's memory (2026-12-24)

Title 040019a01e2f2001, version 1.1.0, main B4D29F87732CAE04B9613D4F863975AECF608C96. Offsets are main+X.

**The crash.** On the console the game ended with 2168-0002 each time a new game was started, after the difficulty was
chosen. The retail kernel gives no fault address. The emulator with the console's memory (`EDEN_NX2_APP_POOL_MIB=7119`)
ended at the same point:

- The game takes all of its heap at the start (6126 MB over Civ VII) and shares it out itself. Its pools are the same size
  with 8428 MB.
- When the first 3D place is made, the upscaler asks for a piece of 126,044 KB (817f0). The heap has no room, the answer is 0, and
  the game doesn't check it: it writes to address 0x1000 and on.
- With 8428 MB the same build goes past this point and on to the start of play.

**What was changed** (nx2-flow `civ7-2026-12-24`; the PAK row in `civ7-2026-12-27`):

| Change | Where | Effect |
| --- | --- | --- |
| 256 MB of each PAK kept in memory, not 512 (384 until 2026-12-27) | `fit.c`, the word at 8eb108 (52a40008 to 52a20008) | the PAK caches take 1,788,582 KB, not 2,650,495: about 840 MB less (384 MB each: 2,424,402 KB) |
| Spare pages when the heap is full | `mp4mem.c`, the allocator's table of functions at 1779648 | about 130 MB; the table of owners at 183c2f0 is replaced by one for every address |
| The queue with room for 3 entries | `fit.c`, hooks at 19dc4c and 19dcdc | the fourth entry (19dca0, 19dd30) is no longer written over the next record; a full queue is tried again |
| The Edition's own program over the shared data | `game.c`, `nx2fit.py` | the Switch 2 program is started, not the Switch one |
| The start of each PAK read 128 KB at a time | `game.c`, `<folder>/pakheaders` | no whole file is unpacked for a read of its header |
| The main menu's two movies are black, since 2026-12-24 only with a `blackmenu` file | `gl2.c`, `nx2_menu_black.h` | see the drawbacks |

The queue fix is for a real bug, but the crash went on with it. The memory changes ended it.

**Measured:**

| Run | Large pieces, the most (heap 6045 MB) | Spare pages lent, the most |
| --- | ---: | ---: |
| Emulator, spare pages only | 6032 MB | 123 of 130 MB |
| Emulator, spare pages and smaller caches, to the start of play | 5814 MB | 0 |
| Console, two runs, into the opening | 5573 and 5579 MB | 0 of 131 MB |

Both console runs passed the old crash point and were at 120 pictures a second at the end.

**Drawbacks:**

- With `blackmenu` the main menu's movies are gone: the loop behind the title screen, logo included (5.3 s, GUID 429f6aebf398dac0
  1584b644669b01bd), and the movie of the idle menu (28 s, 47d59d2c8110eff6 433c328946c439b4). Until 2026-12-24 this was the
  default; it isn't needed for the fix.
- Less of the PAKs is in memory, so the game reads the card more while it is played. The cost wasn't measured.
- HDR: the console runs above had `nohdr`, so the loader didn't ask for HDR. `nohdr` was taken out of the
  profile afterwards (2026-12-24); the tester played with HDR on the console and said it seems good.
- The offsets are for 1.1.0. Another version gets none of the code changes.
- One tester played it on one console. The longest logged run is a little over an hour. It ended in the soft lock below. The whole game wasn't checked.

**Tried, and not the cause:** reads through a buffer (`bounce`), and 60 pictures a second. The 60 limit also halved the
movies to 30 pictures a second; it was taken out. Without it every movie runs at its own 60.

### The soft lock at a movie (2026-12-27)

- Changed in nx2-flow `civ7-2026-12-27`. After some 70 minutes on the console the game asked for the movie 441e4fa93be91c8d 632988479250b29c. The movie never began, and the
  game went on drawing at 60 pictures a second, waiting for it.
- Cause: each movie takes one piece of 0x9384000 bytes (147.5 MB; 80 MB of it are the decoder's transfer memory). The heap had no free
  piece of that size, and the 131 MB of spare pages are too few for it (`NO ROOM` in the log). The game doesn't check the answer.
- `mp4mem.c` now keeps the pieces the first two movies were given and gives them to the next ones. If something else finds no room in
  the heap or the spare pages, a piece that no movie is using goes back to the heap. Off with `watch`.
- `fit.c` keeps 256 MB of each PAK, not 384, and deletes the earlier version's patch, which was of the same word.
- Drawbacks: up to 295 MB are held between movies, and the game reads the card more. The cost in play wasn't measured.
- Emulator, new game to the first area: six movies, no request without room. Large pieces took 5192 MB of 6045 at the most
  (measured with `watch`). A run with a heap of 5338 MB, 788 MB less than on the console, went as far as the opening;
  with 5108 MB the game ran out after the title screen, both movies' pieces being in use.
- On the PC, `mp4mem.c` itself against a small heap that is broken up: before the change the next movie finds no room, with it the
  movie gets its piece. Idle pieces go back when asked for; two million random steps gave no overlap and lost nothing.
- **Not run on the console yet**, and the movie it stopped at wasn't reached in the emulator.

### Its volume (2026-12-24)

- The other games here that use the console's audio renderer all end with the device volume's auto tune mode on; the speaker then
  reads back 1.059 at volume level 4 of 15, 1.122 at 5, 1.189 at 6, 1.413 at 9. This game binds neither that function nor the
  device volume's, so the earlier fix (leave the device tuning to the game) had nothing to pass on.
- `volume.c` `auto_for_game` turns the mode on for a game that binds neither, once its sink is added. The emulator's call is a stub.
- At level 5 that is 12% only, so the game's `game.cfg` also has `volume=150`. Above 100 the loudest passages can be cut off.
  **(not heard on the console yet)**

### The menu's own movies (2026-12-24)

- They are the default again: with them the console ran for over an hour without a crash, and a new game got past the difficulty in
  the emulator at 6126 MB. A file `blackmenu` puts the black clips in their place (10 MB for a decoder, not 80).

## Mewgenics: told 7900 (2026-12-19)

Title 04009b802881a000. The game has no table of heaps. It takes one heap of what it is told less 2048 MB. The loader's own
choice was 5618 MB, which gave a heap of 3570 MB and left 2451 MB unused; the game ended with 2168-0002. With `told` 7900 the
heap is 5852 MB and 169 MB are left. The console's log of that run goes on for six minutes with no crash report after it. The
file is in the game's profile in `prepare.py`. Nothing in the loader was changed for it.

## Nintendo Switch Sports Resort: multiplayer in table mode, and the memory after a match (2026-12-26)

Title 04008e001f098000, version 1.1.0, build 3941550A. Both changes are in the game's profile in `prepare.py`. Nothing in the
loader was changed for them.

### Multiplayer in table mode

- With two players or more and the console not on a TV, the game locks the sports it doesn't mark for table mode
  (`IsPlayTableMode`), in the sport select (36b92c4). The change leaves them open.
- The rule "this sport needs a TV" stands in four places: 335f020, 335d2d0 (the start of the TV notice), 403640 (the watch during
  play) and 453ad0. All four ask 31b1a00 first, whether the scene is the staff credits, and need no TV if it is. It now always
  says yes. Nothing else calls it.
- Another play mode has its own TV rule in the same four functions (335f0c4, 335d400, 453b18, 4037e0). What that mode is isn't
  known. Its rule is off too.
- Seven words in all. The resolution, the performance mode and the check of the controllers are left alone: each player still
  needs the controllers the sport asks for.
- The console played table tennis and basketball this way. Putting the console on a TV, or taking it off, during a match was not
  traced and not tried.

### The memory after a match

- The first session in table mode ended about 3 seconds into the scene after the second match. After the first match, the same scene
  had left the process 30 MB.
- 1219 MB were mapped outside the heap by then, while ModuleSystem had never written the last 425 MB of its heap.
- `told` went from 6446 to 6190: the heap is 256 MB smaller, the process has 256 MB more. The table of heaps is the same.
- Its table lists 235 MB as `AnnaReserve`. That name isn't in the game's program, and the heap was never seen in the console's lists.
- The tester reports that the game holds now. There is no log of that session, so the memory left with 6190 was not measured.
- Too little memory is the likely cause, **not a proven one**: the log shows no refused request, and there was no crash report.

## Switch 1 games (NSP, XCI) over Civ VII, and a console lock (2026-12-26)

The game loader reads only NUP files and doesn't bring the console's Switch 1 support code, so NSP and XCI files go
through LayeredFS: the menu unpacks them and the console starts Civ VII with the game's files. Upstream's menu never used
Civ VII as a donor (`never_donors`, at a user's request). This fork's menu does since nx2-flow `civ7-2026-12-26`.

Tried on the console with one game, Nidhogg 2 (`0100c8700b0b6000`, 64-bit):

- **Saves.** The stand-in module serves them from the card. Civ VII's saves were left as they were (`layered-log.txt`).
  Without `standin.nso`, or for a 32-bit game, the menu swaps the saves instead.
- **Language.** The game came up in Japanese, the console's language. kaiHEN doesn't patch a file served from `exefs/`, so
  the menu writes a copy of the game's `sdk` in which `nn::oe::GetDesiredLanguage` returns the chosen code, English by
  default. A game that asks for the language another way, or keeps it in its save, isn't changed. Nor is a 32-bit game.
- **Put back.** Once the menu couldn't put Civ VII's own folder back. The same message comes up on a PC when files are
  copied into `kaihen/contents/0100c3601518c000/` while the game is in its place. The menu merges such files now.
- **Lock.** The whole console locked when the controller screen opened for the second time. In the source: HEN armed for an
  R launch whenever R was pressed, also in a running game, and then kept Loader parked. The controller screen asks for
  L + R. The next applet waited for Loader, HEN asked PM about the running game, and PM was busy starting that applet.
  Malev's commit 41b199f (Olmectron/kaihen) describes and fixes this; it is ported to this fork. The user reports the
  lock is gone. No log shows the cause: HEN's log says nothing about R.

Since then R must be held until the homebrew menu appears, and does nothing while a game runs.

Not checked: 32-bit games, other 64-bit games, games with their own `exefs.nsp`.

## Stellar Blade in Civ VII's memory (2026-12-28)

`0400341027e14000`, build 7DD1A600, Unreal 4.26. It has no table of heaps: FMallocBinned3 maps the game's memory page by page.
What it may use is what it is told of less 4 MB (main+df26800; what is left at df26fd8, mapped and empty at df26fe0). When that
is used up the game ends itself. Over Civ VII the kernel has 5869 MB for it at the start, so it is told of 5850. Told of 8992
alone, it ran out as well: the game has to take less.

**In the loader** (`sbmem.c`):

- 394 MB of the loader's spare pages are lent to the game's allocator (table of functions at main+d779bb8), for pieces over 128 KB.
  Pieces the graphics code asks for, or aligned to 4 KB and more, stay the game's own.
- A thread sets `r.Streaming.MaxTempMemoryAllowed` (pointer at main+eb316d8) from the memory that is left: 100 MB with 650 MB left
  and more, nothing at 450 MB. While it stays shut, 4 MB go through after ten seconds if more than 350 MB are left.

**In the patch** (`prepare.py`, 25 words):

| Change | Saves | Seen |
| --- | --- | --- |
| Reflection probes 64, not 128 (an array of 1170 faces, RGBA16F) | 154 MB, by its size | drawn right, by the tester |
| Sky light's cubemaps 256, not 1024: three of 65 MB | about 185 MB, by their size | the large ones are gone from the log |
| Virtual-texture pools of half the size | about 62 MB, by their size | not measured |
| Distance-field atlas 256 deep, not 1024 | 192 MB, by its size | 64 MB in the log |
| Pools for textures 300 MB, meshes 200, idle render targets 200; no extra for cutscenes | not measured one by one | |
| The streamer keeps to its limits in a loading screen, and lets no load through for free | what the thread above needs to work | fast travel no longer ends the game |

How it failed on the way, each time for lack of memory:

- City to ship: 385 MB were taken within about a second, 269 MB of them textures. In a loading screen the streamer ignored its limits.
- Ship to wasteland: 64 MB asked for in one piece with 55 MB left. The game's own way of ending hung on a black screen.
- The menu, opened in the wasteland: it took the 235 MB there were.

The probes' data is stored for 128. The upload (main+972cea0) copies level by level, so it starts at level 1 of the data and puts
level n at n - 1, and the check of the stored size (main+ac92678) compares with twice the array's. `adhoc/stellar/uploadtest.py`
runs that code in Unicorn: 48 faces and levels right as built, 42 with the change.

**Not checked:**

- The last session was the tester's, handheld, and there is no log of it: how much memory was left isn't known.
- It ran with `sbmem` set to `watch` and `debug` on. The loader was the one of 2026-12-26 with these changes; since then the
  logging was put behind `watch` alone, and nx2-flow's change of 2026-12-27 for Metroid Prime 4 came in. That build hasn't run on the console.
- Docked play, the rest of the game, and any other build of it. The patch applies to 7DD1A600 only.
- Textures can look soft right after a place is loaded.
- A reflection-slot count below the 194 a level needs only made the array grow again: left alone.
- The 290 MB of the graphics memory limit ("remote memory") that stay unused can't be taken: it is a limit, not memory.

## The Legend of Zelda: Breath of the Wild, Switch 2 Edition 1.9.0: sizes in its code (2026-12-31)

`04007ef00011e001`, main `417ADA05F4C747CD9A2B408FF581A526`. Two starts on the console ended with 2168-0002 before the first
picture. The log's last line is the cause: `SetHeapSize 22d800000 (8920 MB)`, refused with 10801. The process had 6190 MB for
the game, and the game was told of 6126.

Tears of the Kingdom's way doesn't carry over. That game takes what it is told less a fixed part, and has a table of heaps in
its files. This one has no such table and asks for 8920 MB whatever it is told. Its sizes are constants in main:

| Where | What | Its own | Now |
|---|---|---|---|
| `main+1220`, `+1224` | the heap it asks for (nninitStartup) | 8920 MB | 6126 MB |
| `main+8f9194`, `+8f919c` | root heap (nnMain): the heap less 64 MB | 8856 MB | 6062 MB |
| `main+f5363c` | the texture store, one block (`CompactedHeap(Main)`); 30 MB more with a flag | 3610 MB | 1406 MB |
| `main+f53698` | large resources (`ForResourceL`) | 1102 MB | 882 MB |
| `main+f5369c` | small resources (`ForResourceS`) | 675 MB | 490 MB |
| `main+13ed38c` | placed objects (`PlacementMgr`) | 528 MB | 343 MB |

The last three sizes are the game's own: its code has them for another mode. Left as they are: 996 MB for a fixed heap with
792 MB of texture work in it, and 268 MB for movies.

The game turns the console's auto tune mode for the output volume on by itself (`main+bc3338`), as Tears of the Kingdom does.

Seen: in the emulator with the console's memory the 6126 MB are given (67 MB of the process stay free) and the game draws, over
1,600 pictures in about two minutes. The tester then reports that it works on the console. There is no log of that run.

**The first sizes were wrong.** At first the texture store gave all 2794 MB and had 816 MB left. On the console textures went
flat after a blood moon and the game crashed some time later (the tester; the log ends at 60 pictures a second with no error).
`main+f5363c` was taken for a cache of resources, but the block is handed to the texture manager (`main+11c9b84`). Measured in
the emulator, in the opening's first room:

| Free, MB (least seen) | First sizes | Now |
|---|---|---|
| texture store | 177 of 815 | 957 of 1405 |
| large resources | 365 of 1101 | 145 of 881 |
| small resources | 602 of 675 | 426 of 490 |
| placed objects | 505 of 528 | 336 of 343 |

The runs ended at slightly different moments in that room, so the two columns don't compare use exactly. With the first sizes the
room took 638 MB of textures. That the store ran full explains the flat textures; that the crash has the same cause is
likely, not proven. The loader logs the room in these heaps as `[bwmem]` now (`bwmem.c`), when it changed.

`main+13ed38c` is past 16 MB: its patch must be IPS32 (`ips.py` does that by itself). A plain IPS file cuts the address to
`main+3ed38c` and overwrites other code.

Not run on a console with these sizes. Of two emulator runs one went into the room, and one stayed on the white picture before it
for some four minutes until it was stopped; the cause isn't known. The emulator's software renderer ends as the first 3D place appears, with the first sizes
too, so the open world, a blood moon and the DLC aren't checked. Large resources are the tightest area now. The game's files also
have smaller textures (`.Tex`, 2.6 GB) beside those it uses here (`.TexH`, 8.3 GB): a way left if 1406 MB are still too few.
