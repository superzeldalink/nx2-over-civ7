# The notes

Working notes from getting Switch 2 games to run with nx2-flow over a Switch 1 host title: Civilization VII
(`0100c3601518c000`), started holding R on kaiHEN. They were written as the work went, on one console (Switch 2,
system 23.0.1, handheld). Older parts describe states that were later fixed; the newest parts of each file are the current
ones. For the setup and the tested games, start at the [README](../README.md).

| Read | For |
|---|---|
| [findings.md](findings.md) | what was learned about the console, the host, memory, sound, the microphone, Switch 1 programs, and each game |
| [lessons.md](lessons.md) | what worked, what cost time, what not to do again |
| [workflow.md](workflow.md) | the round: prepare on the PC, copy to the card, play, copy the logs back |
| [tools.md](tools.md) | the PC tools (this repository's root, called `nx2-fit` in the notes) and their tests |
| [emulator.md](emulator.md) | running the games in the Lichii emulator on a PC, hosted as on the console |
| [changes.md](changes.md) | what was changed in nx2-flow (loader, menu) and kaiHEN, file by file |
| [timeline.md](timeline.md) | what happened when |

The notes name a few things that aren't in this repository:

- `kaihen-original/`, a copy of the kaiHEN files that were on the card before the fork's, to go back to;
- `oot-heapdef/`, files made from Ocarina of Time;
- `sd/`, `logs/`, `games/`, `previous-builds/`, the folders of a working copy (see the README's workspace layout).

## In one paragraph

Memory is the blocker, not files or graphics. A Switch 2 game sizes its heap from the memory it is told of, with a table
of heaps made for about 9 GB. Over Civ VII it must be told of about 6 GB, and its biggest heaps (textures) made smaller.
The game loader measures the heaps as the game runs and fits them by itself, start after start. `prepare.py` does
the rest from the NUP on a PC. The services a Switch 1 title may not use are stood in for, or passed on to the Switch 1
ones it may: sound through `audout:u` and `audren:u`, the microphone through `audin:u`. A Switch 1 program runs with the
console's own Switch 1 support code loaded beside it.
