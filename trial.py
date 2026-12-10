"""trial.py: a table of heaps made by hand, left for the loader to try at the next start, with its way back.

  python3 -I trial.py <table now, unpacked .byml> <the same packed, as in the card's mods folder .zs> <told now, MB> <the game's folder of the card>
                      --told <MB> [NAME=KB ...] [--looks N] [--note TEXT]

The loader puts a table that its own measuring left (fit-next.zs, fit-next.txt) in place at the next start, keeps the one before,
and takes it back by itself if the game then ends at its start (loader/runtime/fit.c). This writes those two files for a table
made here: each NAME given gets KB, the game is told of --told MB. The loader takes them only if the table in the mods folder
and <folder>/told are still what is given here. --looks: the trial has held after that many seconds and 20 (180 at the most)."""
import argparse, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heapdef


def fnv(d):
    h = 0xCBF29CE484222325
    for b in d: h = ((h ^ b) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table'); ap.add_argument('packed'); ap.add_argument('told_now', type=int); ap.add_argument('folder')
    ap.add_argument('sizes', nargs='*'); ap.add_argument('--told', type=int, required=True)
    ap.add_argument('--looks', type=int, default=160); ap.add_argument('--note', default='')
    a = ap.parse_intermixed_args()
    raw, was = open(a.table, 'rb').read(), open(a.packed, 'rb').read()
    cur = heapdef.table(raw)
    new = {}
    for s in a.sizes:
        name, kb = s.rsplit('=', 1)
        if name not in cur: raise SystemExit('%s is not in the table' % name)
        new[name] = int(kb)
    if not 512 <= a.told < a.told_now: raise SystemExit('the game must be told of less than now, and of 512 MB at the least')
    out = heapdef.with_sizes(raw, new)
    zs = heapdef.packed(out)
    lost = sum(cur[n][0] - kb for n, kb in new.items()) // 1024
    name = os.path.basename(a.packed)
    text = 'nx2-flow fit 1\ntable %s\ntold %d\nzs %d %x\nover 1 %d %x\ntold-was %d 3\nlooks %d seconds %d\ntook %d of %d\nshort 0 apart 0\n' % (
        name, a.told, len(zs), fnv(zs), len(was), fnv(was), a.told_now, a.looks, a.looks, a.told_now - a.told, a.told_now - a.told)
    if a.note: text += '# %s\n' % a.note.replace('\n', ' ')
    for n in sorted(new): text += '# %s: %d KB -> %d KB\n' % (n, cur[n][0], new[n])
    for n in ('fit-state.txt', 'fit-died', 'fit-next.txt', 'fit-next.zs'):
        p = os.path.join(a.folder, n)
        if os.path.exists(p): os.remove(p)
    open(os.path.join(a.folder, 'fit-next.zs'), 'wb').write(zs)
    open(os.path.join(a.folder, 'fit-next.txt'), 'w').write(text)
    sys.stdout.write(text)
    print('(the game is told of %d MB less)' % (a.told_now - a.told))


main()
