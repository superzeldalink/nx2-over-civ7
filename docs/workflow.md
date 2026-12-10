# Workflow: PC → card → console → PC

Everything the console needs is the folder `sd/` (the card's own layout). Everything that comes back goes to `logs/`.

## Each round

1. **PC, make the card folder** (about 2.5 minutes; reads every NUP in `games/`, writes `sd/nx2-flow/<title id>/`, then reads
   back and checks what it wrote):

       python3 -I prepare.py

2. **Copy the contents of `sd/` to the root of the SD card.** It holds `nx2-flow/<title id>/` for each game, and
     `switch/nx2-flow/` after a new build. The games' NUP files stay on the card where they are (`/nx2-flow/games/`).
  
  3. **Console:** start HEN as usual, hold R on Civilization VII for the homebrew menu, then start **nx2-flow** and the games.
  
  4. **Copy the logs back** into `logs/`, in the card's layout: each `/nx2-flow/<title id>/` (`log.txt`, `heaps.txt`,
     `notice.txt`, `recorder.dat`, …) to `logs/nx2-flow/<title id>/`, and `/kaihen/hen-log.txt` to `logs/kaihen/`.
  
  **Copy `sd/` to the card again only after the last logs are back and read.** `sd/` holds the loader's state files for a
  game too (a table on trial, `told`, `patch-trial`). Copying an `sd/` that was not updated since the last round puts those
  back as they were staged, so a trial the console already finished starts over. That undoes itself (the loader tries,
  holds or takes back as before), but it costs starts. `prepare.py` after the logs is what brings `sd/` up to date.
  
## What to look at on the console

- In nx2-flow, **Y** on a game opens its options. If the first row is **Automatic changes — Read (A)**, the loader changed
  something by itself, or switched something off after the game stopped starting with it: A shows what and why.
- **Advanced options** (the last row there, A twice): **Volume boost** if a game is quiet (150 %, 200 %, …), and **Automatic
  changes** (Left/Right: on or off; X: try again what was left out).
- A game that is on trial with a new table or new patches may end at its start once, twice or three times before the loader
  takes the change back. Start it again: it does that by itself, and says so in the note.

## Going back

| To undo | Do |
|---|---|
| a table of heaps the loader put in | nothing: it takes it back by itself; to force it, delete `mods/System/HeapSize/` and `told` in the game's folder |
| the patches of a game | nothing (the loader leaves them out after failed starts); to force it, delete `exefs_patches/` in the game's folder |
| everything automatic for one game | Advanced options > Automatic changes > Off (file `noauto`), and `nofit` in the game's folder |
| a new loader or menu | copy the builds that were in `sd/` before, kept in `previous-builds/`, back to `/switch/nx2-flow/` |
| the spare-block use | an empty file `/nx2-flow/nospare` |
| kaiHEN's changes | put the files of `kaihen-original/` back on the card, start HEN again |

## After a round: what to read

1. Per game `logs/nx2-flow/<title id>/log.txt`:
   - `[mem] at the start`: system resource and memory in use;
   - `[told]`, `[fit]`, `[patch]`, `[notice]`: what the loader told the game and changed;
   - `[audio]`: devices, channels, volumes, the auto tune mode (the quiet-sound question);
   - `REFUSED` / `[touch]`: a refused mapping and how much of what was mapped was ever written;
   - `[host]` with a backtrace: the loader itself ended the program — a loader bug, not the game.
2. `notice.txt`, `heaps.txt`, `fit-state.txt`, `allocs.txt` beside it.

## Before copying `sd/` to the card after a round

Compare `sd/` with what came back, so that the copy doesn't undo what the console did:

- a table: the checksum in the first lines of `logs/nx2-flow/<title>/heaps.txt` (`table <name> <size> <sum>`: FNV-1a of the
  unpacked table) against the unpacked table in `sd/…/mods/System/HeapSize/`. (`heapdef.byml` in the logs is the game's own
  table, not the one in use.)
- `told` against `told-last` in the logs.
- `patch-trial`: gone on the console means the patches held. Mark the game `proven` in `prepare.py`'s RECIPES, or the copy
  puts the patches on trial again (three short starts would then leave them out).

## Building the programs

    export DEVKITPRO=/opt/devkitpro
    (cd nx2-flow/loader && python3 tools/build_loader.py)      # out/nx2-game.nro
    (cd nx2-flow/menu && make PYTHON=python3)                   # out/nx2-flow.nro

Before copying a new loader or menu to `sd/switch/nx2-flow/`, move the ones there to `previous-builds/<date>/`.
