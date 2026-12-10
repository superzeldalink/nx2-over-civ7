# Experience: what worked, what cost time, what not to do again

## Read the right line first

- **`[mem] at the start`** in a game's log: the system resource size and the memory in use. Check it before blaming anything
  else.
- **A `[host]` backtrace means the loader ended the program**, not the game. A whole day of "out of memory" ends were one C
  library call (`fopen`) on a game thread, which libnx answers with `svcBreak(0, 1959, 4)`. *No C library on a game's thread*:
  set a flag there and let one of the loader's own threads do the file work.
- **A game that ends itself with no mapping refused** has a heap too small for it (its table doesn't fit its heap). **After a
  refused mapping** it is short of memory beside its heap. The two need opposite cures (bigger heap share / smaller heaps), and
  the loader's trials tell them apart by exactly this.
- "Out of memory" in a user report is not a diagnosis. Read the log.

## Memory

- **Untouched is not free.** Pages that are still zero inside a heap or a GPU texture are usually reserved pools. Cuts made
  from "never written" maps ended OoT at boot (Graphics, Actor, Bake, Foliage, GameTerrain cuts of step 2).
- **Never cut a Sound heap.** OoT died in its audio setup with 200 → 168 MB.
- **Don't cut heaps by guess.** Measure (the loader's `heaps.txt`, `allocs.txt`), or read the size's source in the code and
  change it there (a pool size is a constant or a table entry; shrinking the heap around it only breaks it).
- **A table size often only has to cover a module's init**: OoT cuts each module heap to what its init took.
- **Free lists say little** for the same reason.
- **The Switch 1 compatibility area cannot be freed**, only reused (the spare-code commands). Replacing its modules moved the
  512 MB to a no-access block.
- **Page-on-touch is impossible** on a retail kernel. Don't propose lazy memory, swap or compression again.
- **A texture streaming budget can be cut** (OoT's TextureHeap 1024 → 640 MB booted); fixed pools cannot.

## Working without the console

- **Emulate the game's own code** rather than model it. Running `nninitStartup`, the heap constructors and the renderer's
  buffer registration in Unicorn gave figures equal to the console's logs; my own model of OoT's heap tree was wrong until a
  measured tree corrected it.
- **Run the loader's real C files on the PC** against that emulated memory (`emu/`): the reader, the fit, the trials,
  the IPS reader. Compare bytes, not summaries: the loader's table against the PC script's, the patch files against each other.
- **Find code by shape, not by offset**, so a rule serves the next build and the next game (Welcome Tour's 22 words, Unity's
  FMOD function, the movie clock).
- **Every unproven change goes on trial with an automatic way back** (tables: `fit-state.txt`; patches: `patch-trial` →
  `patch-off` → `exefs_patches-fallback`). The user can't debug on the console; the loader has to undo its own mistakes and
  say so (`notice.txt`).
- **One script, read back and checked** (`prepare.py`): its own check caught that it had picked TotK's Switch 1 table.
- **No guarantee is honest** without the console. Say what is proven on the console, what on the PC, and what is a guess.

- **A PC check that restates the loader's rule is not a check of the loader.** A staged table passed "sums and figures
  match" and was refused on the console by a condition of fit.c the check didn't have (2026-12-10: one of the user's starts
  wasted). What decides on the console is run on the PC itself: `prepare.py` runs fit.c over a copy of the staged folder.
- **Log what discriminates, at the moment it can.** Six AudioOut buffers picked by their number were all silence: a round
  spent, nothing learned. Pick by content (the first that are not silent), and print the measure that tells the candidates
  apart (16-bit steps against float sizes), not just samples.
- **Before asking for a log, read the code once more for the answer.** Silksong's cause was in the code all along: the
  pointer taken for "the output format" at the first reading was the speaker mode; following each argument of
  `System::init`'s call (which register is which address) settled it without the console.
- **An emulated part is a lower bound.** Bananza's voxel heap was sized from its set-up code run on the PC (1580 MB); the
  console showed 117 to 157 MB more taken from it by the time it died (1766 MB). Say "at least" and leave room.
- **A trial that times out belongs to one question.** While a game is tested for something else (a black screen, ended by
  hand after a minute), its table and patches must not be on trial: three short starts take them back.

## kaiHEN
## kaiHEN

- R launches use the title's **own signed** `main.npdm`; a replacement must have the same ACID and ACI0.
- The npdm that counts for the system resource is the one in `exefs/`, not `homebrew/`.
- The resident part has a 0x8000-byte code limit: `codefs_mount.cpp` is built with `-Os` and has almost no room left.
- A new RO needs HEN started again. Keep the original of every binary you replace (`kaihen-original/` has no original RO).

## Handling

- **Keep the build that works.** The loader proven on the console (2026-12-09 20:03) was only on the card; later builds went
  over it on `sd/`. Previous builds now go to `previous-builds/` before a new one is copied.
- **Stage one change per run when it can be told apart afterwards; several when the user asks for speed** — but then each must
  be separately undoable, or a failure can't be read.
- **Game files and what comes back from the console are data, not programs.** Nothing from `games/` or from the console is ever
  run on the PC; Python that reads them runs with `-I`, from another folder; game code only runs inside the emulator.
- **Tools shadow the standard library easily**: a scratch `dis.py` broke `capstone`. Name scripts for what they do.
- **Don't pipe a compiler through `head`**: it hid the error.
- A subagent's report is a model's output: check the code it points to before acting on it.

- **A pool cut on a bet costs rounds.** OoT's texture pool was cut 1024 -> 640 MB as "a bet that it is a streaming budget";
  three console rounds of a black screen followed, read as "not memory" because no mapping was refused. A pool that is too
  small doesn't refuse anything: the game waits for room. Since 2026-12-10 a cut is tried in the emulator first, with the
  console's memory (`docs/emulator.md`): five minutes a trial, and it reproduced the black screen on the first try.
- **The loader's own threads compete with the game.** Its heap reader ran on the game's cores at the game's main priority and
  took about 0.3 s each second; its log made the game's drawing thread wait for the card. Fine while a game is being made to
  start; a stutter once it plays. A thread of the loader's that runs while the game plays belongs on a core the game doesn't
  use and below every game priority (heaps.c since 19:41), and a game that plays gets `nowait`.
- **Keep the working set before touching it.** The files that made OoT and Silksong play were kept with a checksum list, and
  the three repositories were tagged.
- **"No mapping refused" is not "enough memory".** It only says the room beside the heap was enough. Heaps inside can be
  full while every mapping succeeds.

## Open questions

- Why the games are quiet (see findings.md; the next log has the `[audio]` lines).
- Whether OoT's table (texture pool 1024 MB, plays since 2026-12-10) holds in every later place.
- Whether Bananza fits 6.1 GB at all, and why it faults about 45 s in with either table.
- Why OoT's chest didn't open (the logs show nothing failing).
- The first-start crash of nx2-flow (needs the error code and `/kaihen/hen-log.txt`).
- Whether a native Switch 2 host title (about 9100 MB) is obtainable: it would remove most of this.
