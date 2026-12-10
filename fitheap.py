"""fitheap.py: a game's table of heaps (HeapDef) cut to the memory a Switch title's process has, before its first start.

  python3 -I fitheap.py <table, unpacked .byml> <the game's folder of the card> --less <MB> [--free MB] [--beside MB]
                        [--console MB] [--name FILE] [--from NAME ...]

A game of this kind takes as its heap what it is told of less a fixed figure (--less: nninitStartup's; the loader's log says it at
the game's first SetHeapSize, "the game's heap is what it is told of less N MB", and writes it to <folder>/heap-less), and maps
what it loads beside that heap. On its console it is told of --console MB (8992). Here the process has --free MB for the game
(6194 over a Switch title: the log's "given back to the kernel for the game's SDK"), of which --beside MB (default: --less, as
on the console) and 64 MB for the SDK's own are left outside the heap. What the heap is smaller by than on the console is taken
from the heap of textures and the module it is in (--from, default TextureHeap and its parent): the one heap that is far larger
than the rest and that the game fills as it goes (Ocarina of Time ran with 640 of its 2400 MB).

Writes <folder>/mods/System/HeapSize/<name> (packed), <folder>/told and <folder>/heap-less."""
import argparse, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heapdef


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table'); ap.add_argument('folder')
    ap.add_argument('--less', type=int, required=True); ap.add_argument('--free', type=int, default=6194)
    ap.add_argument('--beside', type=int); ap.add_argument('--console', type=int, default=8992)
    ap.add_argument('--name', default='Product.Nin_Ounce_NVN2.HeapDef.byml.zs'); ap.add_argument('--from', dest='names', nargs='*')
    a = ap.parse_args()
    raw = open(a.table, 'rb').read()
    cur = heapdef.table(raw)
    beside = a.less if a.beside is None else a.beside
    heap = (a.free - 64 - beside) & ~1          # (the game rounds what it is told of down to 2 MB)
    told = heap + a.less
    cut = (a.console - a.less) - heap           # MB the heap is smaller by than on the game's console
    if cut <= 0: raise SystemExit('the heap of the console (%d MB) fits as it is: told %d' % (a.console - a.less, a.console))
    names = a.names
    if not names:
        if 'TextureHeap' not in cur: raise SystemExit('no TextureHeap in this table: name the heaps to cut with --from')
        names = ['TextureHeap'] + ([cur['TextureHeap'][1]] if cur['TextureHeap'][1] else [])
    new = {}
    for n in names:
        if n not in cur: raise SystemExit('%s is not in the table' % n)
        kb = cur[n][0] - cut * 1024
        if kb < 256 * 1024: raise SystemExit('%s would be left %d MB: too much to take from it alone' % (n, kb >> 10))
        new[n] = kb
    out = heapdef.packed(heapdef.with_sizes(raw, new))
    if heapdef.table(heapdef.with_sizes(raw, new)) != {k: ((new[k], v[1]) if k in new else v) for k, v in cur.items()}: raise SystemExit('the table written is not the table meant')
    path = os.path.join(a.folder, 'mods', 'System', 'HeapSize', a.name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(out)
    open(os.path.join(a.folder, 'told'), 'w').write('%d' % told)
    open(os.path.join(a.folder, 'heap-less'), 'w').write('%d' % a.less)
    print('told %d MB: a heap of %d MB (%d on the console), %d MB beside it and 64 for the SDK' % (told, heap, a.console - a.less, beside))
    for n in names: print('  %s: %d KB -> %d KB (%d -> %d MB)' % (n, cur[n][0], new[n], cur[n][0] >> 10, new[n] >> 10))
    print('  ' + path)


main()
