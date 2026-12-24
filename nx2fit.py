"""nx2fit.py: what a Switch 2 game needs changed to run in the memory a program has on this console, made from its NUP.

  python3 -I nx2fit.py <game.nup> [--sd <card folder>] [--heaps <heaps.txt> ...] [--inside <name> ...] [--keep <name> ...] [--write] [--ceiling MB]

It reads the NUP (nothing of it is run), says which kind of game it is, and what it would put in the card folder; with --write
it puts it there (<card>/nx2-flow/<title>/...). Two kinds are known:

  a table of heaps (HeapDef; Nintendo EPD's engine, sead)
      The game cuts one heap into named heaps of fixed sizes from romfs/System/HeapSize/*.HeapDef.byml.zs. Without --heaps: if the
      table as shipped can't fit, a first table is made (the texture heap, which the game fills by itself to whatever size it
      has, is made smaller) so that the game starts and the loader can measure. With --heaps <the folder's heaps.txt>: every heap
      the loader measured is given what it needed and a margin (fit.py).
  bezel (boot.nbinit)
      The game makes what it draws into for 3840 by 2160 whatever the screen is. Its sizes are made 1920 by 1080 (an .ips for its
      main program): the table of its two modes, its renderer's settings (which its own code then cuts every later size to), and
      the textures it makes 3840 by 2160 by a fixed number; its shadow maps are made 1024 (--keep-shadows: not those). The movie
      stays as it is. Read from the program, not tried on a console when this was written (2026-12-09).

Anything else: nothing is known to change; the loader's log of one run (the [touch] and [nvn] lines when it runs short) says
what the game takes and who asks for it."""
import argparse, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE) if os.path.basename(HERE) == 'nx2-fit' else HERE  # the workspace: the folder above , or the tools' own folder at the root of a clone of nx2-over-civ7
sys.path.insert(0, HERE)
import extract, fit, heapdef, ips, nso, nup, zs

SLACK_MB = 201       # what the first heap has beyond the named heaps (as the table that runs has it)
OVERHEAD_MB = 560    # the host's part, the game's modules, stacks, the loader: what is in use beside the game's heap and mappings
MAPPED_MB = 1400     # what is to be left for the game's mappings beside its heap, for a first table


def files_of(toc):
    """path -> (package index, file index): a later package's file in place of an earlier one's"""
    sb, pk, dirs, files, ch = toc
    out = {}
    order = list(enumerate(pk))
    # Metroid Prime 4 Edition ships its own program before the shared data.
    if pk and pk[0]['title'] == 0x040019a01e2f2001:
        order.sort(key=lambda item: not (item[1]['kind'] == 0 and item[1]['title'] == 0x040019a01e2f2000))
    for k, p in order:
        listed = []
        nup.walk(dirs, files, ch, p['root'], '', listed)
        for path, i in listed: out[path] = (k, i)
    return out


def read(f, toc, where):
    import subprocess
    fl = toc[3][where[1]]
    f.seek(fl['at'])
    data = f.read(fl['kept'])
    if fl['codec'] == 1: data = subprocess.run(['zstd', '-d', '-c'], input=data, capture_output=True, check=True).stdout
    elif fl['codec'] != 0: raise SystemExit('a file packed in a way not read here (codec %d)' % fl['codec'])
    return data


def keep(folder, paths):
    """what is about to be written over is copied to kept/<title>/<time>/ (on the PC, not the card): the way back"""
    import shutil, time
    there = [p for p in paths if os.path.exists(p)]
    if not there: return None
    to = os.path.join(HERE, 'kept', os.path.basename(folder), time.strftime('%Y%m%d-%H%M%S'))
    os.makedirs(to, exist_ok=True)
    for p in there: shutil.copy2(p, os.path.join(to, os.path.basename(p)))
    return to


def heaps_game(f, toc, paths, tables, args, folder):
    name = sorted(tables, key=lambda p: (not os.path.basename(p).startswith('Product.'), p))[0]
    if len(tables) > 1: print('tables of heaps: %s; taken: %s' % (', '.join(os.path.basename(t) for t in sorted(tables)), os.path.basename(name)))
    dicts = zs.dictionaries(read(f, toc, paths['romfs/Pack/ZsDic.pack.zs'])) if 'romfs/Pack/ZsDic.pack.zs' in paths else {}
    original = zs.unpack(read(f, toc, paths[name]), dicts)
    orig = heapdef.table(original)
    over = os.path.join(folder, 'mods', name[len('romfs/'):])
    told_path = os.path.join(folder, 'told')
    cur_bytes = zs.unpack(open(over, 'rb').read(), dicts) if os.path.exists(over) else original
    cur = heapdef.table(cur_bytes)
    told_now = int(open(told_path).read().split()[0]) if os.path.exists(told_path) else None
    def fixed(t): return sum(kb for kb, parent in t.values() if not parent and kb and kb > 0) // 1024
    apart = (orig.get('VirtualAddressMemory', (0, ''))[0] or 0) // 1024
    room = args.ceiling - OVERHEAD_MB
    print('a table of heaps: %s, %d heaps' % (name, len(orig)))
    print('  as shipped: %d MB of named heaps, and %d MB kept apart for mappings: %d MB with the first heap\'s own %d; a program has about %d MB here' % (
        fixed(orig), apart, fixed(orig) + apart + SLACK_MB, SLACK_MB, room))
    if os.path.exists(over):
        print('  on the card now: %d MB of named heaps (%s), told %s: about %d MB are left for mappings' % (
            fixed(cur), ', '.join('%s %d>%d MB' % (n, orig[n][0] // 1024, cur[n][0] // 1024) for n in cur if n in orig and cur[n][0] != orig[n][0]),
            told_now, room - fixed(cur) - SLACK_MB))
    if args.heaps:
        told = told_now
        head, _ = fit.measured(args.heaps[0])
        if len(head.get('game', [])) >= 3: told = int(head['game'][2])   # (what the measured run was told)
        if told is None: raise SystemExit('what the measured run was told is in neither heaps.txt nor <folder>/told')
        new, new_told = fit.fit(orig, cur, told, args.heaps, inside=args.inside, keep=args.keep,
                                take=None if args.all else args.take if args.take is not None else 'needed')
        print('about %d MB are left for mappings then (%d MB with the table the run used)' % (room - (new_told - apart), room - (told - apart)))
    else:
        if os.path.exists(over):
            print('  no measurement given (--heaps): nothing to do. Run the game with the loader, copy its folder back, and give its heaps.txt')
            return
        need = fixed(orig) + SLACK_MB - (room - MAPPED_MB)
        if need <= 0:
            print('  the table as shipped fits: nothing to do before a measurement')
            return
        # a first table: the texture heap is a budget the game fills by itself; it and its parents lose what doesn't fit
        new = dict((n, kb) for n, (kb, parent) in orig.items())
        textures = sorted((n for n in orig if 'TextureHeap' in n and (orig[n][0] or 0) > 0 and 'Develop' not in n and 'Work' not in n), key=lambda n: -orig[n][0])
        for n in textures:
            if need <= 0: break
            least = max(512, orig[n][0] // 1024 * 2 // 5)
            to = max(least, (orig[n][0] // 1024 - need) // 64 * 64)
            cut = orig[n][0] // 1024 - to
            if cut <= 0: continue
            new[n] = to * 1024
            up = orig[n][1]
            while up:
                new[up] -= cut * 1024
                up = orig[up][1]
            need -= cut
            print('  a first table: %s %d MB -> %d MB (and its parents the same %d MB less)' % (n, orig[n][0] // 1024, to, cut))
        if need > 0:
            print('  a first table can\'t be made by the texture heap alone (%d MB more would have to go): not written' % need)
            return
        new_told = (sum(kb for n, kb in new.items() if not orig[n][1] and kb and kb > 0) + 1023) // 1024 + SLACK_MB + apart
        print('  told: %d MB (the named heaps, %d MB, and %d MB apart). The loader measures the heaps as the game runs: run it, copy its folder back, '
              'and give its heaps.txt (--heaps)' % (new_told, SLACK_MB, apart))
    table = heapdef.with_sizes(original, dict((n, kb) for n, kb in new.items() if kb is not None and kb > 0))
    assert all(heapdef.table(table)[n][0] == new[n] for n in new), 'the table made is not the table fitted'
    if not args.write:
        print('not written (--write): %s, and %s with %d' % (over, told_path, new_told))
        return
    os.makedirs(os.path.dirname(over), exist_ok=True)
    kept = keep(folder, [over, told_path])
    open(over, 'wb').write(heapdef.packed(table))
    open(told_path, 'w').write('%d' % new_told)
    print('written: %s, and %s with %d%s' % (over, told_path, new_told, '; what was there before is in %s' % kept if kept else ''))


# A bezel game's sizes, all found by what the code around them does, not by where they are in one build.
# 1. The function that answers a mode's size has two answers, 3840 by 2160 (first here) and 1920 by 1080: the first is made the second.
BEZEL_MODES = struct.pack('<6I', 0xD2C10E08, 0x5281E009, 0xAA080120, 0xD65F03C0, 0xD2C08708, 0x5280F009)


def _movz(x): return (x & 31, x >> 5 & 0xFFFF, (x >> 21 & 3) * 16) if x & 0x7F800000 == 0x52800000 else None   # mov reg, #imm16 << shift
def _movk(x): return (x & 31, x >> 5 & 0xFFFF, (x >> 21 & 3) * 16) if x & 0x7F800000 == 0x72800000 else None   # movk
def _imm(x, value): return x & ~(0xFFFF << 5) | value << 5


def bezel_sizes(code, shadows=True):
    """-> ([(offset, new word, what)], [what wasn't found as expected])
    2. The renderer's settings as the program fills them in (BexRendererModule; the code is there twice): a word 0xF05 with 1920 beside
       it begins them; in the next instructions 3840 by 2160 is set three times (the docked size, the size its named buffers are made
       for, the docked screen's), beside 1920 by 1080 for the handheld ones. Each 3840 is made 1920, each 2160 made 1080: every size
       the game asks for later is cut to these by its own code. The shadow maps' sizes follow (1640 and 2048): made 1024.
    3. Textures made 3840 by 2160 whatever the settings say: the pair loaded as one 64-bit number right after a texture's format
       word 0xF05. (The movie's 3840 by 2160 has no such word before it and stays.)"""
    w = struct.unpack_from('<%dI' % (len(code) // 4), code)
    out, notes, starts = [], [], []
    for i in range(len(w) - 40):
        a = _movz(w[i])
        if not a or a[1:] != (0xF05, 0) or not w[i] >> 31: continue
        if not any(_movk(w[j]) == (a[0], 0x780, 32) for j in range(i + 1, i + 6)): continue
        starts.append(i)
        wide, high = [], []
        for k in range(i, i + 28):
            m = _movz(w[k]) or _movk(w[k])
            if m and m[2] in (0, 32) and m[1] == 0xF00: wide.append(k)
            if m and m[2] in (0, 32) and m[1] == 0x870: high.append(k)
        if len(wide) != 3 or len(high) != 3:
            notes.append('the renderer\'s settings at +%x set 3840 %d times and 2160 %d times, not 3 and 3: left as they are' % (i * 4, len(wide), len(high)))
            continue
        out += [(k * 4, _imm(w[k], 0x780), 'settings: 3840 -> 1920') for k in wide] + [(k * 4, _imm(w[k], 0x438), 'settings: 2160 -> 1080') for k in high]
        if shadows:
            pairs = [k for k in range(i, i + 36) if _movz(w[k]) and _movz(w[k])[1:] == (0x668, 0) and _movk(w[k + 1]) == (_movz(w[k])[0], 0x800, 32)]
            if len(pairs) != 1: notes.append('the shadow maps\' sizes (1640, 2048) are not after the settings at +%x: left as they are' % (i * 4))
            else: out += [(pairs[0] * 4, _imm(w[pairs[0]], 0x400), 'shadow maps: 1640 -> 1024'), (pairs[0] * 4 + 4, _imm(w[pairs[0] + 1], 0x400), 'shadow maps: 2048 -> 1024')]
    if not starts: notes.append('the renderer\'s settings were not found')
    for i in range(8, len(w) - 1):
        a, b = _movz(w[i]), _movk(w[i + 1])
        if not (a and b and w[i] >> 31 and a[1:] == (0xF00, 0) and b == (a[0], 0x870, 32)): continue
        if any(s <= i < s + 28 for s in starts): continue
        if not any((_movz(w[k]) or (0, 0, 1))[1:] == (0xF05, 0) for k in range(i - 8, i)): continue
        out += [(i * 4, _imm(w[i], 0x780), 'a texture made 3840 by 2160: 1920'), (i * 4 + 4, _imm(w[i + 1], 0x438), 'a texture made 3840 by 2160: 1080')]
    return sorted(out), notes


def bezel_game(f, toc, paths, args, folder):
    print('a bezel game (romfs/boot.nbinit)')
    image, build, segments, bss = nso.image(read(f, toc, paths['exefs/main']))
    code = bytes(image[:segments[0][1]])
    at, hits = -1, []
    while True:
        at = code.find(BEZEL_MODES, at + 1)
        if at < 0: break
        if at % 4 == 0: hits.append(at)
    if len(hits) != 1:
        print('  the table of its modes\' sizes is not where it is in the game this was made for (%d places found): no patch' % len(hits))
        return
    print('  main, build %s' % build[:40])
    print('  the size of its larger mode (3840 by 2160) at +%x: made 1920 by 1080 (the screen\'s own buffers)' % hits[0])
    records = [(hits[0], BEZEL_MODES[16:24])]
    sizes, notes = bezel_sizes(code, shadows=not args.keep_shadows)
    for at, word, what in sizes:
        old = struct.unpack_from('<I', code, at)[0]
        print('  +%-7x %08x -> %08x   %s' % (at, old, word, what))
        records.append((at, struct.pack('<I', word)))
    for n in notes: print('  NOT DONE: %s' % n)
    print('  %d words of the program changed in all. What it then takes less: the named buffers of its renderer are made for 1920 by 1080 in place of'
          ' 3840 by 2160 (some 680 MB of 1190 MB by their sizes and formats), two textures of 32 MB each are 8 MB,%s. Not changed: the movie (3840 by 2160),'
          ' and what its files\' own textures take' % (len(sizes) + 2, ' the shadow maps some 140 MB less' if not args.keep_shadows else ' the shadow maps as they are'))
    patch = ips.build(sorted(records))
    out = os.path.join(folder, 'exefs_patches', build[:40] + '.ips')
    if not args.write:
        print('not written (--write): %s, %d bytes' % (out, len(patch)))
        return
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(out) and open(out, 'rb').read() == patch:
        print('already there: %s' % out)
        return
    kept = keep(folder, [out])
    open(out, 'wb').write(patch)
    print('written: %s%s' % (out, '; what was there before is in %s' % kept if kept else ''))


def main():
    ap = argparse.ArgumentParser(description='what a Switch 2 game needs changed to run in the memory a program has on this console')
    ap.add_argument('nup')
    ap.add_argument('--sd', default=os.path.join(TOP, 'sd'), help='the folder that is copied to the card')
    ap.add_argument('--heaps', nargs='+', help='the game folder\'s heaps.txt, as the loader wrote it (and earlier ones)')
    ap.add_argument('--inside', nargs='+', default=[], help='entries of the table that are memory taken inside their parent, not heaps of their own (fit.py)')
    ap.add_argument('--keep', nargs='+', default=[], help='heaps to leave as they are')
    ap.add_argument('--take', type=int, help='MB to take from the heaps in all (by itself: what the measured run was short of, if its heaps.txt says)')
    ap.add_argument('--all', action='store_true', help='take all that the measurement allows')
    ap.add_argument('--write', action='store_true', help='put the files in the card folder')
    ap.add_argument('--keep-shadows', action='store_true', help='a bezel game: its shadow maps are left at their sizes (some 140 MB more)')
    ap.add_argument('--ceiling', type=int, default=6869, help='the memory a program has on the console, MB')
    args = ap.parse_args()
    f = open(args.nup, 'rb')
    toc = nup.parse(f)
    paths = files_of(toc)
    title = '%016x' % toc[1][0]['title']
    folder = os.path.join(os.path.abspath(args.sd), 'nx2-flow', title)
    print('%s: game %s, %d package(s), %d files; its folder: %s' % (os.path.basename(args.nup), title, len(toc[1]), len(paths), folder))
    tables = [p for p in paths if p.startswith('romfs/System/HeapSize/') and p.endswith('.HeapDef.byml.zs')]
    if tables:
        heaps_game(f, toc, paths, tables, args, folder)
    elif 'romfs/boot.nbinit' in paths and b'bezel' in read(f, toc, paths['romfs/boot.nbinit']):
        bezel_game(f, toc, paths, args, folder)
    else:
        print('no kind of game known here: nothing to change. Run it once: the loader\'s log says what it takes ([touch], [nvn]) when it runs short')


if __name__ == '__main__':
    main()
