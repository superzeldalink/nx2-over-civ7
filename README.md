# nx2-over-civ7

Run Nintendo Switch 2 games (NUP files) with [nx2-flow](https://github.com/superzeldalink/nx2-flow/tree/nx2-over-civ7) on a Switch 2 whose
only host title is a Switch 1 game: **Civilization VII**, started holding R on [kaiHEN](https://github.com/superzeldalink/kaihen/tree/nx2-over-civ7).

> [!WARNING]
> **Experimental. Use at your own risk.** Back up your saves first. Tested on one console only.

> [!IMPORTANT]
> **Use only dumps of games you own.** No games, keys, console files or Nintendo code are included, and nothing here
> downloads them.

## How it fits together

A Switch 2 game normally gets about 9 GB of memory and the Switch 2's own services. Started over Civ VII, the game runs
inside Civ VII's process. There it has about 6 GB, and only the services a Switch 1 title may use. Three repositories make
that work:

| Repository | What it is |
|---|---|
| [superzeldalink/nx2-flow](https://github.com/superzeldalink/nx2-flow/tree/nx2-over-civ7), branch `nx2-over-civ7` | Fork of [Olmectron/nx2-flow](https://github.com/Olmectron/nx2-flow) (0.7.3): the menu, and the game loader that runs a game inside the host's process. It fits the game's heaps into the memory there, and stands in for the services the host lacks. |
| [superzeldalink/kaihen](https://github.com/superzeldalink/kaihen/tree/nx2-over-civ7), branch `nx2-over-civ7` | Fork of [SeanHeuc/kaihen](https://github.com/SeanHeuc/kaihen) (20261202.1). Its R launch leaves Civ VII's own code out of the process, so the game loader gets that memory, and sets the host's system resource size (`sysres`). |
| **nx2-over-civ7** (this one) | The PC tools that prepare each game's folder for the card (memory tables, switch files), decoders for the loader's logs, an emulator bench, and the notes from getting it to work. The notes and the loader's comments call the tools `nx2-fit`. |

## Tested games

All on one console: Switch 2, system 23.0.1, handheld, kaiHEN 20261202.1 with the fork's changes, Civ VII as the host,
every game started with nx2-flow's game loader.

| Game | Title ID | Result | Game folder |
|---|---|---|---|
| The Legend of Zelda: Ocarina of Time 1.1.1 | `0400486024dec000` | **Plays.** HDR, humming and the Weird Egg hatch worked on console. The Market update leaves room for concurrent asset loads. | memory table, IPS, `texhalf`, `lend`, `nowait`, `mic`, `nofit`, `noheaps` |
| Donkey Kong Bananza | `040074a01bf12000` | **Plays** into the second stage. Starting GameShare closes the game. Smaller textures (`texhalf`) looked bad, so it runs with full-size ones. | memory table, `nowait`, `nowatch` |
| Hollow Knight: Silksong | `040013c00e930000` | **Plays**, with sound. No memory table needed. | two small sound and movie-clock patches made by `prepare.py` |
| The Legend of Zelda: Tears of the Kingdom – Switch 2 Edition | `0400f2c0115b6001` | **Plays.** HDR confirmed by the tester. A shrine played through without problems. | the first-table rule (`heap-less`) |
| The Legend of Zelda: Breath of the Wild – Switch 2 Edition 1.9.0 | `04007ef00011e001` | **Starts and plays**, but with the first profile (2026-12-31) textures went flat after a blood moon and the game crashed. The profile of 2027-01-02 gives textures 1406 MB, not 816; it has run in the emulator only. Only version 1.9.0. | IPS, `told` (6126) |
| Nintendo Switch 2 Welcome Tour | `040057c02159a000` | **Plays.** HDR confirmed by the tester. The noise-level demo works with the console's microphone (nx2-flow `civ7-2026-12-13`). | a patch that draws at 1920×1080, `mic` |
| Splatoon Raiders | `0400380020056000` | **Plays** with the game loader of nx2-flow `civ7-2026-12-16` or later; the tester reports the ground drawn right and the game playing well. Textures of 512 pixels and more are shown at a quarter of their side. Memory was measured on the opening scenes only. | memory table, `texhalf` (`512 release two=512`), `lend`, `nofit` |
| Mario Kart World 1.8.0 | `0400c3f00006e000` | **Plays.** Grand Prix tested on the console. | root heap patch, eight memory tables, `texhalf`, `lend`, `nofit` |
| Nintendo Switch Sports Resort 1.1.0 | `04008e001f098000` | **Plays.** Intro with sound, menu and sports tested on the console with HDR active. Multiplayer also works in table mode. | memory table, IPS, `texhalf`, `lend`, `nofit`, `streamout` |
| Metroid Prime 4: Beyond | `010019a01e2f2000` | **Plays, as the Switch 1 version.** The NUP tried holds only the Switch 1 program. It runs through the console's own Switch 1 support code (`compat`), after 2 to 3 minutes of black screen at the start. | `compat`, `nowait` |
| Metroid Prime 4: Beyond – Nintendo Switch 2 Edition 1.1.0 | `040019a01e2f2001` | **Plays** with [nx2-flow `civ7-2026-12-27`](https://github.com/superzeldalink/nx2-flow/releases/tag/civ7-2026-12-27) or later: over an hour on the console, mostly at 120 pictures a second. With the release of 2026-12-24 or 2026-12-26 that run ended at a cutscene that never began; the change for it has been run in the emulator only. Single late pictures remain where movies open. | `pakheaders`, `bounce`, `nowait`, `nowatch`, `volume=150` in `game.cfg` |
| Mewgenics | `04009b802881a000` | **Runs** with more memory than the loader gives it by itself; the logged run is six minutes long. | `told` (7900), `nowait`, `nowatch` |
| Stellar Blade | `0400341027e14000` | **Plays**, handheld: the city, the ship and the wasteland, fast travel between them, fights, a quest, the menu and a change of costume, by the tester. Needs [nx2-flow `civ7-2026-12-31`](https://github.com/superzeldalink/nx2-flow/releases/tag/civ7-2026-12-31) or later. Textures, reflections and the sky's light are cut to fit. Build `7DD1A600` only. | IPS, `told` (5850) |

### Display and memory

Welcome Tour reported HDR active. The console tester saw a visible HDR difference in both Zelda games
and also reported 120 Hz with HDR enabled. Games request 120 Hz separately. The loader requests HDR
once on supported displays when a compatible Switch 2 game queries its status. To skip the request,
create an empty `/nx2-flow/nohdr` or `/nx2-flow/<title id>/nohdr` and restart the game.

With `allocs` enabled, the loader can move memory between eligible heaps on the next launch.
A clean Bananza 3.2.0 setup can try a measured 2060 MiB voxel heap on the second launch without
reducing texture resolution. The process limit stays the same. See [Automatic changes](https://github.com/superzeldalink/nx2-flow/blob/nx2-over-civ7/docs/wiki/Automatic-changes.md#redistributing-memory-between-heaps)
for the conditions and rollback behavior.

For Ocarina of Time, use [nx2-flow `civ7-2026-12-17`](https://github.com/superzeldalink/nx2-flow/releases/tag/civ7-2026-12-17)
or later. Keep your original NUP and leave **Texture reduction** on **Auto**. The fixed 6962 MiB
profile returns unused pages after reducing textures and lends up to 208 MiB to the game for
large assets. The Market update reserves 256 MiB for concurrent loads. Some textures may
look softer. Existing 6962 MiB users can install the [profile ZIP](https://github.com/superzeldalink/nx2-flow/releases/tag/civ7-2026-12-18)
or copy `texhalf` (`256 release`), `lend` (`208`) and the generated IPS under `exefs_patches/`
to `/nx2-flow/0400486024dec000/` on the card, preserving the folder layout.
The `nofit` and `noheaps` markers keep the table fixed and skip background profiling.
If you copy over an older setup, remove its `allocs` marker from the game folder on the card.
To collect a new memory trace, remove `noheaps` and add an empty `allocs` file.

Splatoon Raiders also uses a fixed profile (8632 MiB). Its beach needs about 640 MiB more than the
process has over Civ VII, and without them the game skipped its ink maps and drew the ground wrong.
The room comes from three places: textures lose two levels and the loader returns the freed part of
each texture file to the process (`texhalf` with `release` and `two=512`), the loader lends the game
its own idle memory (`lend`, 177 MiB), and the actor heap is smaller. Use the original NUP.
Setting **Texture reduction** to **Off** for this game takes the first of these away and it runs out of memory.

For Mario Kart World and Nintendo Switch Sports Resort, use [nx2-flow `civ7-2026-12-16b`](https://github.com/superzeldalink/nx2-flow/releases/tag/civ7-2026-12-16b)
or later. Keep **Texture reduction** on **Auto** or **On**. Run `prepare.py` again for these games
and copy the complete generated folders. The profiles apply only to the builds listed above.

Mario Kart World asks for a fixed 7206 MiB root heap. The patch changes it to 5312 MiB and
the tables keep the full replay pool. The game reads the `Default` table, so the tool updates
all eight variants from your dump. Sports needs enough texture memory to load the menu players
and cameras while the intro plays. Its profile also leaves room outside the heap for HDR and
uses `streamout` for movie audio. Remove an old per-game `nohdr` file if you want HDR.

The Sports profile also removes the game's TV requirement for two players or more, so that they can play
in table mode. Table tennis and basketball were played that way on the console; the other sports weren't
tried. Each player still needs the controllers the sport asks for. To get the game's own rule back,
delete `exefs_patches/3941550A42845731651BCD05EDBB47031FFCCA26.ips` from its folder on the card.

**GameShare** remains unavailable over Civ VII. Starting local GameShare can close Bananza.

The switch files are explained in nx2-flow's [Files in a game's folder](https://github.com/superzeldalink/nx2-flow/blob/nx2-over-civ7/docs/wiki/Game-folder-files.md).

## Setting up

1. **kaiHEN:** download the zip from the [kaiHEN fork's release](https://github.com/superzeldalink/kaihen/releases) and
   copy the contents of its `sdcard/` folder to the root of the SD card, as with kaiHEN's own release. It is the whole of
   kaiHEN 20261202.1 with the fork's HEN and RO, plus the host settings for Civ VII:
   - `kaihen/contents/0100c3601518c000/sysres` (containing `24`)
   - the empty `.stub` files in `kaihen/contents/0100c3601518c000/homebrew/`
   - `kaihen/contents/0400000000000837/homebrew/all.stub`

   Then restart the console. If you installed the release of 2026-12-12, update it: with that one, pressing R in a
   running Switch 1 game could lock the whole console at the next controller screen.
2. **nx2-flow:** download the zip from the [nx2-flow fork's release](https://github.com/superzeldalink/nx2-flow/releases)
   and copy its contents to the root of the SD card (`switch/nx2-flow/` and `nx2-flow/`), as with nx2-flow's own release
   ([Installation guide](https://github.com/superzeldalink/nx2-flow/blob/nx2-over-civ7/docs/wiki/Installation.md)). Put your
   NUP files in `/nx2-flow/games/` on the card.
3. **Each game's folder:** on a PC, clone this repository, put your NUP files in its `games/` folder, and run from the
   repository's root:

   ```
   python3 -I prepare.py --no-emulator
   ```

   It writes `sd/nx2-flow/<title id>/` for each game. Copy those folders to `/nx2-flow/` on the card. Without
   `--no-emulator` it also runs each game's start-up code in a CPU emulator to read figures off it (this needs Python's
    `unicorn`). The game is only read, never run natively. **Ocarina of Time and
    Nintendo Switch Sports Resort need the ZBIC helper even with `--no-emulator`** to check
    the game code. Before running `prepare.py` for them, or using the optional emulator with
    other ZBIC-compressed games, install `zstd` and build the helper with the
    nx2-flow fork checked out at `nx2-flow/`:

    ```
    gcc -O2 -Iemu/stubs -Inx2-flow/loader/runtime zbic2zstd.c -o zbic2zstd
    ```
4. **Start:** close any running game, then start Civ VII and keep holding R until the homebrew menu opens in its place.
   Letting go earlier starts Civ VII itself. Start nx2-flow, then the game.

   **Start Switch 2 games with the game loader, not through LayeredFS.** Over Civ VII a Switch 2 game plays only when it
   starts with nx2-flow's game loader (straight from its NUP file). This is the default since nx2-flow `civ7-2026-12-24`;
   if you changed it, set **Settings > Start games** back to *With the game loader* (or, for one game, **Y > Start**). If the menu asks **Unpack it
   for LayeredFS?**, press **B**: that start unpacks the NUP into a folder and deletes the NUP file afterwards, and the
   game won't play over Civ VII.
5. **Switch 1 games (NSP, XCI)** start through LayeredFS, in Civ VII's place, and need no folder from `prepare.py`. They need
   nx2-flow and kaiHEN of 2026-12-26 or later and your console's own `prod.keys` in `/switch/`. Only one has been tried, Nidhogg 2 (64-bit).
   Afterwards open nx2-flow once, close it, and open the homebrew menu again before a Switch 2 game. The steps are in
   [Switch 1 games over Civ VII](https://github.com/superzeldalink/nx2-flow/blob/nx2-over-civ7/docs/wiki/Compatibility-and-LayeredFS.md#switch-1-games-over-civ-vii).

The game's log, crash report and heap measurements are written to `/nx2-flow/<title id>/` on the card. With those copied
back to `logs/nx2-flow/<title id>/`, `prepare.py` uses the measurements to fit the next memory table.

## Workspace layout

```
nx2-over-civ7/
├── prepare.py      makes each game's card folder (and checks what it made)
├── *.py            readers for NUP, NSO, heap tables and patches; the memory-table maths (fit.py); log decoders (recorder.py, heapscan.py)
├── emu/            the emulator bench and the PC tests of the loader's code
├── adhoc/          one-off analysis scripts, by game (oot/, bananza/, wt/), compat/ and emu/; see adhoc/README.md
├── docs/           the notes: findings, lessons, workflow, tools, emulator, changes, timeline
├── games/          your NUP files                                   (not in git)
├── sd/             what prepare.py makes for the card               (not in git)
├── logs/           what you copy back from the card                 (not in git)
├── cache/          the games' unpacked code, made by prepare.py     (not in git)
└── nx2-flow/ kaihen/   clones of the two forks, if you build them  (not in git)
```

The PC tests of the loader's code (`emu/patchtest.py`, `emu/owntest.py`, `emu/statetest.py`) build its `fit.c` from a
clone of the nx2-flow fork in `nx2-flow/`; [docs/tools.md](docs/tools.md) has the commands. The emulator scripts (`emu/`)
use the Lichii emulator. It is looked for in `$NX2_EMU`, or in a folder named
`eglantine` beside this repository. See [docs/emulator.md](docs/emulator.md).

## Not included

- **Anything made from a game:** heap tables, module lists, unpacked code. `prepare.py` remakes them from your own NUP files.
- **The console's Switch 1 support modules** that `compat` needs. They are Nintendo's code, dumped from your own console's
  memory (the dumping tool isn't published). From such a dump,
  [`adhoc/compat/`](adhoc/compat/) rebuilds them (`modules.py`, then `mknso.py`).
- **Console logs and saves.**

## License

MIT, for this repository's code and notes ([LICENSE](LICENSE)). nx2-flow and kaiHEN keep their own licenses; kaiHEN is
GPL-2.0.
