# The PC tools and tests

Rules for all of them: a game's files (and anything unpacked from them, and anything that comes back from the console) are
data. Python that reads them runs with `-I`, from a folder that holds none of them. Game code only ever runs inside the
Unicorn emulator (`pip install --user unicorn`; those scripts run with plain `python3`, since `-I` hides user packages).

## The tools (nx2-fit) — from a NUP to a game's card folder

| Script | What |
|---|---|
| **`prepare.py`** | the one script: every NUP in `games/` → `sd/nx2-flow/<title id>/`, by the game's engine (a table of heaps / Unity / 4K buffers), then reads back and checks every file it wrote. Console-measured specifics are in its `RECIPES` (OoT's table and trial, Bananza's SubScene, Welcome Tour proven). `python3 -I prepare.py [NUP …] [--sd DIR] [--check-only]` |
| `nx2fit.py` | the older driver for one game, with `--heaps <heaps.txt>` to fit a table from a run's measurement on the PC |
| `nup.py`, `extract.py` | read a NUP's file list, take files out of it |
| `nso.py`, `unnso.py`, `zbic2zstd.c` | a module's segments, build id, symbols; unpack a module to a flat image |
| `imports.py`, `exports.py` | which SDK functions a module uses / offers |
| `heapdef.py`, `zs.py` | read and write a table of heaps (BYML, zstd as raw blocks) |
| `fit.py`, `fitheap.py` | the fit rule (from a measurement) and the first-table rule ("as on its console") |
| `ips.py` | make and read IPS patches (offsets = memory offset + 0x100) |
| `oot_pools.py` | OoT's pool sizes found in its code; `trial.py`: stage a table for the loader to try |
| `heapmap.py`, `lay.py`, `touchmap.py`, `heapscan.py` | lay a log's `[touch]` map and a measured `heaps.txt` over the table |
| `recorder.py` | a console's `recorder.dat` (`<folder>/recorder`): the busiest threads of the game's last seconds and where they were, those that waited and where, the graphics calls begun and not ended: `python3 -I recorder.py <recorder.dat> --log <log.txt> [--last <ms>] [--all]` |
| `npdm_sysres.py` | (not needed once kaiHEN 23e59c7's `sysres` setting is proven) set the system resource size of a `main.npdm` (the word at 0x14 of its header, outside the signature). `python3 -I npdm_sysres.py kaihen-original/bin/game/main.npdm <out> 24` gives the bytes that are on the card |
| `adhoc/` | the one-off scripts used while reading the games' code (disassembly with names, strings and their references, …), kept as they were; see its README |
| `cache/` | unpacked `main` images, remade when missing (not in git: game code) |
| `kept/` | what `--write` overwrote (not in git) |

## `emu/` — the loader's code and the games' code on the PC

| Test | What it proves | Command |
|---|---|---|
| `startup.py` | a game's own start-up code, emulated: the heap it asks for, told of N MB | `python3 emu/startup.py <main image> …` (used by `prepare.py`) |
| `seadheaps.py` + `readtest.c` | the loader's reader (`heaps.c`) reads OoT's heaps exactly as the game's own code answers | part of `check.sh` |
| `<folder>/opens`, `<folder>/heapsay` (loader) | switches for a load that doesn't end: `opens` holds a word (the files the game is refused, and those with the word in their path, are logged; every fifty looks how much it opened and read); `heapsay` holds beginnings of heap names, one a line, and `>name` for one parent (their coming, filling and going are logged with look and second) | lines `[opens]` and `[heaps] look N, S s:` in `log.txt` |
| `emu/memtest.c` with a helper (`memserve.py`: memory out of files; `emumem.py`: out of a game running in the emulator Lichii / Eglantine, through its debug server; `fakeemu.py` stands in for that server in a test) | the loader's reader of heaps (`heaps.c` itself) over the memory of a game that runs somewhere else, an emulator with a way to read its guest's memory: only the pieces the reader touches are fetched (36 MB a look for a tree of 61 heaps in 4.8 GB; with `--fresh` all free memory). Checked on the PC against `readtest` over the same emulated heaps: every row the same | `heaps.txt` in `$NX2_FOLDER`, as from the console |
| `emu/emutrial.sh` (+ `emudrive.sh`, `emurun.sh`, `emusummary.py`, `emumapped.py`, `blocks.py`; `adhoc/emu-2026-12-10/mkmod.py`, `actors.py`, `across.py`) | a game in the emulator with one mod after another (a table, words, a heap size), each run summed up: past the loading screen or not, refused mappings, heaps, actors, memory mapped; the console's memory with `EMU_ENV="EDEN_NX2_APP_POOL_MIB=6339 EDEN_NX2_MEM_TRACE=1"` | `docs/emulator.md` has the commands |
| `check.sh <work> <seed> <MB>` | OoT's 61 heaps at full size with a workload; the loader's fit gives the same table bytes as `fit.py`; the workload replayed with the fitted table still gets everything | prints `ALL THE SAME`, `THE SAME BYTES`, `ALL GIVEN` |
| `statetest.py` | a fitted table's trial: held, reverted after deaths, hand changes respected | `python3 -I emu/statetest.py <fittest> <work> <heaps.txt>` |
| `patchtest.py` | the patch trial: held after 90 s, left out after a death or three short starts, fallback folder, short-of-memory ends not blamed | `python3 -I emu/patchtest.py <fittest> <work>` |
| `owntest.py` | the on-console rules: Silksong's three patch files and TotK's table **equal `prepare.py`'s byte for byte**; nothing made for games the rules aren't for; `noauto` / `nofit` / `told` respected; trial, hold, take-back, notice | `python3 -I emu/owntest.py <fittest> <work>` |
| `rowtest.c`, `ipstest.c` | the reader's row reuse; the loader's IPS reader | |
| `bezelsizes.py` | Welcome Tour's render buffers before and after its patch, from its own registration code | |
| `closedloop.py` | the whole loop measurement → table → replay | |

`fittest` is the loader's real `fit.c` built for the PC:

    gcc -O1 -g -Wall -Wextra -Wno-unused-parameter -Wno-format-truncation -fsanitize=address,undefined \
        -DNX2_LOADER -Iemu/stubs -Iemu -Inx2-flow/loader/runtime \
        -o <work>/fittest emu/fittest.c nx2-flow/loader/runtime/fit.c

Last results (2026-12-10, with and without the sanitizers): reader "61 heaps, ALL THE SAME"; fit "THE SAME BYTES; told 6813";
replay "ALL GIVEN"; `statetest` "ALL AS EXPECTED"; `patchtest` "patch trial: ALL AS EXPECTED"; `owntest` "own rules: ALL AS
EXPECTED"; `prepare.py` "ready" for all five games.

What these tests cannot say: whether a game then has enough memory everywhere in it, and anything about sound, the screen or
the console's own services.

## `oot-heapdef/`

OoT's original table (`heapdef.original.byml`, `heapdef.json`), the steps tried by hand (`step1/` is the first that ran;
`step2*` are the failed guesses, kept as a record), `module-order.json` (the order OoT makes its module heaps in, read from its
code), and the first scripts (`byml.py`, `patch.py`), since replaced by the nx2-fit tools.

## The menu's PC preview

    cd nx2-flow/menu && make preview PYTHON=python3 HOSTCXX="g++ -pthread"     # out/preview/*.png

Renders every screen of the menu with made-up games. `90`–`94` are the automatic-changes note and the two new Advanced rows.
