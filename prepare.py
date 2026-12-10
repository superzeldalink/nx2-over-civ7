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
TOP = os.path.dirname(HERE)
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
        # the table that ran on the console (2026-12-10 08:18: boots, loads a save, then black: one file of 19.8 MB is refused with
        # 14 MB free; 2342 MB beside the heap, all of it mapped) ...
        table=dict(told=6654, sizes={'TextureHeap': 655360, 'ゲームグラフィックス': 1192960, 'Actor': 220160, 'ActorInstanceHeap': 136192, 'Foliage': 174080}),
        # ... the one before it, which the loader takes back to (what is on the card as fit-before.zs) ...
        before=dict(told=6998, sizes={'TextureHeap': 655360, 'ゲームグラフィックス': 1463296, 'Actor': 220160, 'ActorInstanceHeap': 136192}),
        # ... and the next to try, 80 MB more beside the heap: the depth texture below made 18 MB (it was 72, all zeros with the
        # title drawn) leaves the heap it is taken from (CreateModelScene, all that ゲームグラフィックス has left) 54 MB more, which
        # had 57 MB free through the whole run: 80 MB are taken from ゲームグラフィックス, 31 MB stay free there. Table and words
        # go together.
        trial=dict(told=6574, sizes={'ゲームグラフィックス': 1111040}, looks=60, was_looks=60,
                   note='made on the PC from the run of 2026-12-10 08:18 (heaps.txt, allocs.txt, the log): the game was short of one file of 19.8 MB; '
                        'the depth texture 6144 -> 3072 (72 -> 18 MB, in exefs_patches) and 80 MB less for the models heap, which had 57 MB free'),
        # two pools whose sizes are numbers in the code (allocs.txt: who asked, how much of it was ever taken or written)
        words=[(0x2C00934, movz(0, 248 << 20), movz(0, 168 << 20), 'the foliage pool ("Foliage Scene Heap"): 248 -> 168 MB'),
               (0x344D78, movz(3, 12288), movz(3, 3072), 'a texture of 12288 by 12288 (288 MB, all zeros): its side 3072 (18 MB)'),
               (0xC30C24, movz(3, 12288), movz(3, 3072), 'the same texture made elsewhere: width'),
               (0xC30C2C, movz(4, 12288), movz(4, 3072), 'the same texture made elsewhere: height')],
        files={'allocs': b''},      # (the loader writes who takes the heaps' memory: allocs.txt)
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
        table=dict(told=6130, sizes={'SubScene': 1536000}),
        trial=dict(told=6130, sizes={'SubScene': 1638400, 'GSys': 333824, 'StationedResource': 389120},
                   looks=100, was_looks=40,
                   note='made on the PC from the run of 2026-12-10 08:33: the stage needs SubScene 1580 MB at least (emulated: its pools and a 450 MB '
                        'block); GSys 506 -> 326 and StationedResource 440 -> 380 MB (280 and 121 MB of them were never written in that run) '
                        'give the scene heap 240 MB more: 2202 MB')),
    '040057c02159a000': dict(proven=True),   # Nintendo Switch 2 Welcome Tour: its bezel patch runs on the console (2026-12-09)
    # Hollow Knight: Silksong: its two patches (FMOD's output, the movie clock) ran 90 s on the console and held (2026-12-10 08:25):
    # the console took patch-trial away, and a new one from here would only start that trial over. Take this line away when
    # a patch is added or changed for it: a new one has not run.
    '040013c00e930000': dict(proven=True),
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
    image, build, text, image_path = g.main()
    recipe = RECIPES.get(g.title, {})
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
            plan.files['exefs_patches/%s.ips' % build] = ips.build(hunks)
            plan.trial_patches = True
            plan.checks.append(('ips', 'exefs_patches', [(at, old, new) for at, old, new, what in recipe['words']]))
    for n, body in recipe.get('files', {}).items(): plan.files[n] = body


# ---------------------------------------------------------------- Unity, its sound and its movies
FMOD_DEFAULT = struct.pack('<4I', 0x528004A8, 0xB9000008, 0x2A1F03E0, 0xD65F03C0)   # mov w8, #0x25; str w8, [x0]; mov w0, wzr; ret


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
        plan.files['exefs_patches/audio-nx-output/%s.ips' % build] = ips.build([(at, struct.pack('<I', movz(8, 0x24)))])
        plan.say('main+%-7x %08x -> %08x   its sound output: the kind a Switch game\'s SDK calls make ("FMOD NX Output"), not the one that lists devices '
                 'through a service this process isn\'t given' % (at, movz(8, 0x25), movz(8, 0x24)))
        plan.checks.append(('ips', 'exefs_patches/audio-nx-output', [(at, movz(8, 0x25), movz(8, 0x24))]))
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
OURS = ('told', 'heap-less', 'fit-next.zs', 'fit-next.txt', 'fit-state.txt', 'fit-before.zs', 'patch-trial', 'allocs')   # (files of a folder this script puts or takes away)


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


def check(g, plan, folder, a, work):
    """-> (lines of what holds, lines of what doesn't)"""
    good, bad = [], []
    os.makedirs(work, exist_ok=True)
    image, build, text, image_path = g.main()
    for c in plan.checks:
        if c[0] == 'ips':
            _, sub, words = c
            path = os.path.join(folder, *sub.split('/'), build + '.ips')
            hunks = ips_hunks(open(path, 'rb').read())
            got = {}
            for at, body in hunks:
                for k in range(0, len(body), 4): got[at + k] = struct.unpack_from('<I', body, k)[0]
            want = dict((at, new) for at, old, new in words if old != new)
            wrong = [at for at, old, new in words if struct.unpack_from('<I', image, at)[0] != old or at >= text or at % 4]
            if got != want or wrong: bad.append('%s: the file\'s words are not those meant (%d of %d, %d not as the game has them)' % (sub, len(got), len(want), len(wrong)))
            else:
                changed = loader_reads(os.path.join(folder, *sub.split('/')), build, image_path, text, work)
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
            else: good.append('the table to try next: its sums and the figure told match what is in place, so the loader takes it and keeps the way back')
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
        elif 'romfs/boot.nbinit' in g.paths and b'bezel' in g.read('romfs/boot.nbinit'): plan_bezel(g, plan, a)
        elif any(p.startswith('romfs/Data/') for p in g.paths) and b'UnityPlayer' in g.main()[0] or b'FMOD Ounce Output' in g.main()[0]: plan_unity(g, plan, a)
        print('  %s' % plan.kind)
        for s in plan.said: print('  ' + s)
        new, gone, same = write(plan, folder, a.dry)
        for p in new: print('  %s: %s (%d bytes)' % ('would write' if a.dry else 'written', os.path.relpath(p, folder), len(plan.files[os.path.relpath(p, folder).replace(os.sep, '/')])))
        for p in gone: print('  %s: %s' % ('would take away' if a.dry else 'taken away', os.path.relpath(p, folder)))
        if same and not new and not gone: print('  all %d files are there already, the same' % same)
        good, bad = ([], []) if a.dry and new else check(g, plan, folder, a, os.path.join(work, g.title))
        for s in good: print('  checked: ' + s)
        for s in bad: print('  WRONG: ' + s)
        for s in plan.unknown: print('  NOT DONE: ' + s)
        failed += len(bad)
        state = 'WRONG (see above)' if bad else 'nothing made' if not plan.files else 'ready' + (', %d things not done' % len(plan.unknown) if plan.unknown else '')
        lines.append('%s  %-9s %-28s %s' % (g.title, plan.kind.split(' (')[0][:9], state, os.path.basename(path)[:60]))
    print('\n' + '\n'.join(lines))
    print('\nThe checks say that the files are what was meant and that the loader will take them. They don\'t say that a game then has enough memory '
          'for every place in it: only a run on the console does.')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
