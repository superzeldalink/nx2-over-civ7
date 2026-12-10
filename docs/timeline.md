# Timeline

Times are local. "Console" = a run on the Switch 2; everything else was done on the PC.

## 2026-12-07
- Lazy memory (port of Ounce2NX's) built into the loader. **Console:** its self-test fault ends the program — the retail
  kernel hands no faults to a program. Page-on-touch is out for good.
- R launches found to run with Civ VII's own signed `main.npdm`: system resource 2 MB, too little for Welcome Tour (16 MB) and
  OoT (48 MB). kaiHEN changed (branch `r-launch-npdm`) to take a checked npdm with more.

## 2026-12-08
- **Console:** larger system resource works (65536 KB in the log). Welcome Tour then runs out of whole-process memory.
- kaiHEN: R launches read `/kaihen/contents/<id>/homebrew/` (stubs for the host's modules). **Console:** `main.stub` and
  `sdk.stub` work (~155 MB freed); the system resource must come from `exefs/main.npdm`.
- OoT stops at the same spot in every run: its heap is below its 6027 MB of fixed heaps. First smaller table by hand (TextureHeap
  2400 → 1024 MB). OoT always takes heap = told − 2802 MB; with told 7654 it gets past memory and loads, then its SDK aborts on
  the refused `auddmg:u` → the loader stands in for it.
- `r-launch.txt` diagnostics: Civ VII's ExeFS is main, npdm, rtld, sdk; the three extra modules are system title
  `0400000000000837`, the Switch 1 compatibility code. **Console (evening):** replacing them frees nothing — a fixed 512 MB
  budget.
- kaiHEN RO commands 65020/65021 and the loader's `spare.c` built: the loader uses that block itself.
- OoT "step 2" (guessed cuts of six more heaps) staged at the user's request to try several things at once.
- **Console (21:42):** the old RO still ran (a new one needs HEN started again). Step 2 died in audio setup: the Sound heap cut.

## 2026-12-09
- **Console (00:02):** new RO loaded; spare block and in-place modules work (host keeps 132–200 MB). OoT step 2b (Sound
  restored) still stops at boot: the other guessed cuts are not safe either. Back to step 1. Lesson: no cuts by guess.
- Welcome Tour: refused at 6.3 GB, always on the same request; `[touch]` shows 1.9 GB + 1.2 GB of GPU pools never written.
- Overnight: the "out of memory" ends of both games traced to the loader itself (`fopen` on a game thread → libnx ends the
  program). Fixed. OoT's code read: the hard-coded 2802, the heap classes, the module order.
- **Console (08:25):** the fix holds. OoT keeps playing after refusals and ends itself at a door (a required resource). Welcome
  Tour still asks 6.3 GB.
- Loader `heaps.c` (reads the game's heap tree), the nx2-fit tools, the PC emulation of OoT's heap code, the fit (`fit.c`)
  with its trial and way back, the PC test suite.
- Welcome Tour's 22-word patch (1080p buffers), found by code pattern, checked by emulating the game's buffer registration.
- **Console (evening): Welcome Tour runs.** OoT no longer ends at the door but shows black with music or aborts on a null
  allocation; the reader's rows were full before the big heaps existed, so nothing was fitted.
- Reader with 2048 reusable rows, `allocs.c`, a trial table staged (told 6998, TextureHeap 640 MB). Loader built 20:03 — the
  last build that ran on the console.
- **Console (late):** OoT boots with the trial and loads a save; black after that, refused at ~2.03 GB beside the heap (really
  used). TotK ends at its first heap request. Bananza crashes after its first menu. Silksong has no sound and a black screen
  after the intro text.

## 2026-12-10 (no console)
- Logs read. Fixes staged for all four: OoT trial 2 (told 6654 + four patched words), TotK (`heap-less` 1076, told 6130,
  TextureHeap 1618 MB), Bananza (SubScene 1500 MB), Silksong (FMOD output patch, video clock fallback).
- The loader measures "told − first heap" itself; heap lists at +0xD0 (Bananza); patches on trial like tables (04:59 build).
- `prepare.py`: one script makes and checks the whole card folder, by engine; it reproduces the hand-made files byte for byte.
- The user's requests of the day: the quiet sound, a note about automatic switch-offs, documentation, repositories, patching
  on the console.
  - Sound: path read through the SDK and two games; cause not proven; logging and a volume boost built (`volume.c`).
  - `notice.txt` and the menu's "Automatic changes" row and viewer.
  - The loader makes a first table by rule and a Unity game's patches by itself (`fit.c`); same bytes as `prepare.py` on the PC.
  - Loader built 07:27, menu 07:58, both staged; these notes; the repositories.

- **Console (08:13–08:34), the first round of the day:** Tears of
  the Kingdom runs fine. Silksong starts and plays with both patches (they held), its sound is noise. OoT: trial 2 applied,
  same black screen. Bananza: menus, then a crash at the stage load. Games start in Japanese (the console's language).
- 08:40–09:05: game.cfg `language` (English by default) in the loader and a Language row in the menu; the loader logs what an
  AudioOut is and plays; OoT's run read (short by one 19.8 MB file) and trial 3 made (80 MB more beside the heap); new setup.
- 09:09: Bananza's run read and its stage set-up emulated (the scene heap needs 2029 MB, had 1962): a table of five sizes
  staged as a trial; the loader's heaps reader enlarged to 8192 rows; the setup replaced.
- 09:16: the staged folders compared with what the console ran (tables by checksum: the same). Silksong's patches marked as
  proven in `prepare.py` (the console had ended their trial; copying it would have started it again). Bananza's trial narrowed
  to the two cuts the readings support (GSys, StationedResource).
- **Console, second round (about 09:05–09:16), with the 09:09 setup:** "oot, silksong, bananza same". Language works. OoT: no
  mapping refused any more, still black. Silksong: the logged buffers were silence. Bananza: its table was refused by the
  loader (the figure told unchanged), so nothing new ran; the reader got the whole tree.
- 09:20–09:30: the loader takes such a table; `prepare.py` runs the loader's fit.c over a staged trial; Bananza restaged
  from the whole reading. (A usage limit stopped the work until 12:30.)
- 12:30–12:50: Silksong's noise read from the code (float mixed into 16-bit buffers) and two words added to its patch; the
  loader logs buffers that are not silent; OoT's trial ended from the PC; Bananza's VoxelSystem cut backed by the code. Setup
  of 12:48.
- 12:55–13:10: OoT's black screen read from the second round's files: not the movie, not memory; the loading fade of a load
  that doesn't end, the player's heap made and ended within seconds. Two switches in the loader (`opens`, `heapsay`) for
  one more run. Setup of 13:04.
- 13:20–15:30: the user asks for an emulator. All Switch 2 emulators on GitHub are forks of Eglantine; Lichii taken and built
  from source without sudo (12 minutes), with a Vulkan device computed by the processor (lavapipe) since this machine has no
  graphics card. Run shut in a sandbox with no network. Ocarina of Time starts a new game and reaches the forest scene in
  it; the loader's own reader of heaps reads the game's memory through the emulator's debug server (`docs/emulator.md`).
- 15:30–18:50: OoT's black screen reproduced in the emulator with the console's table (black with the loading icon for 9
  minutes; the forest with the game's own table). One change at a time: the cause is the texture pool (640 MB never finishes
  a load, nor 770; 900 and 1024 do). The emulator's pool made settable (`EDEN_NX2_APP_POOL_MIB`, a local change): with 6339
  the game is told 6192 MB as on the console, and the console's own set-up goes black there too, with the console's refusal
  code. A table that passes there: TextureHeap 1024, ActorInstanceHeap 200 MB, told 7026. Staged; setup of 18:48.
- Evening, console: **Ocarina of Time plays** with the setup of 18:48 (the user). The first table found on the PC bench
  worked on the console at the first try.
- 19:25 logs back: OoT played about seven minutes from the user's save, up to the Kokiri Sword's chest, which didn't open;
  it stuttered. Silksong's sound right. Bananza faults about 45 s in, with either table. The working set kept
  (tags `good-2026-12-10-evening`).
- 19:41 loader: heap reader on core 4 at priority 59; `<folder>/nowait`. OoT gets `nowait`, loses `allocs`; Silksong proven.
  Setup of 19:44.

