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

## Ocarina of Time's black screen, on the PC (2026-12-10, 15:30–17:10)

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

**Not settled:** how large the texture pool has to be for the forest (between 640 and 2400 MB), and why the same 640 MB gives
663 actors' heaps in one table and about 390 in another. Next: the pool at 900 and 1200 MB alone; the words with a 640 MB pool;
and the emulator's own patches for this game (`src/core/file_sys/patch_manager.cpp`: "Texture Pool x2", "Max Resolution") name
the words that set the pool and the resolution: a lower resolution may be what lets a small pool do.
The console has 6192 MB in all, 2340 MB of it mapped beside the heap after a save: a pool much above 640 MB does not fit there
unless something else gives. **No table for the console came out of this yet; the card setup is unchanged.**

Tools of these trials: `emu/emutrial.sh` (one mod after another, a summary of each), `emusummary.py`, `blocks.py`
(the blocks taken in one heap), `emumapped.py` (MB mapped in all and in the heap), and in `adhoc/emu-2026-12-10/`:
`mkmod.py` (a mod from sizes, words and a heap size), `actors.py`, `across.py`, `cmp_heaps.py`.
