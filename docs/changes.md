# What was changed

## nx2-flow (branch `nx2-over-civ7`, on upstream's 0.7.3)

### Game loader (`nx2-flow/loader/runtime/`)

| File | New / changed | What |
|---|---|---|
| `lazy.c`, `lazy_entry.s`, `fault_entry.s` | new / changed | lazy memory, ported from Ounce2NX. Does not work on a retail kernel; its self-test leaves it off (`<folder>/lazy-test`) |
| `spare.c` | new | the loader claims the system's unused Switch 1 compatibility block through kaiHEN RO commands 65020/65021: its bottom is an arena for the loader's tables and file cache, the game's modules are written at its top in place of being mapped from the heap. `sdmc:/nx2-flow/nospare` turns it off; `spare-trying` is its breadcrumb |
| `census.c` | new | what is mapped, by kind and by caller: `[mem]` and `[touch]` lines (how much of the heap and of each large mapping was ever written), big mappings with their callers; a one-time dump of unnamed host code |
| `heaps.c` | new | a thread that finds the game's tree of sead heaps, reads it once a second (2048 rows, rows of ended heaps reused; heap lists at +0xB0 or +0xD0) and checks free blocks for never-written runs; writes `<folder>/heaps.txt`. Calls the trials below each second and at the game's end Since 2026-12-10 19:41 it runs on core 4 at priority 59 (before: the default core, 44), off the game's cores and below its threads. |
| `allocs.c` | new | with `<folder>/allocs`: every piece ≥ 1 MB a game takes from an ExpHeap, by heap and caller (`allocs.txt`). Verified for OoT's heap class only |
| `fit.c` | new | (1) the fit: from the first refused mapping on, a table of heaps that takes what was missing from the heaps, each the same share of its spare (`fit-next.zs/.txt`), put in place by the next start with its way back; (2) the patch trial (`patch-trial`, `patch-died`, `patch-off`, fallback folder, a sum of the folder so changed patches are tried again); (3) `nx2_notice`: `<folder>/notice.txt`; (4) the first table by rule (`own_table`); (5) changes to a Unity game's code made by rule (`nx2_own_patches`) |
| `volume.c` | new | wrappers for the SDK's audio device and final-mix functions: values logged (`[audio]`), game.cfg's `volume` applied |
| `game.c` | changed | the table of heaps chosen (Switch 2's before another's), `heap-less` read, the fit started before the mods folder is laid, patch folder asked for at the first module after the rules ran, `nx2_game_setting` |
| `main.c` | changed | what the game is told: the constrained-host cap, `<folder>/told`, `told-last` (now with `given=`) |
| `svc.c` | changed | memory answers that stay honest after the first heap; the first heap measured (`heap-less`, `heap-first`); `auddmg*` stood in for; refused mappings counted |
| `loader.c` | changed | nothing of the C library on a game thread when a mapping is refused (the fix for the "out of memory" ends) |
| `log.c` | changed | `heap-less` / `heap-first` written from the loader's own thread; the `running` breadcrumb `<folder>/nowait` (19:41): a thread that logs doesn't wait for the card. |
| `gl2.c` | changed | the volume wrappers bound for a Switch 2 game |
| `mp4mem.c`, `nx2_menu_black.h` | new (nx2-flow `civ7-2026-12-24`) | Metroid Prime 4 Edition 1.1.0: spare pages when the game's heap is full; two movies' pieces kept for the next movies (`civ7-2026-12-27`); black clips in place of the main menu's movies (with `blackmenu`). The rest of its changes: findings.md, "a new game in Civ VII's memory" |
| `bwmem.c` | new | Breath of the Wild Edition 1.9.0: the room left in the game's own heaps, in the log (`[bwmem]`), about every ten seconds when it changed |
| `sbmem.c`, `sbpool.h` | new | Stellar Blade: spare pages lent to the game's allocator for its large pieces, and its texture streamer held back as memory runs low; `<folder>/sbmem` (`off`, `watch`). Its patch is in `prepare.py`: findings.md, "Stellar Blade in Civ VII's memory" |
| `merge.c`, `whole.c`, `nvnwatch.c`, `nx2.h` | changed | modules in the spare block; textures ≥ 4 MB logged with their maker; declarations |

Build: `cd nx2-flow/loader && DEVKITPRO=/opt/devkitpro python3 tools/build_loader.py` → `out/nx2-game.nro`.

### Menu (`nx2-flow/menu/`)

- `source/app.cpp`, `app.h`: Advanced options show what the last start told the game and whether it ran short; rows "Lazy
  memory", **"Volume boost"** and **"Automatic changes"** (state, on/off = `<folder>/noauto`, X = try again); a game's options
  show **"Automatic changes — Read (A)"** first when `<folder>/notice.txt` is there, opened in the log viewer (X clears it). The
  Advanced list shows five rows at a time.
- `source/lfs/` (2026-12-26): Civ VII may be the title a LayeredFS game runs in place of (`lfs_donor.h`); a 64-bit Switch 1 game is
  told the language chosen for it, English unless changed, through a copy of its `sdk` (`lfs_lang.h`); files written into the
  title's folder while a game was in its place no longer stop the menu from putting that folder back (`lfs_run.c`).
- `preview/main.cpp`: screens 90–94 for the above (`make preview HOSTCXX="g++ -pthread" PYTHON=python3`; the link needs
  `-pthread` on this PC).

Build: `cd nx2-flow/menu && make DEVKITPRO=/opt/devkitpro PYTHON=python3` → `out/nx2-flow.nro`.

### Docs
`docs/wiki/Automatic-changes.md` (new), `docs/layout.md` (the loader's files in a game's folder; `volume`),
`loader/README.md`, `docs/wiki/Compatibility-and-LayeredFS.md`, `docs/wiki/Home.md`.

## kaiHEN (branch `nx2-over-civ7`, on tag 20261202.1)

| Where | What |
|---|---|
| `layeredfs/` (`codefs_mount.cpp`, `signed_policy.*`, …) | an R launch takes a checked `main.npdm` (same ACID/ACI0 as the game's) and reads only `/kaihen/contents/<id>/homebrew/` (`main.npdm`, `<module>.stub`; `main.stub` serves hbloader as main too); `prepareCodeFsCompanionMount` for the companion system title (`all.stub`), which turned out to free nothing; `/kaihen/layeredfs/r-launch.txt` (the code mounts and files of each R launch). Built with `-Os` for the resident's size limit |
| `ro/source/spare_code.cpp` | RO commands 65020 ProtectSpareCode and 65021 WriteSpareCode |
| `layeredfs/codefs_sysres*`, `codefs_mount.cpp`, `codefs_runtime.cpp` (23e59c7, 2026-12-12) | `/kaihen/contents/<id>/sysres` (a figure of MB): the title's own `main.npdm` is served with that system resource size (the word at 0x14), no edited copy needed. The resident's mount-time objects at -Os to fit 0x8000 (32136 bytes). Host tests: codefs-sysres-test, codefs-mount-test. Proven on the console 2026-12-12 18:36 (24 MB) |
| `hen/source/` (`game_arm.*`, `layeredfs_controller.cpp`, `server.cpp`) (2026-12-26) | Loader is held only while R is held and no application runs, and PM isn't asked about the last game meanwhile (port of upstream 41b199f by Malev) |
| install | replace `/kaihen/bin/hen/main` (and `/kaihen/bin/ro/main` for RO), then start HEN again. Originals: `kaihen-original/` (no original RO there) |

On the card for the host title: `/kaihen/contents/0100c3601518c000/exefs/main.npdm` (system resource 24 MB) and
`/kaihen/contents/0100c3601518c000/homebrew/{main.npdm, main.stub, sdk.stub}`.

## Proven where

| Change | Console | PC |
|---|---|---|
| npdm with larger system resource, host stubs | yes | — |
| spare block claimed, modules in place | yes | — |
| loader fix for refused mappings | yes | — |
| Welcome Tour patch | yes (user) | emulated |
| `auddmg` stand-in | yes | — |
| heaps reader (2048 rows, +0xD0), the fit, its trial | partly (reader ran; no table was fitted on the console yet) | yes: `check.sh`, `statetest.py`, `rowtest.c` |
| patch trial, notice, changed-patch check | no | yes: `patchtest.py`, `owntest.py` |
| first table by rule, Unity rules | no | yes: same bytes as `prepare.py` (`owntest.py`) |
| volume logging and boost | no | compiles; signatures read from the SDK |
| Metroid Prime 4 Edition: new game over Civ VII | yes, over an hour in one run | yes, to the start of play |
| Metroid Prime 4 Edition: movies' pieces kept, 256 MB of each PAK | no | yes, new game to the first area |
| Stellar Blade: `sbmem.c` and 25 words | yes, one longer session (the tester; no log of it) | allocator and valve tests; the probe upload in Unicorn |
| Mewgenics: `told` 7900 | yes, a run of six minutes | no |
| Breath of the Wild 1.9.0: heap 8920 to 6126 MB, texture store 3610 to 816 MB (replaced) | started and played (user); flat textures after a blood moon, then a crash | yes, start only |
| Breath of the Wild 1.9.0: texture store 1406 MB, three areas at the game's smaller sizes | no | yes, into the opening's first room |
| Sports Resort: multiplayer in table mode | yes, table tennis and basketball | code only: words checked by the loader's own reader |
| Sports Resort: `told` 6190 | yes (user), no log of it | no |
| Switch 1 game (Nidhogg 2, 64-bit) through LayeredFS in place of Civ VII | yes, one game | no |
| Language of a LayeredFS game, `sdk` copy | the game started with it (log); the language on screen not confirmed | the copy checked on two real `sdk` files |
| Putting the title's folder back after files were written into it | normal put back only | yes, six cases |
| HEN: no lock at the second controller dialog | yes (user), no log that shows the cause | host tests, which don't cover this |
| menu rows | no | rendered on the PC (`out/preview/90–94`) |
