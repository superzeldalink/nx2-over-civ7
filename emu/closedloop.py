"""closedloop.py: does a fitted table hold what was measured? Asked of the game's own heap code, in the emulator, at full size.

  python3 closedloop.py make   <main image> <table .byml> <module order .json> <told MB> <out folder> [seed]
  python3 closedloop.py replay <main image> <table .byml> <module order .json> <told MB> <folder of a 'make'>

make: the game's heap as it would be with that table and that figure told (heap = told - the table's VirtualAddressMemory, the
first heap 36 MB in, a heap for each module in the game's order, the table's children inside them), then a made-up course of
taking and giving back in every heap, with the game's own functions. Three times on the way the whole heap is written to a file
(arena-0.bin ..., with holes), as the loader would see it at three looks; ops.json is the course itself.
replay: the same heaps with another table and figure (the fitted ones), and the same course again. Every heap must be made and
every block given: what fails is said, and the exit code is 1.

The course is made up; the allocator is the game's. It says that the fit leaves each heap room for what was measured in it, as
the game's code lays it out; it doesn't say what the game does in a part of it that wasn't played."""
import json, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
import heapdef, seadheaps
from seadheaps import ARENA, MB

BEFORE_MB = 78     # what the game has taken in its first heap before its modules' heaps (the saved map of a run says 82.5 with ModuleSystem's 4)


def build(g, table, order, told, say=print):
    """the tree: name -> heap; None in it for a heap the game's code wouldn't make"""
    apart = table['VirtualAddressMemory'][0] // 1024
    heap = ((told * MB) & ~0x1FFFFF) - apart * MB
    assert heap <= g.arena_size, 'the heap is larger than the emulator was given'
    root = g.over('RootHeap', ARENA + 36 * MB, heap - 36 * MB)
    heaps, failed = {'RootHeap': root}, []
    def make(name, parent):
        kb = table[name][0]
        if kb is None or kb <= 0: return
        h = g.inside(name, heaps[parent], kb * 1024)
        if not h:
            failed.append(name)
            return
        heaps[name] = h
        for child, (ckb, cparent) in table.items():
            if cparent == name and ckb and ckb > 0:
                room = g.method(h, 0x90, 8)
                if room >= ckb * 1024 + 0x200: make(child, name)   # (a table's child that doesn't fit is not a heap in its parent: Scene's)
    make('ModuleSystem', 'RootHeap')
    if not g.take(root, BEFORE_MB * MB): failed.append('(what is taken before the modules)')
    for index, name in order:
        if name in table and not table[name][1] and name not in heaps: make(name, 'RootHeap')
    return root, heaps, failed, heap


def course(g, heaps, table, seed, dump):
    """a made-up course in every heap; -> the list of what was done"""
    ops, blocks = [], {}
    def take(name, size, back=False, write=True):
        p = g.take(heaps[name], size, -8 if back else 8)
        ops.append(['take', name, size, back, write])
        if not p: raise SystemExit('the course itself did not fit in %s (%d bytes): a fault of this script' % (name, size))
        if write: g.wrote(p, size)
        blocks[len(ops) - 1] = (name, p)
    def give(index):
        name, p = blocks.pop(index)
        g.give(heaps[name], p)
        ops.append(['give', index])
    def mark(): ops.append(['look'])
    kept = {}
    for name in sorted(heaps):
        if name in ('RootHeap', 'ModuleSystem'): continue
        rng = random.Random('%s/%s' % (seed, name))
        own = g.method(heaps[name], 0x90, 8)          # (what is left of it beside its children)
        part = 0.99 if name == 'Sound' else rng.choice([0.05, 0.2, 0.2, 0.4, 0.4, 0.6, 0.8, 0.93])
        target, got, mine = int(own * part), 0, []
        while got < target and len(mine) < 400:
            left = target - got
            size = min(left, max(256, int(2 ** rng.uniform(8, 23)) if len(mine) < 380 else left // 4))
            size = (size + 7) & ~7
            if size > g.method(heaps[name], 0x90, 8) - 0x40: break
            take(name, size, back=rng.random() < 0.15, write=rng.random() > 0.1)
            mine.append(len(ops) - 1)
            got += size
        if got < target:   # (the rest in large pieces)
            while got < target:
                size = min(target - got, 64 * MB, g.method(heaps[name], 0x90, 8) - 0x40) & ~7
                if size < 4096: break
                take(name, size, write=rng.random() > 0.1)
                mine.append(len(ops) - 1)
                got += size
        kept[name] = (rng, mine)
    mark(); dump(0)
    for name, (rng, mine) in kept.items():
        if name == 'Sound': continue
        for index in rng.sample(mine, len(mine) * 3 // 10): give(index)
    mark(); dump(1)
    for name, (rng, mine) in kept.items():
        if name == 'Sound': continue
        # a block taken, written to all over and given back between two looks: only its written pages say that it was there
        largest = g.method(heaps[name], 0x90, 8)
        size = int(largest * rng.choice([0.1, 0.3, 0.5])) & ~7
        if size >= 4096:
            take(name, size)
            give(len(ops) - 1)
    mark(); dump(2)
    return ops


def replay(g, heaps, ops):
    blocks, failed = {}, []
    for k, op in enumerate(ops):
        if op[0] == 'take':
            _, name, size, back, write = op
            if name not in heaps:
                failed.append('%s is not there for a block of %d' % (name, size))
                continue
            p = g.take(heaps[name], size, -8 if back else 8)
            if not p:
                failed.append('%s: no block of %d bytes (its largest free block is %d of %d)' % (name, size, g.method(heaps[name], 0x90, 8), g.method(heaps[name], 0x78)))
                continue
            if write: g.wrote(p, size)
            blocks[k] = (name, p)
        elif op[0] == 'give' and op[1] in blocks:
            name, p = blocks.pop(op[1])
            g.give(heaps[name], p)
    return failed


def main():
    what, image, table_path, order_path, told, out = sys.argv[1:7]
    told = int(told)
    table = heapdef.table(open(table_path, 'rb').read())
    order = json.load(open(order_path))
    apart = table['VirtualAddressMemory'][0] // 1024
    g = seadheaps.Game(open(image, 'rb').read(), ((told * MB) & ~0x1FFFFF) - apart * MB)
    root, heaps, failed, heap = build(g, table, order, told)
    print('%s: told %d MB, the heap %d MB, %d heaps made; free in the first heap: %d MB' % (what, told, heap // MB, len(heaps), g.method(root, 0x80) // MB))
    if failed: print('  NOT MADE: %s' % ', '.join(failed))
    if what == 'make':
        if failed: raise SystemExit(1)
        os.makedirs(out, exist_ok=True)
        ops = course(g, heaps, table, sys.argv[7] if len(sys.argv) > 7 else '1', lambda k: g.dump(os.path.join(out, 'arena-%d.bin' % k)))
        json.dump(ops, open(os.path.join(out, 'ops.json'), 'w'))
        open(os.path.join(out, 'misc.bin'), 'wb').write(bytes(g.uc.mem_read(seadheaps.MISC, MB)))
        json.dump(dict(arena=ARENA, size=heap, heaps=dict((n, dict(at=h, size=g.method(h, 0x78), free=g.method(h, 0x80), largest=g.method(h, 0x90, 8))) for n, h in heaps.items())),
                  open(os.path.join(out, 'truth.json'), 'w'), ensure_ascii=False, indent=1)
        print('  a course of %d steps (%d blocks taken, %d MB), three looks written to %s' % (
            len(ops), sum(o[0] == 'take' for o in ops), sum(o[2] for o in ops if o[0] == 'take') // MB, out))
    else:
        ops = json.load(open(os.path.join(out, 'ops.json')))
        bad = failed + replay(g, heaps, ops)
        print('  the same course again: %d blocks taken, %s' % (sum(o[0] == 'take' for o in ops), 'ALL GIVEN' if not bad else '%d NOT GIVEN' % len(bad)))
        for b in bad[:20]: print('   ', b)
        if bad: raise SystemExit(1)


if __name__ == '__main__':
    main()
