# One-off analysis scripts, kept as they were

Written while reading the games' code and the loader's logs, and kept so the next look doesn't start from nothing. One
folder per game (plus `compat/` for Switch 1 programs and `emu/` for the emulator bench); the scripts that fit any game are
at the top. They are **not** maintained tools. Many have the paths of the workspace they ran in written into them, or expect
an unpacked `main` image as made by `../unnso.py` (in `cache/<title id>/main.img`). Read one before using it.

They read game code as data only (capstone disassembly, byte searches, Unicorn for a few routines); none runs any of it
natively. Run them with `python3 -I`, never from a folder that holds game files.

## Any game

| File | What it was for |
|---|---|
| `disasm.py <image> <hex offset> <hex size>` | disassembly with the names of imported and exported functions at calls |
| `sym.py <image> <regex> [hex bytes]` | an exported or imported symbol by name, and the bytes at it |
| `callers.py <image> <hex target>` | every `bl` / `b` to an address |
| `stores.py <image> <hex from> <hex to> <0xoffset …>` | loads and stores at a struct offset in a range of code |
| `nsoinfo.py` | a module's segments and build id |
| `langimports.py`, `audimports.py` | which language / sound functions a game imports |
| `npdmsvc.py` | the services a program description (`main.npdm`) allows, in its editable and its signed list |
| `hbl_unpack.py` | the prebuilt nx-hbloader taken apart (its own 64 MB malloc arena) |
| `fetch-devkit.sh` | how the devkitA64 / libnx / ounce-devkit packages were fetched without installing anything |

## By game

| Folder | What's in it |
|---|---|
| `oot/` | **Ocarina of Time.** Code reading: strings and their references (`strrefs.py`, `findstr.py`, `xref.py`, `refs.py`, `adrp.py`, `findimm.py`), data pointers (`dptr.py`), a function's range (`rng.py`), a struct's fields by use (`st.py`), `dis.py` + `where.py` (a function disassembled with names; a log's `main+X` / `sdk+X` named), `show.py`, `dz.sh`, `gx.sh` (disassembly of a range; where an address is made), `ips.py` (the words a patch changes), `scan.c` (heap headers in memory). The first trials (2026-12-10): refusals (`refused.py`), never-written pages (`fresh.py`), textures by maker (`nvn.py`), `make3.py` / `recipe.txt` (trial 3, with the emulator's results in `trial3a.emu.txt` and `trial3b.emu.txt`), `look.py` (the heap table's layout), `mkpatch.py` + `cc.py` (a loader change made and compiled for a diff). The black screen after loading a save: the game's files (`ls.py`, `get.py`), names in its sequence files (`nodes.py`, `strs.py`), readings compared (`cmp.py`, `tight.py`, `leaf.py`). Textures: `texmip.py` (the largest mip level taken off), `texhalf_test.py` (the loader's texhalf.c against it), `cave/` (texhalf.c put into the game's own code for the emulator: `cave.c`, `cave.ld`, `mkcave.py`, checked under Unicorn by `cavetest.py`). Its heaps in the emulator: `poolscan.py`, `vah.py`, `vahall.py`, `vahwalk.py`. |
| `bananza/` | **Donkey Kong Bananza.** Its table's entries (`hd.py`, `mk.py`, `mkcand.py`, `tab.py`, `getbyml.py`, `nuplist.py`), the code that makes heaps and starts threads (`heapmakers.py`, `prio.py`, `scan78.py`, `scan118.py`, `brto.py`, `bdis.py`), heap trees from `heaps.txt` (`kids.py`, `kids-range.py`, `kids-first.py`, `tree.py`, `rows.py`, `free.py`, `under.py`, `top.py`, `frames.py`), the ends of logs (`ends.py`, `tailfrom.py`), strings and their callers (`strs.py`, `heapstrs.py`, `xref.py`, `xref-first.py`, `callers.py`, `near.py`), the stage's RSDB rows (`rsdb.py`, `stage.py`), and `emu.py`: the game's own stage heap set-up (main+4010dc) run in Unicorn over a made-up scene heap, which gave "SubScene needs 1580 MB". |
| `wt/` | **Welcome Tour.** A function's bounds (`fn.py`), arguments at call sites (`args.py`), the context of a word (`ctx.py`), fields written (`fld.py`), words by value (`words.py`). |
| `compat/` | **Switch 1 programs** (Metroid Prime 4). The console's Switch 1 support modules rebuilt from a dump of its memory (`modules.py`), packed as the loader reads them (`mknso.py`), linked on paper with the game (`linkcheck.py`), and read (`dis.py`, `uses.py`, `svcnames.py`). |
| `stellar/` | **Stellar Blade.** `uploadtest.py`: the game's own upload of its reflection probes run in Unicorn, as built and with the words of `prepare.py`. |
| `emu/` | **The emulator bench.** Readings compared (`across.py`, `cmp_heaps.py`, `heapdiff.py`, `full.py`, `inside.py`, `spare.py`, `actors.py`), `dis.py`, and `mkmod.py` (a mod folder with a table, words and a heap size, for `../emu/emutrial.sh`). |
