# One-off analysis scripts, kept as they were

Written in the scratch folder while reading the games' code, and saved here so the next look doesn't start from nothing.
They are **not** maintained tools: several have scratch paths written into them (`/tmp/claude-…/scratchpad/…`, where the
unpacked images were) and expect an unpacked `main` image as made by `../unnso.py`. Read one before using it.

They read game code as data only (capstone disassembly, byte searches); none runs any of it. Run them with `python3`
from this folder's parent, never from a folder that holds game files.

| File | What it was for |
|---|---|
| `disasm.py <image> <hex offset> <hex size>` | disassembly with the names of imported and exported functions at calls |
| `sym.py <image> <regex> [hex bytes]` | an exported or imported symbol by name, and the bytes at it |
| `nsoinfo.py` | a module's segments and build id |
| `hbl_unpack.py` | the prebuilt nx-hbloader taken apart (its own 64 MB malloc arena) |
| `fetch-devkit.sh` | how the devkitA64 / libnx / ounce-devkit packages were fetched without installing anything (paths are the scratch folder's) |
| `oot/` | OoT: strings and their references (`strs.py`, `xref.py`, `refs.py`), data pointers (`dptr.py`), a function's range (`rng.py`), a struct's fields by use (`st.py`), `scan.c` (a search of memory for heap headers) |
| `wt/` | Welcome Tour: a function's bounds (`fn.py`), arguments at call sites (`args.py`), the context of a word (`ctx.py`), fields written (`fld.py`), words by value (`words.py`) |
| `bananza/` | Bananza: its table's entries (`hd.py`, `kids.py`, `mk.py`), strings and their callers (`strs.py`, `xref.py`, `callers.py`, `near.py`) |
| `callers.py <image> <hex target>` | every `bl` / `b` to an address |
| `stores.py <image> <hex from> <hex to> <0xoffset …>` | loads and stores at a struct offset in a range of code |
| `langimports.py`, `audimports.py` | which language / sound functions a game imports |
| `bananza-2026-12-10/` | the run of 2026-12-10: the measured heap tree (`tree.py`, `rows.py`, `free.py`), the stage's RSDB rows (`rsdb.py`, `stage.py`), and `emu.py`: the game's own stage heap set-up (main+4010dc) run in Unicorn over a made-up scene heap, which gave "SubScene needs 1580 MB" |
| `oot-2026-12-10/` | the run of 2026-12-10: the refusals (`refused.py`), mappings beside the heap, never-written pages (`fresh.py`), textures by maker (`nvn.py`), and `make3.py` / `recipe.txt`: trial 3 (candidate A is what `prepare.py` stages; B is the weaker bet, not staged) |
| `oot-2026-12-10-black/` | the black screen after a save is loaded (second round of 2026-12-10): scripts that list the game's files and read names out of its sequence files (`ls.py`, `get.py`, `nodes.py`, `strs.py`), compare readings (`cmp.py`, `tight.py`) |
