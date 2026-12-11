# A Switch 2 emulator on the PC, for reading what a game does with memory

Started 2026-12-10, on the user's suggestion ("can you emulate S2 to run the NUP? to see how the heap, memory usage?").
What it is for: the console can only show a game's heaps up to the moment it dies, and only under the cut table it was
started with. In an emulator the same game file runs with all the memory it asks for, or with exactly the console's table, and
its heaps are read by the loader's own reader. A stuck load can be looked for on the PC instead of in a round on the console.

## Which emulator

All Switch 2 emulators on GitHub (looked at 2026-12-10) are forks of one, **Eglantine** (itself from Eden / yuzu). Taken:
**Lichii** (`zortos293/Lichii`, branch `nx2`, GPL-3): the most active fork (release build 596 of 2026-12-08), it reads `.nup`
files itself, and its community site has reports for the games here (Ocarina of Time: 563, median "Playable"; Bananza: 36,
median "Runs"; Tears of the Kingdom S2: 3, mixed; Silksong S2: none). Those are players' reports, not checked here.

Not taken: recompilations of single games to PC programs (they run the game's code on the PC itself), and the forks that
differ in graphics speed only (it does not matter here).

## Where it is, how it was built

Everything is under `../eglantine/` (outside the workspace; nothing of it is in a repository of ours).

| Folder | What |
|---|---|
| `lichii-src/` | the source, commit `24eb7b08` of `nx2`, unchanged (`git status` clean) |
| `env/` | a micromamba environment from conda-forge: gcc 13, SDL3, ffmpeg and the rest (no sudo) |
| `lichii-build/bin/eden-cli` | the command-line front end (SDL, no Qt), built in 12 minutes at 16 jobs |
| `configure.sh`, `build.sh`, `compat/` | the build as it was done: two things the old glibc of the environment lacks are supplied (`gettid`, `-lanl`) |
| `gfx/` | a second environment: Mesa's **lavapipe** (a Vulkan device computed by the processor) |
| `run/` | where the emulator runs: `user/` (its settings, saves, caches: "portable mode"), `run.log`, `sdl2-config.kept.ini` |

Built with the web service, the update check and the room server off. No keys, no firmware, no prebuilt program were
downloaded; a `.nup` needs none of them.

## How a game is run (`emu/`)

- `emurun.sh <vk|null> <seconds> <game.nup> [NAME=value ...]` starts it inside **bubblewrap**: no network at all (checked:
  only `lo` inside, the file server unreachable), every file read-only but `run/` and the folder of the socket file, ended
  after `<seconds>` at the latest.
  - `vk`: drawn by lavapipe under an X server of memory only (Xvfb). 10 to 18 frames a second in Ocarina of Time's first
    scenes on this machine (24 cores, no graphics card). Screenshots work.
  - `null`: the emulator's "Null" renderer. **Not usable**: the game waits four seconds for every frame (the fences of the
    graphics queue are never reached), so it gets nowhere.
- The emulator's debug server (`EDEN_NX2_DEBUG_SERVER`, 127.0.0.1:6545 inside the sandbox) is reached from outside through
  the socket file `/var/tmp/nx2-emu/dbg.sock` (`sockrelay.py`). `emucall.py <method> [params]` sends one request: `status`,
  `screenshot`, `input_sequence`, `read_memory`, `log_tail`.
- `memtest` with `emumem.py` reads the game's heaps: the loader's own `heaps.c` over memory fetched in pieces of 64 KiB.
  A look at 1971 heaps fetches 64 MB and takes about half a minute (most of it the search for the first heap).
- `emudrive.sh <out> <rounds> <title id> [button]`: rounds of presses, a screenshot and a reading of the heaps, unattended.

Things that had to be found out:

- No sound device here: the emulator's sound library stops the program (`alsa_init: Assertion`). Setting: `[Audio]`
  `output_engine\default=false`, `output_engine=3` (none).
- The emulator saves what a run was started with as its settings (a run with `-n` left "Null" as the renderer for the
  next). Each run now starts from `run/sdl2-config.kept.ini`.
- A value in the settings file counts only if the line `<name>\default=false` stands before it.
- lavapipe stopped the program once after 224 s (`LLVM ERROR: Cannot emit physreg copy instruction`, while building a
  shader). Run since with `LP_NATIVE_VECTOR_WIDTH=128`.
- The emulator changes games by itself ("built-in patches"). For Ocarina of Time two of them change what the game does with
  memory: "Max Resolution" and "Texture Pool x2". They are switched off in the kept settings (`[DisabledAddOns]`); the ones
  about frame rate are left on (they keep the game's speed right at a low frame rate).
- `pkill -f eden-cli` from a shell kills the shell too (its own command line holds the words): `pkill -f "[l]ichii-build/bin/eden-cli"`.

## What it gives the game, and how the console's condition is made

- A Switch 2 game always gets the emulator's 12 GiB layout. Ocarina of Time asks for a heap of what it is told less 2802 MB:
  **6860 MB** here, against 3772 MB on the console (told 6574).
- The console's condition is put on as a mod of the emulator's (`run/user/load/<TITLE ID>/<name>/`): `romfs/` with the
  console's table of heaps, `exefs/<build>.ips` with the console's words, and one word more for the emulator only, which
  fixes the heap the game asks for at the console's size (`mov x19, #0xebc00000` at main+260bbe8: 3772 MB).
  What is not the same then: the memory beside the heap (plenty here), and everything the loader answers in the system's
  place on the console.

## Ocarina of Time's black screen, on the PC (2026-12-10, 15:30–18:50)

**Reproduced.** With the console's table of heaps, its four words and its heap size (3772 MB) put on as a mod, the game shows
its logo and title, and after the press that starts a game it stays on black with the small loading icon: 14 screenshots alike
from 214 s to 550 s, frames still shown. With the game's own table and all the memory the emulator gives, the forest is on the
screen at about 152 s. So the cut table is why it is black, not the loader's services or files. **(emulator)**
(`docs/findings.md` said "memory is not why it is black": no mapping was refused, but that was the wrong test.)

An early sign, 30 s into a run (frame 312): how many heaps the game has, and how many actors' heaps are in ActorInstanceHeap.
The game's own setup: 1970 heaps, 1021 actors' heaps (153.6 MB, reaching 180 MB into the 325 MB). The console's: about 1290 and 389
(38 MB of 133).

One change at a time, from the game's own setup (heap as the emulator makes it, 6860 MB), actors' heaps at frame 312:

| change | actors' heaps |
|---|---|
| none | 1021 |
| the console's four words only (full table) | 1021 (and the forest shows) |
| Foliage 170 MB and the foliage word | 1021 |
| the heap 712 MB smaller (ModuleSystem keeps 45 MB free, as on the console) | 1021 |
| ActorInstanceHeap 133 MB (Actor 215) | 835: the heap is full (107 MB of heaps reaching 133.0 MB) |
| TextureHeap 640 MB (ゲームグラフィックス 1429) | 663 (71 MB) |
| the console's whole table and words, heap as is | 409 |

So two cuts of the console's table each stop actors from being made: the texture pool (2400 -> 640 MB) and the actors' heap
(325 -> 133 MB). The forest alone has 156 MB of actors' heaps reaching 184 MB. Not the cause: the foliage cut, the size of the
heap as a whole, the four words by themselves.

Tried and not enough (still black, about 390 to 660 actors' heaps): the console's table with ActorInstanceHeap back at 325 MB
(heap 3964 MB); with it at 200 or 250 MB paid for by the texture pool (573, 523 MB); with CreateModelScene at 637 MB and
ActorInstanceHeap 183 MB (heap 4092 MB). The table without the foliage word does not start at all (4 frames in 288 s): the pool
of 248 MB does not fit in a Foliage heap of 170 MB.

CreateModelScene is not short: the 270 MB it holds more with the game's own setup (606.1 against 336.1 MB) are the 12288 x 12288
texture that the console's words make 3072 x 3072 (288 MB against 18 MB).

### The texture pool (17:20–18:10)

How to tell a run got past the loading screen: the emulator's log gets lines `3D TIC` (3D textures, which only the gameplay
scene uses), at about 190–205 s with the driver's presses; soon after, lavapipe stalls on the scene's compute work and the
debug server stops answering. A stuck run has no such line and keeps showing frames (black, with the small loading icon).
The order on the screen with full memory: the opening movie (Link asleep at ~90 s, the castle gate at ~110 s), the title logo
at ~160 s, then the scene.

| setup (everything else the game's own, heap 6860 MB) | title's actors' heaps | past the loading screen |
|---|---|---|
| none | 1021 | yes |
| TextureHeap 1200 MB | 1021 (at 30 s) | (not run that far) |
| TextureHeap 900 MB | 895, the same at 47 and 133 s | **yes** (3D lines at 204 s, the stall after) |
| TextureHeap 640 MB | 717, the same from 48 to 275 s | **no**: black from 191 s to the end (320 s) |

So the console's 640 MB pool is a cause of the black screen by itself; 900 MB is enough to get past the loading screen
(the title then lacks about 130 of its actors: grass and props that wait for room in the pool).

What the pool holds: with full memory at the title, 1043 MB of its 2433 MB hold something other than zeros, spread over all
of it (the last at 2432.7 MB): the pool is not filled from its start (`blocks.py --written`, 4.5 minutes for the pool).
The pool's starting size reaches the allocator through a settings record (main+c2a368: `ldp x8, x9, [x19, #0x30]`, the
place the emulator's "Texture Pool x2" doubles), not from a word in the code.

The 2802 MB the game keeps beside its heap is not a budget anything else reads: the start-up code (main+260bbac) stores it at
main+4e90ea0, and only one function reads it there (main+10adb10), which checks that the table's `VirtualAddressMemory` (and
four other entries: MountRomCache and three more) is not larger than the code's own figure. What is mapped beside the heap is
what the game loads: 2384 MB in the emulator with full memory after six minutes at the title (`emumapped.py`; the code's
~100 MB included), 2340 MB on the console after a save.

Room inside the heap that the console's table does not use yet (free with full memory at the forest, and with the console's
table at the title): Movie 206 MB (empty after the opening movie; MovieHeap 205 MB is made in it for the movie), ProbeHeap 90
MB, GameUIWorkHeap 25 MB (all free), DestructionMgrHeap 21 MB, CreateModelScene 31 MB (with the words), Foliage Scene Heap
41 MB (with the word), ModuleSystem 45 MB. The pool at 900 MB needs 260 MB more than the console's table gives.

Two cuts that are not possible: the Movie heap (Event 21 MB, Movie 1 MB) ends the game 30 s in (a call through a null pointer:
the opening movie's heap of 205 MB can't be made); the table without the foliage word does not start (above).

### The console's memory on the PC (18:10 on)

The emulator gives a Switch 2 program a pool of 9809 MiB (12 GiB layout). A local change to its source (not in any repo of
ours, nothing sent anywhere): `EDEN_NX2_APP_POOL_MIB=<MiB>` in `src/core/hle/kernel/board/nintendo/nx/k_system_control.cpp`
(`GetApplicationPoolSize`; the diff is `emu/lichii-app-pool.patch`, on Lichii 24eb7b08); rebuilt with `./build.sh` in 25 s. With **6339** the game is told 6192 MB, the console's figure
(its own rule then makes a heap of 6192 − 2802 = 3390 MB: seen). The emulator uses 147 MB before the game's heap.
`EDEN_NX2_MEM_TRACE=1` logs the heap and every refused mapping; `emusummary.py` counts them. Run with
`EMU_ENV="EDEN_NX2_APP_POOL_MIB=6339 EDEN_NX2_MEM_TRACE=1" EMU_MAPPED=1 emu/emutrial.sh ...`; a heap above 4094 MB is
made with `mkmod.py --told 6192` (the second word: what is taken off what the game is told).

| setup, console's memory, the words, Actor 215 / ActorInstanceHeap 133, Foliage 170 | at the title: heap + beside (MB) | title's actors | refused | past the loading screen |
|---|---|---|---|---|
| pool 900 MB, heap 4032 (told 6834 on the console) | 4032 + 2224 | 898, 90 MB reaching 117 MB | none | **yes** (204 s) |
| pool 1024 MB, heap 4156 (told 6958) | 4156 + 2111 | 834, the heap full (reaching 133.0 MB) | none | **yes** (207 s) |
| pool 1024 MB, ActorInstanceHeap 200 (Actor 282), heap 4224 (told 7026) | 4224 + 2030 | **1021**, as with full memory (153.6 MB reaching 181 MB) | none | **yes** (192 s, as with full memory) |
| the console's set-up now: pool 640, heap 3772 (told 6574) | 3772 + 2220, then 2482 | — | **3** (0x10801, the console's code), at 204 s | **no**: black from 169 s to the end (322 s) |

The last row is the console's black screen on the PC, with the console's memory: the bench agrees with the console.
**Staged (setup of 18:48): the third row. It plays on the console (the user, 2026-12-10 evening).** — `prepare.py`'s recipe for OoT, told 7026, TextureHeap 1048576, ゲームグラフィックス
1504256, Actor 288768, ActorInstanceHeap 204800, Foliage 174080 KB, the same four words; the card's table is byte for byte the
one run here. Not seen on the PC: a save being loaded (the PC has no save of the user's; the runs start a new game), and
anything after the first scene.

What is mapped beside the heap gives way by itself: 113 MB less when the heap is 124 MB more, no mapping refused, about
70–80 MB left unmapped in both (the game's resource heap asks how much is free as it goes). A run of 2026-12-09 on the
console (pool 1024 MB, heap 4852 MB, so about 1340 MB beside) played at 41 fps until a door, where a file it needed could not
be loaded: that is how low the room beside can go, and well below 2100 MB.

With a 1024 MB pool the next limit is the actors' heap: its 133 MB are full at the title. The forest with full memory has
actors' heaps reaching 184 MB.

Tools of these trials: `emu/emutrial.sh` (one mod after another, a summary of each), `emusummary.py`, `blocks.py`
(the blocks taken in one heap), `emumapped.py` (MB mapped in all and in the heap), and in `adhoc/emu-2026-12-10/`:
`mkmod.py` (a mod from sizes, words and a heap size), `actors.py`, `across.py`, `cmp_heaps.py`.

## Driving by hand, and a save to load (2026-12-10, 18:50 on)

Why: the console loads the user's save; the PC runs had only started new games. The user's idea (2026-12-10): skip the
intro, get into the game, let it save, then start again and continue from that save; or use their own save.

- `emu/emustep.sh <out.png> [button ...] [wait:<frames>]`: one step by hand, then a screenshot and the frame count.
- The flow on a new game: a night field with the moon (~25 s), the title menu "New Game / Options" (A), the prologue (a
  narrated tapestry, then Link asleep, the castle gate: Plus, held Plus and held B did not skip it on a first start), Link's
  treehouse at night (~170 s), then the game.
- Faster drawing: `resolution_setup=0` (a quarter), `scaling_filter=1` (bilinear; it was FSR 3), `anti_aliasing=0` in
  `run/sdl2-config.kept.ini` (the half-resolution file kept as `.half`). Host-side only: the game's memory is the same.
  The prologue then runs at about 50 frames a second (20 before).
- `EDEN_NX2_NO_MESH=1` skips the task/mesh draws (drawing only): the stall that began at the treehouse moved on past it.
  Right after the treehouse it stalls all the same: about 2 frames a second, 15 lavapipe threads at full load (running, not
  compiling: a compile is one thread), screenshots time out. Which shaders: not known yet (the emulator's `reject_shaders`
  bisects them, one screenshot per step; `EDEN_NX2_SHADER_DUMP` lists them).
- **The user's save is on the card, not in the logs:** the loader keeps a game's saved data in
  `sdmc:/nx2-flow/<title>/save/` (`slot_00/progress.sav`, `caption.sav`, ...; `rom.c` `save_dir`, game.cfg `save=<slot>`
  for `saves/<slot>`). For the emulator it goes in `run/user/nand/user/save/0000000000000000/<profile>/0400486024DEC000/`.
  Loading it only needs the loading screen to pass, which the log shows (`3D TIC`) even when drawing crawls after it.

## OoT's missing sword (2026-12-10, 20:00 on; unfinished)

The user: the Kokiri Sword came out of the chest, shows in the pause menu, but Link has no sword model and can't swing.
Console logs (loader of 19:41): the sword's actor heaps are there (`Weapon_Sword_Kokiri`, ~100 KB); no heap allocation failed
(`couldnt 0`); 16–31 mappings beside the heap refused ~12 s after the save loaded, then the game kept ~120 MB free; the texture
pool's heap (`agl::TextureDataMgr::InitializeHeap`, 1066 MB) is full. Suspect: the texture pool (1024 MB) — at full memory
the title alone wrote 1043 MB of it, and a too-small pool makes things wait, not fail. Not proven.
The user's save is now in the emulator's save folder (its own account.sav kept; the folder as it was is in the scratchpad
`emu-oot/save-emu-before/`). With it: title → Continue → newest slot (7:49 pm, the chest) → Load; the scene loads (`3D TIC`),
then lavapipe stalls, but `read_memory` still answers, so memtest can read the heaps (full memory: 1787 heaps, the sword's
and sheath's heaps there). Next: the same with the console's table and memory (mod cC, `EDEN_NX2_APP_POOL_MIB=6339`), compare
actors and the pool's written content (`blocks.py --written`), then a table with a larger pool.
Stutter: the 19:41 loader fixed it on the console (waits of 100 ms or more: 1 in 70 stretches, before 30 in 44).

## 2026-12-11: what the PC can and can't show of OoT, and the scripts for it

- **The first scene is as far as it goes.** After a save's 3D scene appears, lavapipe draws garbage at a few pictures a minute
  (rejecting the 21 newest compute programs: no change). `EDEN_NX2_SKIP_GPU_FILE=<path>` (a local change to
  `vk_rasterizer.cpp`, not committed anywhere): while the file is there, draws and dispatches are dropped; it doesn't help once
  lavapipe has work it never finishes. Memory can still be read there, which is what the tests use.
- `emu/ootscene.sh <out> <mod folder or -> [NAME=value ...]`: OoT with the console's memory (pool 6339) and the given
  table mod as `trial-x`, the user's newest save loaded, frames watched 60 s after the scene. `NX2_LOOK=1`: then the heaps
  (`memtest`, built from the loader's heaps.c) into `<out>/look-1/heaps.txt`, and the texture pool's written pages
  (`adhoc/oot-2026-12-11/poolscan.py`). It stops the run before (`emustop.sh`) before it clears the mod folder (an
  emulator still running holds files there), and says when the game ends (its abort, or a fault) instead of waiting.
- Other mods are put in `run/user/load/0400486024DEC000/<name>/romfs/...` beside `trial-x`; the smaller textures as hard links
  (`cp -al`, same disk): `tex-x`.
- Once (09:18), the game ended 12.5 s in, right after opening its save (2162-0001); the save files were untouched and the next
  start was fine.
- `emumem.py`: reads of 64 KB are answered; one of 8 MB got "no" (sizes between were not tried).

## Trying the loader's own code in the emulator (2026-12-11)

The emulator runs a game without the loader, so a change the loader makes as the game runs can't be tried there as it is. For
texhalf it was put into the game's own code instead: `adhoc/oot-2026-12-11/cave/` compiles the loader's texhalf.c
(`-DNX2_TEXHALF_TEST -DNX2_TEXHALF_CAVE`: no counters, as the code pages can't be written) with devkitA64's gcc, freestanding
and position-independent, into a flat block placed in OoT's spare bytes after its code (main+3c46300 to 3c47000; the emulator's
built-in routines use up to main+3c462cc), and `mkcave.py` adds that block and the redirected calls to a mod's IPS. Check the
ARM build under Unicorn first (`cavetest.py`). The same way fits any loader hook that answers an import: point the calls of the
import's link at the block, and end the block with a jump to the link.

Two things learned on the way: `ootscene.sh` now tries for 30 s to take the old trial mod away (the network drive keeps a
stopped emulator's files a few seconds); and a wait loop of `pgrep -f "<its own words>"` finds itself and never ends: write
the pattern as `[o]otscene.sh ...`.

## The loader itself, hosted as on the console (2026-12-11, afternoon)

`emu/hostrun.sh <out> <game folder> <nup> <pool MiB> <rounds> <seconds> [NAME=value ...]` runs the card's own loader
(`sd/switch/nx2-flow/nx2-game.nro`) in the emulator the way the console starts it, and the loader starts the game from the NUP:

- **The process description:** kaiHEN's `main.npdm` for Civ VII (`sd/kaihen/contents/0100c3601518c000/exefs/`), with its
  cores widened from 0..2 to 0..5. The console hands the program cores 0–5 (`GetInfo` CoreMask `3f`) whatever the npdm says,
  and Bananza's seventh thread asks for core 5: with 0..2 the emulator refused it (e201) and the game ended.
- **Switch 2 mode** for a homebrew program (`EDEN_NX2_HOST_SWITCH2`), so the SDK's Switch 2 paths are taken as on the console.
- **kaiHEN's `ldr:ro` session** handed to the program at start, as hbloader's OverrideService entry (`EDEN_NX2_HOST_RO=1`), with
  no NRR hash checks (kaiHEN has none), registered for the program at its first request.
- **The 508 MB of code without access** that a Switch 1 title's compatibility modules leave in the console's process
  (`EDEN_NX2_HOST_SPARE_MIB=508`), near the top of the alias code region, counted as the program's code in use as the console
  counts it, and **kaiHEN's two commands** for it (65020 ProtectSpareCode, 65021 WriteSpareCode, same checks: static code, no
  access, no attribute). With it the loader logs the same `[spare]` lines as on the console (451 MB its memory, 56 MB the game's
  modules in place) and places `main` and `sdk` inside it. Without the switch, `nospare` is written and the modules go through
  `ldr:ro` from the heap.
- **Remote memory 320 MB** (`EDEN_NX2_REMOTE_MIB=320`; the console's figure).
- **Memory:** pool 7120 MiB gives the console's 6195 MB free at the start (the console has 69 MB more in use beside it, which
  the emulator can't place: its total is 6800 against 6869). Without the block, pool 6747.

The changes to the emulator's source are kept in `emu/lichii-host.patch` (`git apply` in `lichii-src`). Also new:
`EMU_GDB=1` runs the emulator under gdb (a backtrace when it crashes itself), `EMU_LOG="<filter>"` sets its log filter (for
instance `*:Info Loader:Debug Service.FS:Debug` shows every file the program opens), and its console output is cut at 300 MB:
a program that faulted at every instruction once wrote 18.8 GB in 150 s and filled the shared drive.

Not reproducible here: the console's kernel and its memory hardware (caches, exclusive accesses on uncached memory), the
Switch 2 compatibility layer's own code (the emulator answers the services itself), and Civ VII's 69 MB of other modules.

Later the same afternoon (the recorder, OoT hosted):
- `HOST_NRO=<nro>` runs another build of the loader than the card's.
- A game file this user can't hard-link (OoT's NUP is root's) is mounted read-only over an empty file in the sandbox
  (`EMU_BIND_FILE="<file>|<path>"` in emurun.sh; hostrun.sh does it by itself); the emulator doesn't read the card through a
  symbolic link, and it opened every card file to read and write, which a read-only file refuses: it now falls back to reading
  (`vfs_real.cpp`, local). `bind-check.txt` in `run/` says what the sandbox saw there.
- The emulator answers another thread's running time (GetInfo ThreadTickCount) as the console's kernel does (`svc_info.cpp`,
  local); it answered 0.
- **Don't put the word `emuinner.sh` in a command that also starts or stops a run:** `emustop.sh` ends every process whose
  command line has it, which ended the calling shell itself (exit 144) while the run went on.
- OoT hosted: pool 7120 gives its 6195 MB free too; it starts and draws; the screenshots of `emudrive.sh` don't reach the
  emulator's debug socket in this mode (`shot-*.txt` hold the error).

