"""prepare.py: every game in games/ made ready for the card, in one run, and what was made checked.

  python3 -I prepare.py [game.nup ...] [--games DIR] [--sd DIR] [--logs DIR] [--free MB] [--dry] [--no-emulator]

For each NUP (all of games/ when none is named) it reads the game (nothing of it is run on this machine: its start-up code is
run in a CPU emulator, emu/startup.py), says what kind of game it is, writes what that kind needs to <sd>/nx2-flow/<title>/, and
reads what it wrote back to check it. One line a game at the end. Copy the card folder to the card afterwards.

What it knows, by the game's engine and not by the game:
  a table of heaps (romfs/System/HeapSize/*.HeapDef.byml.zs)
      The heap the game asks for at its start is read off its own code (told of N MB it takes N less a figure, or all of it).
      A game that leaves a figure outside its heap is told so that its heap and that figure fit what the process has here, and
      its heap of textures (with the module it is in) loses what the heap is smaller by than on the game's console: the one heap
      that is far larger than the rest and that the game fills as it goes. The loader then measures the heaps as the game runs
      and fits them further by itself, start after start (loader/runtime/fit.c).
  Unity with its built-in sound (FMOD)
      The engine's sound output for this console lists its devices through a service a Switch title's process isn't given, finds
      none and turns sound off; a movie timed by the sound clock then stands still. The output of the console before (the same
      SDK calls a Switch game makes) is chosen in its place, and the movie's clock is made the unscaled game time.
  bezel (romfs/boot.nbinit)
      What it draws into is made for 3840 by 2160 whatever the screen is: made 1920 by 1080 (nx2fit.py's bezel_sizes).
What was measured on the console for one game and can't be derived (which pools, how far) is in RECIPES below, by title and
checked against the build: a table's sizes that held there, a table to try next, words of the code.

Changes to a game's code that have not run on a console yet are put on trial (<folder>/patch-trial): the loader leaves them
out by itself if the game ends at its start with them (fit.c, nx2_patch_*), and a table on trial is taken back the same way.
"""
import argparse, glob, json, os, re, shutil, struct, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE) if os.path.basename(HERE) == 'nx2-fit' else HERE  # the workspace: the folder above , or the tools' own folder at the root of a clone of nx2-over-civ7
sys.path.insert(0, HERE)
import heapdef, ips, nso, nup, nx2fit, zs

FREE_MB = 6194       # what the process has for the game over the user's host (the log: "... MB given back to the kernel for the game's SDK")
SDK_MB = 64          # left outside the game's heap and its own figure, for what its SDK takes besides
CONSOLE_MB = 8992    # what a game is told of on its own console
MB = 1 << 20


def movz(reg, value):
    """mov wN, #value: 16 bits, or 16 bits shifted by 16"""
    if value < 0x10000: return 0x52800000 | value << 5 | reg
    assert not value & 0xFFFF and not value >> 32, '%#x does not fit one mov' % value
    return 0x52A00000 | (value >> 16) << 5 | reg


# ---------------------------------------------------------------- what the console measured, by game
RECIPES = {
    '0400486024dec000': dict(   # The Legend of Zelda: Ocarina of Time
        build='E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348',
        # 2026-12-10 evening, from the emulator on the PC (docs/emulator.md, "Ocarina of Time's black screen, on the PC"): the
        # black screen after loading was the texture pool. With 640 MB the game never finishes a load (on the PC as on the console:
        # 640 and 770 MB never get past the loading icon, 900 and 1024 MB do); with a pool of 1024 MB the next limit was the actors'
        # heap (133 MB full at the title; the forest's actors reach 184 MB with full memory). This table, run in the emulator with
        # the console's memory (EDEN_NX2_APP_POOL_MIB=6339: the game is told 6192 MB, as here) and the words below: the title has
        # all 1021 of its actors' heaps, as with full memory; past the loading screen at 192 s, as with full memory; no mapping
        # refused; 2030 MB beside the heap at the title (the game's resource heap takes what is free, ~80 MB stay unmapped).
        # Not seen on the PC: anything after the first scene (the PC's software renderer stalls there), and a save being loaded.
        # The heap is told - 2802 = 4224 MB. Taken as proven, so that short starts don't take it back to the table before
        # (told 6574: TextureHeap 655360, ゲームグラフィックス 1111040, Actor 220160, ActorInstanceHeap 136192: black after loading).
        # 2026-12-10 night (console, 28 minutes from the forest through the Deku Tree to Gohma): actors went missing (a shop's
        # seller, a Gold Skulltula's token, a Deku Scrub's nut), all back after a save and load, and the game ended itself at
        # the Kokiri Emerald (a load's handle in state 4, failed, main+3b37c08 -> abort). ActorInstanceHeap held 114 MB of
        # actors' heaps spread to its very end (200.0 MB): too broken up for a new one. Made 262 MB, paid for by room that was
        # the same in every run: ModuleSystem's own 44.5 MB never used (38 of it), and ゲームグラフィックス -24 MB (CreateModelScene
        # takes all it has left and had 31.4 MB never used). The heap and the memory beside it stay as they were. Run in the
        # emulator with the console's memory and the user's save: the scene loads, ModuleSystem keeps 8.5 MB, CreateModelScene 7.4.
        # 2026-12-11 (console, the table above: the same failed load and abort, after 3 minutes, not 28): ゲームグラフィックス -24 MB
        # was wrong. CreateModelScene's 31.4 MB was "free at every reading", but allocs.txt (19:30) has a 32 MB request of it met
        # when its largest free block was 32.0 MB: between readings it is all used. Put back. And the texture pool: allocs.txt has
        # its one block (1056.7 MB) with 10.3 MB of pages never written after 7 minutes; the game's own is 2400 MB, and missing
        # textures, the rainbow glare, missing models and a load that fails fit a pool at its end, gone after a reload. +400 MB
        # for it from beside the heap (told 7026 -> 7426): what the game maps there is a cache that keeps 128 MB of the process
        # free whatever it has (every console run), so it is the one that can give. The actors' heap keeps ModuleSystem's 38 MB
        # (238 MB). In the emulator with the console's memory and the user's save: the scene loads; the mappings refused beside
        # the heap come in one burst at the save's load (378, 156 before) and stop; CreateModelScene 31.4 MB free again.
        # 2026-12-11 morning (console, the table just above: told 7426): the abort again, after 4.5 minutes, right after 28 mappings
        # beside the heap were refused with the process at 0 KB free. The cache there is not one that gives way: it wants some
        # 1840 MB whatever it has (at told 7026 the 128 MB left over was what it didn't want), and the texture pool was written
        # to its end at 1457 MB as at 1024 (it fills what it gets: its fullness says nothing). No heap refused anything (allocs.txt:
        # couldnt 0). Back to the table of the 28-minute run (the gem), allocs kept on. This game wants more memory than the
        # process over Civ VII has; moving it between its parts gives one part what another loses.
        # 2026-12-11: TextureHeap 1024 -> 924 MB, ゲームグラフィックス as it was: CreateModelScene (what it has left) 367 -> 467 MB.
        # With the smaller textures (texhalf below) the first scene writes 524 of the pool's 967 MB; CreateModelScene had 31 MB
        # free and asks for 32 MB at a time, and 24 MB less of it ended the game in 3 minutes: now 131 MB free there (the
        # emulator, the console's memory, the user's save: the scene loads, nothing refused).
        # 2026-12-11 evening (console, texhalf, told 7026): three runs. 14 minutes, then a soft lock at Hyrule Castle after Impa left
        # (the user), with the mappings beside the heap refused from 727 s to the end, the process at 0-6 MB free; 7 minutes
        # fine, refused at 17 s and 43-82 s; and both at the save's load. The 28-minute run (the same told, the same 1969 MB
        # beside the heap, full textures) had none refused at all. With textures half the size, the pool keeps twice as many,
        # and the cache beside the heap (what the game keeps of what is loaded) wants more than the 1969 MB. 200 MB of the heap
        # given back to the room beside it (told 7026 -> 6826): TextureHeap 924 -> 788 MB (the first scene writes 528 of it),
        # and CreateModelScene 467 -> 403 MB (ゲームグラフィックス -200 MB; allocs.txt of the 7 minutes: at least 99.4 MB left
        # after every request, so its most in use was 368 MB).
        # 2026-12-14 and 15 (console): with the texture pool at 831 MB (TextureHeap 788) the game ended a few seconds after the
        # Weird Egg hatched at Hyrule Castle, every time (a fault, error 2168-0002): told of 6794 and of 6826, HDR asked for or
        # not, the hatched item's textures halved or not. No heap had refused a request and no mapping was refused near it, but
        # the game had never stopped loading at the castle: 9260 and 10009 files opened by the hatch, its loading thread running
        # 51 and 74% of the time (the recorder). With the pool at 1067 MB (told 7026): 7371 files, the loading thread idle, and
        # the hatch passes, as it had on 2026-12-11 with 967 MB. So the pool gets its 967 MB back (TextureHeap 924) and
        # CreateModelScene keeps the 403 MB of the long sessions (ゲームグラフィックス 1405 MB: it gets what the pool leaves, less
        # 35 MB); the 136 MB come from beside the heap (told 6826 -> 6962, still 64 MB more there than at 7026). The emulator
        # with the console's memory: the game takes the table, nothing refused. The console: the hatch passes, with HDR asked
        # for. Not yet: a long session at this figure. nofit (below): the loader's own fitting answers a mapping refused beside
        # the heap, and this game always has some, by taking from the heaps and lowering the figure; the pool must keep its size.
        table=dict(told=6962, sizes={'TextureHeap': 946176, 'ゲームグラフィックス': 1438720, 'Actor': 288768, 'ActorInstanceHeap': 204800, 'Foliage': 174080}),
        proven=True,
        # two pools whose sizes are numbers in the code (allocs.txt: who asked, how much of it was ever taken or written)
        words=[(0x2C00934, movz(0, 248 << 20), movz(0, 168 << 20), 'the foliage pool ("Foliage Scene Heap"): 248 -> 168 MB'),
               (0x344D78, movz(3, 12288), movz(3, 3072), 'a texture of 12288 by 12288 (288 MB, all zeros): its side 3072 (18 MB)'),
               (0xC30C24, movz(3, 12288), movz(3, 3072), 'the same texture made elsewhere: width'),
               (0xC30C2C, movz(4, 12288), movz(4, 3072), 'the same texture made elsewhere: height')],
        # texhalf removes the largest mip of eligible textures during loading. With a
        # 512-pixel threshold the first scene wrote 527 MiB of the pool instead of 1024.
        # Castle and ranch runs exhausted physical mappings beside the heap (10801).
        # Keep the hatch-tested pool. Return unused pages of reduced files and lend
        # up to 208 MiB of spare pages for large assets, subject to unpack-cache room.
        # nowait keeps game threads from waiting for log writes. mic enables humming.
        # The fixed 6962 MiB profile needs no heap samples. Skip the background scans and
        # allocation tracing, keeping the HUD. For another trace, remove noheaps and add allocs.
        # Market loads still exhausted mappings at 512 pixels with the reserve.
        files={'nowait': b'', 'noheaps': b'', 'texhalf': b'256 release\n', 'lend': b'208\n', 'mic': b'', 'nofit': b''},
        deep='oot'),
    '040074a01bf12000': dict(   # Donkey Kong Bananza
        # its heap is all it is told of, cut into Stationed > Sequence > Scene > SubScene; a stage's SubScene is made at its table
        # size inside a Scene that only got 2112 MB here, isn't made, and the game ends on it. 1500 MB is a first figure, not a
        # measured one: the loader's heaps.txt of the next run says what each takes.
        # 2026-12-10 08:33 (heaps.txt of that run, and the game's own stage set-up run in the emulator): "SubScene" is the size of
        # VoxelSceneHeap, made inside the stage's scene heap; with 1500 MB its pools take 1129 MB and a 450 MB block the stage asks
        # of it later (VoxelGeometryCulling, a constant at main+3c7cb0) is not given; 1580 MB is the least that gives it. The scene
        # heap had 1962 MB and needs 2029 at least. The room comes from two heaps with pages never written in the whole run, and
        # whose inner heaps take "the rest" (heaps.txt: ForStationedResource is all of StationedResource but the 10 MB at its end,
        # GSys is taken from directly): GSys 280 MB of 506 never written, StationedResource 121 MB of 440. Not taken, though
        # unused in that run: VoxelSystem (its inner heap is 157.5 of 160 MB by a size the table doesn't show, and what a stage
        # with dug ground asks of it was not seen) and SequenceResource (20 MB, of the stage's).
        # 2026-12-10, second round (the table above was refused by the loader, so the run was the 1500 MB one again, read whole
        # this time): VoxelSceneHeap had 224 MB free of 1500 at the end (184 at the least) and is asked for a 450 MB block: it
        # needs 1766 MB. The scene heap outside it had 36 MB free of 462. The process has 6192 MB since the loader's reader grew:
        # told 6128.
        table=dict(told=6168, sizes={'SubScene': 1536000}),
        # VoxelSystem: its inner heap is "all the parent can give, less 2.5 MB" (main+545b54..545b6c), so a smaller size reaches
        # it as it should; all 157.5 MB of it were free at every look of both runs, the stage's voxel set-up included. What a
        # stage asks of it later is not known: 97.5 MB are left.
        # 2026-12-10 evening (two console runs with the trial before this one, then the emulator with the console's memory): the
        # game faults at the same moment with it, about 45 s in. The stage's scene heap (a frame heap) needs 2412.4 MB at the
        # opening with SubScene 1770 (read in the emulator with all memory and that trial: used 2412.4 at two readings 210 s apart,
        # 642 MB of it outside the voxel heap, not the 530 thought), and the console gave it 2300: a request it can't meet returns
        # nothing and the game writes into it (the emulator with the console's memory faults there too, without the loader). The
        # heap trees of the two runs are the same but for the scene heap's size. 180 MB more for it, from heaps whose use the
        # readings show the same from the title through the stage load (full memory and the console's alike): GSys 225 MB used of
        # 306, ForStationedResource 309 of 350, StationedLayoutResource 269 of 300, ForLocalizeResource 17 of 41, VoxelSystemData
        # 6.6 of 97.5, ForPlayerResourceHeap 277 of 345 (it grew during the stage load: 20 MB only); and told 6128 -> 6168 (the
        # process kept 67 MB free beside the heap, and nothing took any of it in either run).
        trial=dict(told=6168, sizes={'SubScene': 2109440, 'StationedResourceTexture': 460800, 'GSys': 246784, 'StationedResource': 348160, 'VoxelSystem': 61440,
                                     'StationedLayoutResource': 286720, 'LocalizeResource': 31744, 'PlayerResource': 337920,
                                     'SequenceResource': 10240, 'Font': 25600},
                   looks=100, was_looks=40,
                   note='made on the PC from the runs of 2026-12-10 (evening): the stage\'s scene heap needs 2412 MB at the opening and had '
                        '2300; 180 MB more from heaps the readings show unused from the title through the stage load: GSys 306 -> 256, '
                        'StationedResource 360 -> 340, StationedLayoutResource 300 -> 280, LocalizeResource 41 -> 31, VoxelSystem 100 -> 80, '
                        'PlayerResource 360 -> 340 MB; told 6128 -> 6168 MB (67 MB were free beside the heap). 2026-12-11 late: the voxel '
                        'heap (SubScene) 1770 -> 1890 MB so that the stage\'s 450 MB voxel block is given (it was refused), from SequenceResource '
                        '30 -> 10, VoxelSystem 80 -> 60, GSys 256 -> 241, PlayerResource 340 -> 330, Font 30 -> 25 MB. 2026-12-11 night: textures '
                        'halved as they load (texhalf), the texture pool 700 -> 400 MB, the voxel heap 1890 -> 2190 MB for the second stage. 23:30: '
                        'texhalf off (the textures looked bad), the pool 450 MB, the voxel heap 2060 MB: the second stage ran out of room '
                        'beside the voxel heap (its drawing thread\'s stack), which now gets 80 MB more'),
        # 2026-12-11: with this trial the console got further (seven more worker threads, the stage's set-up) and still ended,
        # some 45-55 s in, while the emulator with the same table and heap ran 280 s past it. The last heaps.txt was from the
        # title (written every 10 s): heapsoften has it written every second for five minutes, so the next one is from the end.
        # 2026-12-11 morning: heapsoften's last reading, written as the game ended (58 s): no heap short (the stage's scene heap 257 MB
        # free, every heap as in the emulator's run that went on), and the end at the same line as the run before (the 3D texture of
        # 512x512x46, threads 92-98). Deterministic, and not in the emulator: nowatch takes away the loader's watch (it stops the
        # main thread ten times a second for the first two minutes), the one thing of the loader's in the game's way left to try.
        # 2026-12-11 afternoon: nowatch didn't change it (the user: "bananza still fail"). The emulator with the loader hosted as on
        # the console (hostrun.sh) runs past that point too, so the end is the console's own. recorder: where every busy thread was,
        # 100 times a second, and the graphics calls, in recorder.dat as the game runs (recorder.py reads it).
        # 2026-12-11 evening: two runs with the recorder, both ended inside the same job of thread 58's (main+e8f60, 200-250 ms into
        # it), which the emulator runs through in 561 ms. And the game's threads were found 1783 times waiting in the loader's log
        # writer for the card (the main thread 1.5 s at once, thread 58 0.6 s at 47 s, from the texture watch's lines); in the
        # emulator never. nowait: no thread of the game's waits for a line (as OoT since its stutter). heapsoften off: it showed no
        # heap short, and its half a MB a second went to the card the game reads its NUP from.
        # 2026-12-11 night: nowait didn't change the end (a third run, 239 ms into the job); the crash dump is encrypted; the card's
        # slowness brought into the emulator didn't make it end. recorder's "hot": thread 58's registers about every millisecond while
        # it is in that job (main+e8f60..ec890, its own function and what it calls), each look written as it is taken, to regs.dat.
        # 2026-12-11 late (two console runs with it: thread 58 last seen at main+3cfb68, a list walk in the voxel code, 1-11 ms after
        # its job; the emulator, hosted, with the allocation log on for the first time for Bananza, h-5): the stage set-up asks the
        # voxel heap (SubScene) for one block of 450 MB (main+178564 < ... < main+480a9c < main+3ca718 < main+3c8dd4 < main+6908c0)
        # and is refused: its largest free piece was 415 MB of 467 free. The game goes on with an empty heap in its place
        # (main+480b50: pointer 0, size 0). The game's own SubScene is 2830 MB: it never runs that way on a console of its own.
        # The crash's place (main+3cf510..3cfc1c) is voxel code too. SubScene 1810 (h-7): the block given (largest 455 MB), but
        # the stage's loads of 40+40+20+20 MB into the voxel heap (main+641c28 / 643ae8, from main+5fe9cc and 3cb84c) then refused
        # 155 times (57 MB left). SubScene 1890 (h-8): given, the loads refused 76 and 75 times and then given (85 MB in one
        # piece, 137.5 free); the game on to the end of the run, 49 a second, no fault. The scene heap around it needs 642 MB
        # beside it (2412 at the opening with 1770): 21 MB to spare at 2553. The 80 MB more come from heaps far from full in the
        # console's last reading and both emulator runs (least free): SequenceResource 30 -> 10 (28.7 of 29 free), VoxelSystem
        # 80 -> 60 (its data heap 38.7 of 77.5 free at the least; all free in h-8), GSys 256 -> 241 (30.3 free), PlayerResource
        # 340 -> 330 (47.8 free; it grows with what the player has: watch), Font 30 -> 25 (12 free). allocs: the console's
        # allocation log for Bananza, to see the block given there. recorder's walk: the list at main+3cfb28 read while thread 58
        # is in it (recorder.c walk_read).
        # 2026-12-11 night (the console, 21:09-21:16, the setup of 20:52): the 450 MB block given, thread 58's job passed, the first
        # stage played 7 minutes. Then the second stage (UnderLevelStage): a new scene heap and voxel heap of 1890 MB whose pools
        # take more than the first stage's (Fixed 300 not 160, TempResource 330 not 280), 532 MB free before its octree heap (250)
        # and the 450 MB block: some 170 MB short, and the 40+40+20+20 MB loads after; the game ended 424.6 s in, while the
        # loader's threads read its files. The voxel heap wants some 2190 MB for that stage (the game's own table of stages,
        # RSDB/VoxelHeapSize: main levels need far more, 2400-2500). The room: the texture pool (StationedResourceTexture, 700 MB,
        # agl::TextureDataMgr's) was written 345 MB deep at the first stage in the emulator (p-3; the console's allocation log: 355
        # MB at 150 s), and 199 MB with the textures halved as they load (p-5, texhalf as OoT's: 2D textures of both sides 512 or
        # more lose their largest level). 700 -> 400 MB leaves 200 MB over that; SubScene 1890 -> 2190 MB. A stage with more
        # textures than the first could fill the pool: watch for missing textures. recorder without "hot": thread 58's job is
        # passed; where every busy thread was, as before.
        # 2026-12-11 23:00 (the console: two runs into the second stage, the 20:52 table and this one): both ended the same way,
        # seven seconds into the second stage's load, the game's own abort: its thread SceneGraphicsDrawer::Calc (main+471a54,
        # made at main+461de0) got no 1 MB stack (main+1949e0 gave nothing: "MapMemory ... of 0x0 ... REFUSED", then Break from
        # nn::os::CreateThread). That stack comes from the stage's scene heap (a frame heap, which allocs.c doesn't see), the room
        # beside the voxel heap: the scene heap is "the rest" (2594.8 MB for the second stage, 2549.8 for the first), and up to
        # the end of its six 20 MB actor heaps 2163 MB of it are taken; 432 MB were left beside for the second stage (388 for the
        # first, which used some 367 of them). The 2190 MB voxel heap took all 300 MB the pool gave, so the room beside it was the
        # same 432 MB, and the run ended the same way. And the halved textures looked bad on the console (blocky rock walls: most
        # of Bananza's texture memory is ASTC 8x8 and 5x4; OoT's mostly 5x5 and BC). Now: texhalf off; the pool 700 -> 450 MB
        # (the full textures were written 345 MB deep at the first stage, p-3; 355 on the console); SubScene 2060 MB (the second
        # stage wants some 240 MB more of it than the first, which ended with 137.5 MB free at 1890: some 67 MB spare); the scene
        # heap 250 MB larger, 80 of it beside the voxel heap (432 -> 512 MB). Not measured: how much beside the second stage
        # takes in all (it ran out before its load was over).
        files={'nowait': b'', 'nowatch': b'', 'allocs': b'', 'recorder': b''}),
    # Metroid Prime 4 Beyond (2026-12-11, its first start on the console, nothing staged for it): a black screen, no end. Its
    # SDK started, the save mounted, the language asked; then a transfer memory of 12 MB, and the main thread waited in a
    # message to a service (the loader's send_sync) for the two minutes the watch looked. 4 threads, no graphics call. Its heap
    # 6126 MB (6144 asked first: refused). No table of heaps of the kind heaps.c reads. ipclog: every message to a service
    # said, as it is sent too (svc.c), so the one that never comes back is named.
    # Metroid Prime 4 (a Switch program): its graphics through the Switch 2's code for Switch games, loaded after its main by the
    # loader (<folder>/compat; the modules in nx2-flow/compat/, made from the console's memory: adhoc/compat/mknso.py).
    # 2026-12-12 08:05 (the console, the 08:01 setup): past nnCompat's start, nnMain, the GPU through the applet service, nvn's
    # names; the log stops inside nnCompat's nvnDeviceInitialize (after svc 0x80 on 8 KB) with no fault told. recorder: where
    # every busy thread was at the end (the console's own report of the end is read at the next start, report.txt).
    # 08:11 (the 08:10 setup): the console's report says 2168-0002, a data abort, 13 s in, at the same place. nnCompat had pinned
    # 8 KB (svc 0x80), asked the GPU service to map it (TIPC 28 and 119 on the GPU's sessions, both answered 0), and unpinned it;
    # its GPU thread was in a request to the GPU service when the process ended. ipcbytes: the first 80 bytes of each message to
    # the GPU's sessions (appletOE.000*, 57 of them) and of each answer.
    # 08:22 (the 08:17 setup): the bytes: the GPU worker's request 103 (GPU memory for the device, the 8 KB) was refused, 0x2f3,
    # then the crash. The 08:41 loader asks it again as 101, what a Switch 2 game's SDK asks (svc.c, gpu_103).
    # 08:49 (the 08:46 setup): every 103 asked again as 101 and granted, no crash; the game drew and presented 6-9 pictures a second
    # for two minutes, the screen black. Its threads waited mostly in the loader's log (ipclog: every message, the controllers'
    # by the thousand). From the 09:xx setup: no ipclog, nowait, nowatch; ipcbytes at most 8 messages of each kind.
    '010019a01e2f2000': dict(files={'compat': b'', 'recorder': b'', 'ipcbytes': b'appletOE.000', 'nowait': b'', 'nowatch': b''}),
    '040057c02159a000': dict(proven=True),   # Nintendo Switch 2 Welcome Tour: its bezel patch runs on the console (2026-12-09)
    # Hollow Knight: Silksong: the sound patch with the output's sample format (two more words) ran on the console and held 90 s
    # (log: "the changes of exefs_patches have held (90 s): they stay"); the user: "silksong okay now, audio okay" (2026-12-10 evening).
    '040013c00e930000': dict(proven=True),
    '0400c3f00006e000': dict(   # Mario Kart World 1.8.0
        build='D00E4F399E411D0613AA8D26B1C02FEF',
        # The game reads Default here, not the loader's preferred Product table.
        # Keep the full replay pool: four 36.75 MiB buffers alone exceed the old cut.
        table=dict(told=6882, all_tables=True, sizes={
            'aglTextureDataManager': 483328, 'pre_Graphics': 1215488, 'GraphicsSystem': 128000}),
        # Only the low half of the root size changes; the following movk still supplies 4 GiB.
        words=[(0xca866c, 0xd2b84c14, 0xd2a98014, 'root heap: 7206 to 5312 MiB')],
        proven=True,
        files={'texhalf': b'512 release two=512\n', 'lend': b'', 'nofit': b''}),
    '04008e001f098000': dict(   # Nintendo Switch Sports Resort 1.1.0
        build='3941550A42845731651BCD05EDBB47031FFCCA26',
        # Leave space for the menu players and cameras, and 192 MiB more outside
        # the heap than in the first HDR trial. Movie audio uses SDK AudioOut.
        # 2026-12-26 (console): the game closed in the scene after the second match; after the first one that scene had left
        # the process 30 MB. Told of 256 MB less (6446 -> 6190): ModuleSystem never wrote its last 425 MB in that run.
        table=dict(told=6190, sizes={'TextureHeap': 1931264, 'GameGraphics': 2009088}),
        # Multiplayer in table mode. The game locks sports for two players or more, or asks for the TV mode, while the
        # console isn't on a TV; the number of controllers is still checked.
        words=[(0x36b92c4, 0x37000148, 0x1400000a, 'sport select: not locked for two players or more off the TV'),
               (0x31b1a00, 0xb001aea8, 0x52800020, 'the TV rule: no TV needed (as in the staff credits)'),
               (0x31b1a04, 0x91052108, 0xd65f03c0, 'the same: return'),
               (0x335f0c4, 0xb94f9d08, 0x2a1f03e8, 'the TV rule of the other play mode: no TV needed'),
               (0x335d400, 0x34fff940, 0x17ffffca, 'the same at the start of the TV notice'),
               (0x453b18, 0x34ffe560, 0x17ffff2b, 'the same in its third copy'),
               (0x4037e0, 0x34000100, 0x14000008, 'the same in the watch during play')],
        proven=True,
        files={'texhalf': b'512 release two=512\n', 'lend': b'', 'nofit': b'', 'streamout': b''}),
    '0400380020056000': dict(   # Splatoon Raiders
        build='663C2E087A083F05307F229DFC4042D5BCC906B6',
        # 2026-12-15 (console): the tutorial beach's ground was drawn wrong (patches of ink colours; flat yellow with smaller
        # textures) with the process at 0-2 MB free. The game keeps every resource file in an address region of its own
        # (main+31cb780), the texture used in place, and paints into ink maps of 8 texels a unit: seven textures of 6400 by
        # 6400 for the beach, 880 MB, in a heap of 915 MB of their own (main+2b39940). Short of memory it never made them and
        # went on without. With them the beach holds 7513 MB (the emulator, the loader hosted with memory to spare), 644 MB
        # more than the process has over Civ VII. Where they come from:
        # - texhalf "512 release two=512": textures of both sides 512 and more lose their two largest levels, and the pages
        #   the cut file no longer uses go back to the process (544 MB for each 1000 files cut). Without release nothing is
        #   saved here: the file's region stays as large as it was.
        # - lend: the loader's idle spare pages take the game's regions of 6 MB and more (177 MB: its two shader archives
        #   and the graphics library's resources, which stay for the whole run).
        # - the table: the actors' heap 192 MB smaller (56 MB of ActorInstanceHeap free on the beach), MountRomCache 40 MB
        #   smaller (never written in any run); told of 128 MB less besides (what ModuleSystem never wrote in any run).
        #   Sound can't give: its heap is 325 MB after its start (a pool of 300 MB is a number in the code) and a module
        #   larger than its table entry ends the game at its start (main+3e06b70).
        # The emulator with the console's memory: the beach with its ink maps, 50 to 53 MB free, no mapping refused.
        # 2026-12-16 (console): the ground is right and the game plays (the tester). Not measured: any later scene.
        # nofit: the loader's own fitting would take a table back after three short starts, and this one is fitted by hand.
        table=dict(told=8632, sizes={'Actor': 402432, 'ActorInstanceHeap': 387072, 'MountRomCache': 8192}),
        proven=True,
        files={'texhalf': b'512 release two=512\n', 'lend': b'', 'nofit': b''}),
    # Metroid Prime 4: Beyond, Switch 2 Edition 1.1.0: what makes it start a new game in Civ VII's memory is in the loader (fit.c,
    # mp4mem.c; docs/findings.md). These are the switches it was played with on the console (2026-12-24), less nohdr: HDR is asked
    # for since. bounce wasn't the crash's fix; it stays because the working run had it.
    '040019a01e2f2001': dict(files={'pakheaders': b'', 'bounce': b'', 'nowait': b'', 'nowatch': b'',
                                    'game.cfg': b'start=loader\nvolume=150\n'}),
    '0400341027e14000': dict(   # Stellar Blade
        build='7DD1A600B0D3D1A623D1F77C44EB8F25',
        # Unreal 4.26: no table of heaps. It maps its memory page by page and ends itself when what it was told of, less 4 MB,
        # is used up. Told of 5850 MB, about all the kernel has for it here. The rest is in the loader (sbmem.c): spare pages lent
        # to it, and its textures held back as memory runs low. docs/findings.md has what each change saves.
        # 2026-12-28 (console): plays; the city, the ship, the wasteland, fights, a quest, the menu, a change of costume (the tester).
        words=[(0x444a7dc, 0x5280bb94, 0x52802594, 'texture pool: 300 MB, not 1500'),
               (0x444a7f4, 0x5280ed88, 0x52802588, 'the same, not 1900'),
               (0x444a830, 0x5280bb94, 0x52802594, 'the same, not 1500'),
               (0x444a838, 0x5280bb94, 0x52802594, 'the same, not 1500'),
               (0x444aa04, 0x52802594, 0x52801914, 'mesh pool: 200 MB, not 300'),
               (0x87ebdb8, 0x52803202, 0x52801902, 'render targets kept for later: 200 MB, not 400'),
               (0x972d404, 0x2a1f03f4, 0x52a00194, 'reflection probes: the upload starts after the 128 level of the data'),
               (0x972d40c, 0x2a1f03fb, 0x5280003b, 'the same: from level 1'),
               (0x972d750, 0x2a1b03e5, 0x51000765, 'the same: level n goes to level n - 1 (unlock)'),
               (0x972d7a4, 0x2a1b03e5, 0x51000765, 'the same (lock)'),
               (0xa8ce194, 0xb944ed08, 0x52802008, "sky light's cubemaps: 256 at the most, not 1024"),
               (0xa8ee25c, 0x52808002, 0x52802002, 'distance-field atlas: 256 deep, not 1024'),
               (0xa8ee38c, 0x52808002, 0x52802002, 'the same (the two must be equal)'),
               (0xac92678, 0x6b08029f, 0x6b08069f, "reflection probes: the data's size is twice the array's"),
               (0xac9bdc8, 0x52801002, 0x52800802, 'reflection probes: 64, not 128'),
               (0xb3401fc, 0x7a40b924, 0x7a5fb924, 'texture streamer: no load that is let through whatever is left'),
               (0xb3592ac, 0xb9800108, 0x52802588, 'texture pool: 300 MB (settings)'),
               (0xb35a0c0, 0xb8685aa8, 0x52802588, 'the same'),
               (0xb35a0ec, 0xb8685aa8, 0x52801908, 'mesh pool: 200 MB (settings)'),
               (0xb35a334, 0xb94002a8, 0x52802588, 'texture pool: 300 MB (settings)'),
               (0xb35a34c, 0xb94002a8, 0x52801908, 'mesh pool: 200 MB (settings)'),
               (0xb35aafc, 0x37000074, 0xd503201f, 'texture streamer: its limits hold in a loading screen too'),
               (0xb422550, 0x540000e1, 0xd503201f, 'virtual textures: the scale below is used for every pool'),
               (0xdd31030, 0x00000001, 0x00000000, 'no extra memory for textures in cutscenes (data)'),
               (0xdd36db4, 0x3f800000, 0x3f000000, 'virtual textures: pools of half the size (data)')],
        proven=True,
        files={'told': b'5850'}),
    # Mewgenics: its heap is what it is told less 2048 MB. Told 5618 MB by the loader it had 3570 MB, left 2451 MB unused and ended
    # with 2168-0002. Told 7900 it has 5852 MB, 169 MB are left, and it ran for the six minutes of the log (console, 2026-12-19).
    '04009b802881a000': dict(files={'told': b'7900', 'nowait': b'', 'nowatch': b''}),
    # The Legend of Zelda: Breath of the Wild, Switch 2 Edition 1.9.0: no table of heaps, the sizes are in its code, and it asks for
    # 8920 MB whatever it is told (refused here: 2168-0002 before the first picture). Its heap is made 6126 MB, what the loader tells by
    # itself. All of the cut came out of the texture store at first (3610 to 816 MB). That started and played on the console, but textures
    # went flat after a blood moon and the game crashed (the tester, 2026-12-31): the first room alone takes 638 MB of it. Now it has
    # 1406 MB, and three other areas have the smaller sizes the game's own code has for them (docs/findings.md). These sizes have run in
    # the emulator only, up to the opening; proven stands because without the words the game doesn't start at all.
    '04007ef00011e001': dict(
        build='417ADA05F4C747CD9A2B408FF581A526', proven=True,
        words=[(0x1220, 0xd2a5b000, 0xd2afdc00, 'the heap asked for: 8920 to 6126 MiB'),
               (0x1224, 0xf2c00040, 0xf2c00020, 'the same: its upper half'),
               (0x8f9194, 0xd2a53008, 0xd2af5c08, 'root heap: 8856 to 6062 MiB (the heap less 64)'),
               (0x8f919c, 0xf2c00048, 0xf2c00028, 'the same: its upper half'),
               (0xf5363c, 0x52bc340b, 0x52aafc0b, 'texture store: 3610 to 1406 MiB'),
               (0xf53698, 0x52a89c18, 0x52a6e418, 'large resources: 1102 to 882 MiB'),
               (0xf5369c, 0x52a54619, 0x52a3d419, 'small resources: 675 to 490 MiB'),
               (0x13ed38c, 0x52a42008, 0x52a2ae08, 'placed objects: 528 to 343 MiB')],
        files={'told': b'6126'}),
}


# ---------------------------------------------------------------- a game file
class Game:
    def __init__(self, path, cache):
        self.path = path
        self.f = open(path, 'rb')
        self.toc = nup.parse(self.f)
        self.paths = nx2fit.files_of(self.toc)
        self.title = '%016x' % self.toc[1][0]['title']
        self.cache = os.path.join(cache, self.title)      # (only what was unpacked from the game is kept there: no script)
        self._main = None

    def read(self, path): return nx2fit.read(self.f, self.toc, self.paths[path])

    def main(self):
        """(image, build id as a patch file is named, size of its code, path of the image on disk)"""
        if self._main: return self._main
        st = os.stat(self.path)
        key = '%d %d' % (st.st_size, int(st.st_mtime))
        if self.title == '040019a01e2f2001':
            key += ' exefs:%d' % self.paths['exefs/main'][1]
        note, image_path = os.path.join(self.cache, 'main.json'), os.path.join(self.cache, 'main.img')
        if os.path.exists(note) and os.path.exists(image_path):
            n = json.load(open(note))
            if n.get('key') == key:
                self._main = (open(image_path, 'rb').read(), n['build'], n['text'], image_path)
                return self._main
        image, build, segments, bss = nso.image(self.read('exefs/main'))
        build = re.sub(r'(00)+$', '', build) or build       # (a patch file is named by the build id without the zeros it ends in)
        os.makedirs(self.cache, exist_ok=True)
        open(image_path, 'wb').write(image)
        json.dump(dict(key=key, build=build, text=segments[0][1]), open(note, 'w'))
        self._main = (image, build, segments[0][1], image_path)
        return self._main


class Plan:
    """what a game's folder of the card is to hold"""
    def __init__(self):
        self.files, self.said, self.checks, self.unknown = {}, [], [], []
        self.trees = []   # (a folder of the PC's, where its files go under the game's folder): whole folders of files, as they are
        self.kind, self.trial_patches, self.heap = 'no kind known', False, None
    def say(self, s): self.said.append(s)


def fnv(d):
    h = 0xCBF29CE484222325
    for b in d: h = ((h ^ b) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def emulated(image_path, tolds, use=True):
    """the game's own start-up code asked, in the emulator: {'rule': [kind, MB], 'asked': {told: bytes}} or None"""
    if not use: return None
    try:
        out = subprocess.run([sys.executable, os.path.join(HERE, 'emu', 'startup.py'), '--json', image_path] + [str(t) for t in tolds],
                             capture_output=True, text=True, timeout=600)
        if out.returncode: return None
        return json.loads(out.stdout.strip().split('\n')[-1])
    except Exception:
        return None


def free_measured(logs, title, default):
    """what the process had for this game at its last run, if its log is there"""
    p = os.path.join(logs, title, 'log.txt')
    if os.path.exists(p):
        m = re.search(r'of the loader\'s heap of \d+ MB, (\d+) MB given back to the kernel', open(p, encoding='utf-8', errors='replace').read())
        if m: return int(m.group(1)), True
    return default, False


# ---------------------------------------------------------------- a table of heaps
def plan_heaps(g, plan, tables, a):
    # (the table the loader takes, runtime/game.c: this console's before another's, the product's before a development one's)
    name = sorted(tables, key=lambda p: (-(2 * ('Ounce' in os.path.basename(p)) + ('Product' in os.path.basename(p))), p))[0]
    if len(tables) > 1: plan.say('tables of heaps: %s; the loader takes %s' % (', '.join(sorted(os.path.basename(t) for t in tables)), os.path.basename(name)))
    rel = name[len('romfs/'):]
    dicts = zs.dictionaries(g.read('romfs/Pack/ZsDic.pack.zs')) if 'romfs/Pack/ZsDic.pack.zs' in g.paths else {}
    original = zs.unpack(g.read(name), dicts)
    orig = heapdef.table(original)
    recipe = RECIPES.get(g.title, {})
    if a.no_emulator and not recipe.get('words'):
        # Table-only profiles need the build ID, not the ZBIC-compressed segments.
        header = g.read('exefs/main')[:0x60]
        if len(header) != 0x60 or header[:4] != b'NSO0': raise ValueError('not an NSO')
        build = header[0x40:0x60].hex().upper()
        build = re.sub(r'(00)+$', '', build) or build
        image_path = None
    else:
        image, build, text, image_path = g.main()
    if recipe.get('build') and recipe['build'] != build:
        plan.say('what the console measured is of build %s, this is %s: left out, the game is done by the rule alone' % (recipe['build'][:8], build[:8]))
        recipe = {}
    free, measured = free_measured(a.logs, g.title, a.free)
    emu = emulated(image_path, [], not a.no_emulator)
    kind, figure = emu['rule'] if emu else ('unknown', 0)
    vam = (orig.get('VirtualAddressMemory', (0, ''))[0] or 0) >> 10
    fixed = lambda t: sum(kb for kb, parent in t.values() if not parent and kb and kb > 0) >> 10
    plan.kind = 'a table of heaps (%s, %d heaps)' % (os.path.basename(name), len(orig))
    plan.say('its own start-up code, in the emulator: %s' % (
        'told of N MB it takes a heap of N less %d MB' % figure if kind == 'less' and figure else 'its heap is all it is told of' if kind == 'less'
        else 'a heap of %d MB whatever it is told' % figure if kind == 'fixed' else 'it sets no heap there' if kind == 'none'
        else 'not asked (python3 with unicorn is needed)' if kind == 'unknown' else 'no rule seen: %s' % figure))
    plan.say('the process has %d MB for it here (%s); its table: %d MB of heaps of their own%s' % (
        free, 'its last log' if measured else 'the figure given', fixed(orig), ', %d MB kept apart' % vam if vam else ''))
    sizes, told, less = None, None, figure if kind == 'less' else None
    if 'table' in recipe:
        sizes, told = dict(recipe['table']['sizes']), recipe['table'].get('told')
        plan.say('the table the console measured for it (RECIPES): %s%s' % (', '.join('%s %d > %d MB' % (n, orig[n][0] >> 10, kb >> 10) for n, kb in sizes.items()),
                                                                               '; told of %d MB' % told if told else ''))
    elif kind == 'less' and figure and vam:
        # as on its console: the figure it leaves outside its heap stays whole, and the heap is what is left
        heap = (free - SDK_MB - figure) & ~1
        cut = (CONSOLE_MB - figure) - heap
        if cut > 0:
            textures = sorted((n for n in orig if 'TextureHeap' in n and (orig[n][0] or 0) > 0 and 'Develop' not in n and 'Work' not in n), key=lambda n: -orig[n][0])
            if not textures:
                plan.unknown.append('no heap of textures in its table to take %d MB from: run it once, the loader measures its heaps' % cut)
                return
            tex = textures[0]
            can = (orig[tex][0] >> 10) - max(512, (orig[tex][0] >> 10) // 4)
            if cut > can:   # (the textures alone can't give it all: the rest comes off what is left beside the heap)
                if can <= 0 or free - SDK_MB - (heap + cut - can) < 512:
                    plan.unknown.append('its heap of textures (%d MB) can\'t give the %d MB its heap is smaller by here, and too little would be left beside the heap: '
                                        'run it once, the loader measures its heaps' % (orig[tex][0] >> 10, cut))
                    return
                heap = (heap + cut - can + 1) & ~1
                plan.say('its heap of textures can give %d of the %d MB: %d MB are left beside its heap, not its console\'s %d' % (can, cut, free - SDK_MB - heap, figure))
                cut = (CONSOLE_MB - figure) - heap
            sizes, up = {tex: orig[tex][0] - cut * 1024}, orig[tex][1]
            while up:
                sizes[up] = orig[up][0] - cut * 1024
                up = orig[up][1]
            told = heap + figure
            plan.say('by the rule: a heap of %d MB (%d on its console), %d MB beside it; %s; told of %d MB' % (
                heap, CONSOLE_MB - figure, free - SDK_MB - heap, ', '.join('%s %d > %d MB' % (n, orig[n][0] >> 10, kb >> 10) for n, kb in sizes.items()), told))
        else:
            plan.say('its heap fits as it is')
    elif kind == 'less':
        plan.unknown.append('its heap is all it is told of and its table has no rule known here: run it once, the loader writes what each heap takes (heaps.txt)')
    else:
        plan.unknown.append('how it sizes its heap is not known: run it once and read the loader\'s log')
    if sizes:
        table = heapdef.with_sizes(original, sizes)
        plan.files['mods/' + rel] = heapdef.packed(table)
        if told:
            plan.files['told'] = b'%d' % told
            plan.heap = (told & ~1) - (less or 0) if less is not None else None
        else:
            plan.heap = ((free - SDK_MB) & ~1) - (less or 0) if less is not None else None     # (what the loader tells by itself: all there is less 64 MB)
        if less and vam and less < vam: plan.files['heap-less'] = b'%d' % less   # (the loader tells by this figure, not by the table's)
        now = heapdef.table(table)
        plan.checks.append(('table', rel, original, sizes))
        if recipe.get('table', {}).get('all_tables'):
            for path in sorted(tables):
                if path == name: continue
                other = path[len('romfs/'):]
                source = zs.unpack(g.read(path), dicts)
                plan.files['mods/' + other] = heapdef.packed(heapdef.with_sizes(source, sizes))
                plan.checks.append(('table', other, source, sizes))
        if plan.heap is not None:
            plan.checks.append(('heap', told, less, free, fixed(now)))
        if 'trial' in recipe and told:
            t = recipe['trial']
            next_table = heapdef.packed(heapdef.with_sizes(table, t['sizes']))
            was = plan.files['mods/' + rel]
            took = told - t['told']
            text = 'nx2-flow fit 1\ntable %s\ntold %d\nzs %d %x\nover 1 %d %x\ntold-was %d 3\nlooks %d seconds %d\ntook %d of %d\nshort 0 apart 0\n' % (
                os.path.basename(rel), t['told'], len(next_table), fnv(next_table), len(was), fnv(was), told, t['looks'], t['looks'], took, took)
            text += '# %s\n' % t['note'] + ''.join('# %s: %d KB -> %d KB\n' % (n, now[n][0], t['sizes'][n]) for n in sorted(t['sizes']))
            plan.files['fit-next.zs'], plan.files['fit-next.txt'] = next_table, text.encode()
            # (the table in place has held: only then does the loader take the next one, and keep this one as the way back)
            b = recipe.get('before')
            state = 'nx2-flow fit state 1\nstatus held\napplied 1\nlooks %d\ntries 1\ntold-before %d\ntable-before %d\nput %d %x %d\ntable %s\n' % (
                t['was_looks'], b['told'] if b else told, 1 if b else 0, len(was), fnv(was), told, os.path.basename(rel))
            plan.files['fit-state.txt'] = state.encode()
            if b: plan.files['fit-before.zs'] = heapdef.packed(heapdef.with_sizes(original, b['sizes']))
            plan.say('a table to try next, with its way back (the loader takes it at the next start and puts this one back if the game ends at its start): %s; told of %d MB' % (
                ', '.join('%s %d > %d MB' % (n, now[n][0] >> 10, kb >> 10) for n, kb in t['sizes'].items()), t['told']))
            plan.checks.append(('trial', rel, less, free, t, recipe.get('deep')))
    if recipe.get('words'):
        hunks = []
        for at, old, new, what in recipe['words']:
            word = struct.unpack_from('<I', image, at)[0]
            if word != old:
                plan.unknown.append('main+%x is %08x, not the %08x the change was made for: no change to its code' % (at, word, old))
                hunks = None
                break
            hunks.append((at, struct.pack('<I', new)))
            plan.say('main+%-7x %08x -> %08x   %s' % (at, old, new, what))
        if hunks:
            patch = ips.build(hunks)
            words = [(at, old, new) for at, old, new, what in recipe['words']]
            if recipe.get('deep') == 'oot':
                import oot_market
                patch, extra = oot_market.extend(image, patch)
                words.extend(extra)
                plan.say('reserve 256 MiB for concurrent loads and log failed actor names')
            plan.files['exefs_patches/%s.ips' % build] = patch
            plan.trial_patches = not recipe.get('proven')
            plan.checks.append(('ips', 'exefs_patches', words))
    for n, body in recipe.get('files', {}).items(): plan.files[n] = body
    if recipe.get('mods_tree'):
        if not os.path.isdir(recipe['mods_tree']): raise SystemExit('the folder of files for mods/ is not there: %s (%s)' % (recipe['mods_tree'], recipe.get('mods_tree_how', '')))
        plan.trees.append((recipe['mods_tree'], 'mods'))
        plan.say('mods/ gets the files of %s as they are (%s)' % (recipe['mods_tree'], recipe.get('mods_tree_how', '')))


# ---------------------------------------------------------------- words of the code and nothing else
def plan_words(g, plan, recipe):
    """a game with no table of heaps whose memory is cut by words of its program (RECIPES: build, words, files)"""
    image, build, text, image_path = g.main()
    if recipe['build'] != build:
        plan.unknown.append('what the console measured is of build %s, this is %s: nothing is made' % (recipe['build'][:8], build[:8]))
        return
    wrong = [at for at, old, new, what in recipe['words'] if struct.unpack_from('<I', image, at)[0] != old]
    if wrong:
        plan.unknown.append('%d words are not those the change was made for (the first at main+%x): nothing is made' % (len(wrong), wrong[0]))
        return
    for at, old, new, what in recipe['words']: plan.say('main+%-7x %08x -> %08x   %s' % (at, old, new, what))
    plan.files['exefs_patches/%s.ips' % build] = ips.build([(at, struct.pack('<I', new)) for at, old, new, what in recipe['words']])
    plan.trial_patches = not recipe.get('proven')
    plan.checks.append(('ips', 'exefs_patches', [(at, old, new) for at, old, new, what in recipe['words']]))
    for n, body in recipe.get('files', {}).items(): plan.files[n] = body


# ---------------------------------------------------------------- Unity, its sound and its movies
FMOD_DEFAULT = struct.pack('<4I', 0x528004A8, 0xB9000008, 0x2A1F03E0, 0xD65F03C0)   # mov w8, #0x25; str w8, [x0]; mov w0, wzr; ret


# The start-up function of FMOD's output for a Switch game's SDK ("FMOD NX Output"), by its first words: ldr w8, [x5]; mov w9, #4;
# mov x2, x6; mov x19, x0; mov x1, x3. x5 is the address of the engine's own sample format (System::init passes it so, for an output to
# say what it plays). This output opens the console's AudioOut for 16-bit samples and sizes its buffers for them, but only keeps the
# format it is given (in a field nothing reads) and never says its own: Unity leaves the engine's default in place, 32-bit float, and the
# mixer then writes float samples, twice the bytes, into buffers played as 16-bit: noise (a console, 2026-12-10). The change: the
# output says 16-bit (2) through that address, with the two instructions that kept the value.
FMOD_NX_INIT = struct.pack('<5I', 0xB94000A8, 0x52800089, 0xAA0603E2, 0xAA0003F3, 0xAA0303E1)


def fmod_nx_format(code):
    """-> [(offset, old word, new word)] x 2, or None if the function isn't there just once in the shape expected"""
    hits = [m.start() for m in re.finditer(re.escape(FMOD_NX_INIT), code) if m.start() % 4 == 0]
    if len(hits) != 1: return None
    at = hits[0]
    w = struct.unpack_from('<16I', code, at)
    keeps = [k for k in range(5, 16) if w[k] & 0xFFC003FF == 0xB9000008]          # str w8, [x0, #imm]
    ends = [k for k in range(5, 16) if w[k] & 0xFC000000 == 0x94000000]           # bl
    touched = [k for k in range(1, 16) if w[k] & 0x1F == 5 and w[k] & 0x7F200000 in (0x2A000000, 0x11000000, 0x52800000)]   # (x5 written: not expected)
    if len(keeps) != 1 or not ends or keeps[0] > ends[0] or touched: return None
    return [(at, w[0], movz(8, 2)), (at + keeps[0] * 4, w[keeps[0]], 0xB90000A8)]   # mov w8, #2 ... str w8, [x5]


def adrp_page(word, at):
    if word & 0x9F000000 != 0x90000000: return None
    imm = (word >> 5 & 0x7FFFF) << 2 | word >> 29 & 3
    if imm & 1 << 20: imm -= 1 << 21
    return (at & ~0xFFF) + (imm << 12), word & 31


def video_clock(code):
    """The function that gives a movie its clock by the mode asked (0: the sound clock, 1: game time, 2: unscaled game time), found by
    its shape: cmp w1, #2; b.eq; cmp w1, #1; b.eq; cbnz w1; then for each mode a clock's address in x1 and a tail call. Mode 0's two
    instructions that load the address are made mode 2's. -> [(offset, old word, new word)], or None if it isn't there just once."""
    w = struct.unpack_from('<%dI' % (len(code) // 4), code)
    found = []
    for i in range(len(w) - 40):
        if w[i] != 0x7100083F or w[i + 2] != 0x7100043F: continue                       # cmp w1, #2 ... cmp w1, #1
        if w[i + 1] & 0xFF00001F != 0x54000000 or w[i + 3] & 0xFF00001F != 0x54000000: continue    # b.eq, b.eq
        if w[i + 4] & 0xFF00001F != 0x35000001: continue                                  # cbnz w1
        two = i + 1 + ((w[i + 1] >> 5 & 0x7FFFF) ^ 0x40000) - 0x40000
        one = i + 3 + ((w[i + 3] >> 5 & 0x7FFFF) ^ 0x40000) - 0x40000
        if not (i < two < i + 40 and i < one < i + 60): continue
        def load(start, kind):
            """(index of the adrp x1, index of what follows it on x1) in the next instructions"""
            for k in range(start, start + 8):
                p = adrp_page(w[k], k * 4)
                if not p or p[1] != 1: continue
                for j in range(k + 1, k + 4):
                    if kind == 'add' and w[j] & 0xFFC003FF == 0x91000021: return k, j      # add x1, x1, #imm
                    if kind == 'ldr' and w[j] & 0xFFC003FF == 0xF9400021: return k, j      # ldr x1, [x1, #imm]
            return None
        zero, m1, m2 = load(i + 5, 'add'), load(one, 'add'), load(two, 'ldr')
        if not (zero and m1 and m2) or zero[1] != zero[0] + 1: continue
        if adrp_page(w[zero[0]], zero[0] * 4)[0] != adrp_page(w[m1[0]], m1[0] * 4)[0]: continue      # (the two clocks are neighbours)
        if (w[zero[1]] >> 10 & 0xFFF) - (w[m1[1]] >> 10 & 0xFFF) != 8: continue
        if zero[0] * 4 >> 12 != m2[0] * 4 >> 12: continue                                   # (the same page: the adrp can be copied as it is)
        found.append([(zero[0] * 4, w[zero[0]], w[m2[0]]), (zero[1] * 4, w[zero[1]], w[m2[1]])])
    return found[0] if len(found) == 1 else None


def plan_unity(g, plan, a):
    image, build, text, image_path = g.main()
    code = image[:text]
    plan.kind = 'Unity'
    hits = [m.start() for m in re.finditer(re.escape(FMOD_DEFAULT), code) if m.start() % 4 == 0]
    sound = len(hits) == 1 and b'FMOD NX Output' in image and b'FMOD Ounce Output' in image
    clock = video_clock(code)
    if sound:
        at = hits[0]
        words = [(at, movz(8, 0x25), movz(8, 0x24))]
        plan.say('main+%-7x %08x -> %08x   its sound output: the kind a Switch game\'s SDK calls make ("FMOD NX Output"), not the one that lists devices '
                 'through a service this process isn\'t given' % words[0])
        fmt = fmod_nx_format(code)
        if fmt:
            words += fmt
            for w in fmt: plan.say('main+%-7x %08x -> %08x   that output says what it plays, 16-bit samples: the engine\'s mixer wrote 32-bit float into its 16-bit buffers' % w)
        else: plan.unknown.append('the start-up function of the "FMOD NX Output" was not found in the shape expected: the mixer\'s sample format is left as it is (noise, if it is float)')
        plan.files['exefs_patches/audio-nx-output/%s.ips' % build] = ips.build(sorted((o, struct.pack('<I', new)) for o, old, new in words))
        plan.checks.append(('ips', 'exefs_patches/audio-nx-output', words))
    else:
        plan.unknown.append('the function that names its sound output was not found as expected (%d places): its sound is left as it is' % len(hits))
    if clock:
        body = ips.build([(at, struct.pack('<I', new)) for at, old, new in clock])
        # with the sound's change, and alone as what is fallen back to if the game ends at its start with the sound's
        plan.files['exefs_patches/video-unscaled-clock/%s.ips' % build] = body
        plan.files['exefs_patches-fallback/video-unscaled-clock/%s.ips' % build] = body
        for at, old, new in clock:
            plan.say('main+%-7x %08x -> %08x   a movie timed by the sound clock is timed by the unscaled game time (the engine\'s own third mode)' % (at, old, new))
        plan.checks.append(('ips', 'exefs_patches/video-unscaled-clock', clock))
        plan.checks.append(('ips', 'exefs_patches-fallback/video-unscaled-clock', clock))
    else:
        plan.unknown.append('the function that gives a movie its clock was not found by its shape: movies are left as they are')
    plan.trial_patches = bool(sound or clock) and not RECIPES.get(g.title, {}).get('proven')


# ---------------------------------------------------------------- bezel
def plan_bezel(g, plan, a):
    image, build, text, image_path = g.main()
    code = image[:text]
    plan.kind = 'bezel'
    hits = [m.start() for m in re.finditer(re.escape(nx2fit.BEZEL_MODES), code) if m.start() % 4 == 0]
    if len(hits) != 1:
        plan.unknown.append('the table of its modes\' sizes was not found as expected (%d places): no change to its code' % len(hits))
        return
    records = [(hits[0], nx2fit.BEZEL_MODES[16:24])]
    sizes, notes = nx2fit.bezel_sizes(code)
    for at, word, what in sizes: records.append((at, struct.pack('<I', word)))
    for n in notes: plan.unknown.append(n)
    plan.files['exefs_patches/%s.ips' % build] = ips.build(sorted(records))
    plan.say('%d words of its code: what it draws into is made for 1920 by 1080 in place of 3840 by 2160, its shadow maps 1024' % (len(sizes) + 2))
    modes = struct.unpack('<6I', nx2fit.BEZEL_MODES)        # (the larger mode's answer, two words, made the smaller one's)
    words = [(hits[0], modes[0], modes[4]), (hits[0] + 4, modes[1], modes[5])]
    words += [(at, struct.unpack_from('<I', code, at)[0], word) for at, word, what in sizes]
    plan.checks.append(('ips', 'exefs_patches', words))
    plan.trial_patches = not RECIPES.get(g.title, {}).get('proven')


# ---------------------------------------------------------------- the card folder
OURS = ('told', 'heap-less', 'fit-next.zs', 'fit-next.txt', 'fit-state.txt', 'fit-before.zs', 'patch-trial', 'allocs', 'opens', 'heapsay', 'nowait', 'heapsoften', 'nowatch')   # (files of a folder this script puts or takes away)


def keep(folder, paths):
    """what is about to be written over or taken away is copied to kept/<title>/<time>/ first"""
    there = [p for p in paths if os.path.exists(p)]
    if not there: return None
    to = os.path.join(HERE, 'kept', os.path.basename(folder), time.strftime('%Y%m%d-%H%M%S'))
    for p in there:
        dest = os.path.join(to, os.path.relpath(p, folder))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(p, dest)
    return to


def write(plan, folder, dry):
    """-> (written, taken away, the same already)"""
    if plan.trial_patches: plan.files['patch-trial'] = b'0\n'
    want = dict((os.path.join(folder, *rel.split('/')), body) for rel, body in plan.files.items())
    gone = []
    for sub in ('exefs_patches', 'exefs_patches-fallback'):          # (a patch of an earlier run that is no longer made must not stay)
        for root, _, names in os.walk(os.path.join(folder, sub)):
            gone += [os.path.join(root, n) for n in names if os.path.join(root, n) not in want]
    if plan.files:                                                    # (a game nothing is made for is left as it is)
        gone += [os.path.join(folder, n) for n in OURS if os.path.exists(os.path.join(folder, n)) and os.path.join(folder, n) not in want]
    new = [p for p, body in want.items() if not os.path.exists(p) or open(p, 'rb').read() != body]
    same = len(want) - len(new)
    if dry: return new, gone, same
    kept = keep(folder, new + gone)
    for p in gone:
        os.remove(p)
        try: os.removedirs(os.path.dirname(p))
        except OSError: pass
    for p in new:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(want[p])
    if kept: plan.say('what was there before is in %s' % kept)
    return new, gone, same


def sync_trees(plan, folder, dry):
    """the files of plan.trees put under the game's folder (hard links: they are large and never written to); what an earlier
    run's trees put there and this run's don't have is taken away (their list is <folder>/mods-tree.txt). -> (put, taken away, same)"""
    import shutil
    listing = os.path.join(folder, 'mods-tree.txt')
    before = set(open(listing, encoding='utf-8').read().split('\n')) - {''} if os.path.exists(listing) else set()
    want = {}
    for src, under in plan.trees:
        for root, _, names in os.walk(src):
            for n in names:
                rel = under + '/' + os.path.relpath(os.path.join(root, n), src).replace(os.sep, '/')
                if rel in plan.files: raise SystemExit('%s is both a file made here and one of %s' % (rel, src))
                want[rel] = os.path.join(root, n)
    put, same = [], 0
    for rel, src in sorted(want.items()):
        dst = os.path.join(folder, *rel.split('/'))
        if os.path.exists(dst) and (os.path.samefile(dst, src) or (os.path.getsize(dst) == os.path.getsize(src) and open(dst, 'rb').read() == open(src, 'rb').read())):
            same += 1
        else:
            put.append((src, dst))
    gone = [os.path.join(folder, *rel.split('/')) for rel in sorted(before - set(want))]
    gone = [p for p in gone if os.path.exists(p)]
    if dry: return len(put), len(gone), same
    for p in gone:
        os.remove(p)
        try: os.removedirs(os.path.dirname(p))
        except OSError: pass
    for src, dst in put:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.exists(dst): os.remove(dst)
        try: os.link(src, dst)
        except OSError: shutil.copy2(src, dst)
    if want: open(listing, 'w', encoding='utf-8').write('\n'.join(sorted(want)) + '\n')
    elif os.path.exists(listing): os.remove(listing)
    return len(put), len(gone), same


# ---------------------------------------------------------------- what was written, read back
def ips_hunks(d):
    """a patch file read here, not by the code that wrote it: [(memory offset, bytes)]"""
    big = d[:5] == b'IPS32'
    assert big or d[:5] == b'PATCH', 'not a patch file'
    n, at, out = 4 if big else 3, 5, []
    while d[at:at + n] != (b'EEOF' if big else b'EOF'):
        off, size = int.from_bytes(d[at:at + n], 'big'), int.from_bytes(d[at + n:at + n + 2], 'big')
        assert size, 'a run-length record: not written here'
        out.append((off - 0x100, d[at + n + 2:at + n + 2 + size]))
        at += n + 2 + size
    assert at + n == len(d), 'bytes after its end'
    return out


def loader_reads(sub, build, image_path, text, work):
    """the loader's own reader of patch files (runtime/ips.h, built for this machine) given the folder: the words it changed, or None"""
    prog = os.path.join(work, 'ipstest')
    try:
        if not os.path.exists(prog):
            os.makedirs(work, exist_ok=True)
            r = subprocess.run(['gcc', '-O1', '-w', '-I' + os.path.join(TOP, 'nx2-flow', 'loader', 'runtime'), '-o', prog, os.path.join(HERE, 'emu', 'ipstest.c')], capture_output=True)
            if r.returncode: return None
        out = os.path.join(work, 'patched.img')
        r = subprocess.run([prog, sub, build.ljust(64, '0'), image_path, '%x' % text, out], capture_output=True, text=True)
        if r.returncode: return None
        a, b = open(image_path, 'rb').read(), open(out, 'rb').read()
        os.remove(out)
        if len(a) != len(b): return None
        changed, step = [], 1 << 20
        for lo in range(0, len(a), step):
            if a[lo:lo + step] != b[lo:lo + step]:
                changed += [lo + k for k in range(0, min(step, len(a) - lo), 4) if a[lo + k:lo + k + 4] != b[lo + k:lo + k + 4]]
        return changed
    except Exception:
        return None


def loader_start(folder, rel, work):
    """-> (what the loader's fit.c says at a start over a copy of the folder, the table in the copy's mods folder after it), or (None, None)"""
    runtime = os.path.join(TOP, 'nx2-flow', 'loader', 'runtime')
    emu = os.path.join(HERE, 'emu')
    os.makedirs(work, exist_ok=True)
    prog = os.path.join(work, 'fittest')
    built = subprocess.run(['gcc', '-O1', '-g', '-w', '-DNX2_LOADER', '-I' + os.path.join(emu, 'stubs'), '-I' + emu, '-I' + runtime, '-o', prog,
                            os.path.join(emu, 'fittest.c'), os.path.join(runtime, 'fit.c')], capture_output=True)
    if built.returncode: return None, None
    copy = os.path.join(work, 'start-' + os.path.basename(folder))
    shutil.rmtree(copy, ignore_errors=True)
    shutil.copytree(folder, copy, ignore=shutil.ignore_patterns('save', 'saves'))
    run = subprocess.run([prog, 'start', os.path.join(copy, 'mods')], capture_output=True, env=dict(os.environ, NX2_FOLDER=copy), cwd=work, timeout=60)
    try: after = open(os.path.join(copy, 'mods', *rel.split('/')), 'rb').read()
    except OSError: after = None
    shutil.rmtree(copy, ignore_errors=True)
    return (run.stdout + run.stderr).decode('utf-8', 'replace'), after


def check(g, plan, folder, a, work):
    """-> (lines of what holds, lines of what doesn't)"""
    good, bad = [], []
    os.makedirs(work, exist_ok=True)
    if any(c[0] != 'table' for c in plan.checks):
        image, build, text, image_path = g.main()
    for c in plan.checks:
        if c[0] == 'ips':
            _, sub, words = c
            # (the loader changes a program's data too: a word there is checked against the whole image, not the code alone)
            end = text if all(at < text for at, old, new in words) else len(image)
            path = os.path.join(folder, *sub.split('/'), build + '.ips')
            hunks = ips_hunks(open(path, 'rb').read())
            got = {}
            for at, body in hunks:
                for k in range(0, len(body), 4): got[at + k] = struct.unpack_from('<I', body, k)[0]
            want = dict((at, new) for at, old, new in words if old != new)
            wrong = [at for at, old, new in words if struct.unpack_from('<I', image, at)[0] != old or at + 4 > end or at % 4]
            if got != want or wrong: bad.append('%s: the file\'s words are not those meant (%d of %d, %d not as the game has them)' % (sub, len(got), len(want), len(wrong)))
            else:
                changed = loader_reads(os.path.join(folder, *sub.split('/')), build, image_path, end, work)
                if changed is None: good.append('%s: %d words, each where the game has the word expected (the loader\'s own reader was not run: no gcc)' % (sub, len(want)))
                elif sorted(changed) != sorted(want): bad.append('%s: the loader\'s reader changes %d words, not the %d meant' % (sub, len(changed), len(want)))
                else: good.append('%s: %d words, each where the game has the word expected; the loader\'s own reader changes exactly those' % (sub, len(want)))
        elif c[0] == 'table':
            _, rel, original, sizes = c
            back = zs.unpack(open(os.path.join(folder, 'mods', *rel.split('/')), 'rb').read())
            orig, now = heapdef.table(original), heapdef.table(back)
            want = dict((n, ((sizes[n], v[1]) if n in sizes else v)) for n, v in orig.items())
            if dict(now) != want or len(back) != len(original): bad.append('the table written is not the game\'s with the sizes meant')
            else: good.append('the table: the game\'s own with %d sizes changed, nothing else' % len(sizes))
        elif c[0] == 'heap':
            _, told, less, free, fixed = c
            tell = told if told else (free - SDK_MB) & ~1
            emu = emulated(image_path, [tell], not a.no_emulator)
            heap = emu['asked'][str(tell)] // MB if emu and emu['asked'].get(str(tell)) else None
            if heap is None: good.append('told of %d MB (the heap it asks for then was not asked of its code: no emulator)' % tell)
            elif heap + SDK_MB > free: bad.append('told of %d MB its start-up code asks for a heap of %d MB: more than the %d MB there are' % (tell, heap, free))
            elif fixed > heap: bad.append('its table has %d MB of heaps of their own, its heap is %d MB' % (fixed, heap))
            else: good.append('told of %d MB its own start-up code asks for a heap of %d MB: the process has %d MB, %d MB stay beside the heap; the table\'s own heaps take %d MB of it' % (
                tell, heap, free, free - heap, fixed))
        elif c[0] == 'trial':
            _, rel, less, free, t, deep = c
            note = dict(l.split(' ', 1) for l in open(os.path.join(folder, 'fit-next.txt'), encoding='utf-8').read().split('\n') if ' ' in l and not l.startswith('#'))
            nxt, was = open(os.path.join(folder, 'fit-next.zs'), 'rb').read(), open(os.path.join(folder, 'mods', *rel.split('/')), 'rb').read()
            state = open(os.path.join(folder, 'fit-state.txt')).read()
            told_now = int(open(os.path.join(folder, 'told')).read())
            ok = (note['zs'] == '%d %x' % (len(nxt), fnv(nxt)) and note['over'] == '1 %d %x' % (len(was), fnv(was)) and note['told-was'] == '%d 3' % told_now
                  and 'status held' in state and 'put %d %x %d' % (len(was), fnv(was), told_now) in state)
            if not ok: bad.append('the table to try next is not one the loader would take (its sums or the figure told don\'t match what is in place)')
            else: good.append('the table to try next: its sums and the figure told match what is in place')
            # ... and the loader's own code (fit.c, the file itself, built for the PC) run over a copy of the folder, as a start does:
            # it has to put the table in place. (2026-12-10: a table with the figure told unchanged passed the lines above and was
            # refused on the console by a rule of fit.c they didn't know.)
            said, after = loader_start(folder, rel, work)
            if said is None: bad.append('the loader\'s own start code could not be built or run on the PC (gcc, nx2-flow/loader/runtime/fit.c): the trial is unchecked')
            elif 'is put in place' not in said or after != nxt:
                bad.append('the loader\'s own start code does NOT take the table to try next: it says: %s' % (said.strip().split('\n')[0][:200] or 'nothing'))
            else: good.append('the loader\'s own start code (fit.c, run on the PC over a copy of the folder) puts the table to try next in place')
            if less is not None:
                heap = (t['told'] & ~1) - less
                fixed = sum(kb for kb, parent in heapdef.table(zs.unpack(nxt)).values() if not parent and kb and kb > 0) >> 10
                if heap + SDK_MB > free or fixed > heap: bad.append('with the table to try next the heap would be %d MB for %d MB of heaps (the process has %d)' % (heap, fixed, free))
                else: good.append('with it: a heap of %d MB, %d MB beside it; the table\'s own heaps take %d MB' % (heap, free - heap, fixed))
            if deep == 'oot' and not a.no_emulator:
                order = os.path.join(TOP, 'oot-heapdef', 'module-order.json')
                table_path = os.path.join(work, 'next.byml')
                open(table_path, 'wb').write(zs.unpack(nxt))
                r = subprocess.run([sys.executable, os.path.join(HERE, 'emu', 'closedloop.py'), 'make', image_path, table_path, order, str(t['told']), os.path.join(work, 'loop'), '1'],
                                   capture_output=True, text=True)
                shutil.rmtree(os.path.join(work, 'loop'), ignore_errors=True)
                m = re.search(r'(\d+) heaps made', r.stdout)
                if r.returncode or 'NOT MADE' in r.stdout or not m: bad.append('the game\'s own heap code, in the emulator, does not make every heap with the table to try next: %s' % r.stdout.strip()[-300:])
                else: good.append('the game\'s own heap code, in the emulator, makes all %s heaps with it' % m.group(1))
    return good, bad


def main():
    ap = argparse.ArgumentParser(description='every game in games/ made ready for the card, and what was made checked')
    ap.add_argument('nups', nargs='*')
    ap.add_argument('--games', default=os.path.join(TOP, 'games')); ap.add_argument('--sd', default=os.path.join(TOP, 'sd'))
    ap.add_argument('--logs', default=os.path.join(TOP, 'logs', 'nx2-flow'), help='the game folders copied back from the card, if any')
    ap.add_argument('--free', type=int, default=FREE_MB, help='MB the process has for a game (a game\'s own last log says it, if it is in --logs)')
    ap.add_argument('--dry', action='store_true', help='say what would be written, write nothing')
    ap.add_argument('--no-emulator', action='store_true', help='without python3\'s unicorn: a game\'s start-up code is not asked')
    a = ap.parse_args()
    nups = a.nups or sorted(glob.glob(os.path.join(a.games, '*.nup')))
    if not nups: raise SystemExit('no .nup in %s' % a.games)
    cache = os.path.join(HERE, 'cache')
    work = os.path.join(cache, 'work')
    lines, failed = [], 0
    for path in nups:
        g = Game(path, cache)
        folder = os.path.join(os.path.abspath(a.sd), 'nx2-flow', g.title)
        plan = Plan()
        print('\n%s\n  game %s, %d files; its folder: %s' % (os.path.basename(path), g.title, len(g.paths), folder))
        tables = [p for p in g.paths if p.startswith('romfs/System/HeapSize/') and p.endswith('.HeapDef.byml.zs')]
        if tables: plan_heaps(g, plan, tables, a)
        elif RECIPES.get(g.title, {}).get('words'):
            plan.kind = 'words of its code'
            plan_words(g, plan, RECIPES[g.title])
        elif 'romfs/boot.nbinit' in g.paths and b'bezel' in g.read('romfs/boot.nbinit'): plan_bezel(g, plan, a)
        elif any(p.startswith('romfs/Data/') for p in g.paths) and b'UnityPlayer' in g.main()[0] or b'FMOD Ounce Output' in g.main()[0]: plan_unity(g, plan, a)
        if not tables and not plan.files and RECIPES.get(g.title, {}).get('files') and not RECIPES[g.title].get('build'):
            plan.kind = 'switches only'
            for n, body in RECIPES[g.title]['files'].items(): plan.files[n] = body
        print('  %s' % plan.kind)
        for s in plan.said: print('  ' + s)
        new, gone, same = write(plan, folder, a.dry)
        for p in new: print('  %s: %s (%d bytes)' % ('would write' if a.dry else 'written', os.path.relpath(p, folder), len(plan.files[os.path.relpath(p, folder).replace(os.sep, '/')])))
        for p in gone: print('  %s: %s' % ('would take away' if a.dry else 'taken away', os.path.relpath(p, folder)))
        if same and not new and not gone: print('  all %d files are there already, the same' % same)
        t_put, t_gone, t_same = sync_trees(plan, folder, a.dry)
        if t_put or t_gone or t_same:
            print('  whole folders: %d files %s, %d %s, %d there already' % (t_put, 'to put' if a.dry else 'put', t_gone, 'to take away' if a.dry else 'taken away', t_same))
        good, bad = ([], []) if a.dry and new else check(g, plan, folder, a, os.path.join(work, g.title))
        for s in good: print('  checked: ' + s)
        for s in bad: print('  WRONG: ' + s)
        for s in plan.unknown: print('  NOT DONE: ' + s)
        failed += len(bad)
        state = 'WRONG (see above)' if bad else 'nothing made' if not plan.files else 'ready' + (', %d things not done' % len(plan.unknown) if plan.unknown else '')
        lines.append('%s  %-9s %-28s %s' % (g.title, plan.kind.split(' (')[0][:9], state, os.path.basename(path)[:60]))
    # (the Switch 2's code for Switch games, for a game whose folder has "compat": made on the PC from the console's own memory,
    # cache/compat/card, never in git; one copy on the card for all such games)
    made = os.path.join(cache, 'compat', 'card')
    if os.path.isdir(made):
        dest = os.path.join(os.path.abspath(a.sd), 'nx2-flow', 'compat')
        for n in sorted(os.listdir(made)):
            if not n.endswith('.nso.zst'): continue
            src, dst = os.path.join(made, n), os.path.join(dest, n)
            if os.path.exists(dst) and open(dst, 'rb').read() == open(src, 'rb').read():
                continue
            if not a.dry:
                os.makedirs(dest, exist_ok=True)
                shutil.copy2(src, dst)
            print('%s: nx2-flow/compat/%s (%d bytes)' % ('would write' if a.dry else 'written', n, os.path.getsize(src)))
    print('\n' + '\n'.join(lines))
    print('\nThe checks say that the files are what was meant and that the loader will take them. They don\'t say that a game then has enough memory '
          'for every place in it: only a run on the console does.')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
