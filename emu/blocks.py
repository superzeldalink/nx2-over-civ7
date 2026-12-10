"""blocks.py [--server ...] [--written MB] [--least MB] <heaps.txt of this run> <heap's name>: the blocks taken in one heap of
the game running in the emulator (sead's ExpHeap: its list of used blocks, next to its list of free ones; heaps.c has the layout).
A line a block of --least MB and more (default 1): where, its size, and with --written N, for blocks of N MB and more, how much
of it holds anything but zeros (read whole, 64 KiB at a time: slow, about 30 MB a second). Then the sum and the count.
The name is taken as the heap's last one in heaps.txt that is still there; "at:<hex>" names a heap by its record's address."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emumem
MB = 1 << 20

def main():
    a = sys.argv[1:]; server, written, least = 'unix:/var/tmp/nx2-emu/dbg.sock', None, 1.0
    while a and a[0].startswith('--'):
        w = a.pop(0)
        if w == '--server': server = a.pop(0)
        elif w == '--written': written = float(a.pop(0))
        elif w == '--least': least = float(a.pop(0))
    table, name = a
    cols, heap = None, None
    for l in open(table, errors='replace').read().split('\n'):
        if l.startswith('# at'): cols = l[2:].split('\t'); continue
        if cols and l and l[0] != '#':
            f = l.split('\t')
            if len(f) < len(cols): continue
            r = dict(zip(cols, f))
            if r['gone'] == '0' and (r['name'] == name or 'at:' + r['at'] == name.lower()): heap = r
    if not heap: raise SystemExit('no heap "%s" in %s' % (name, table))
    at, start, size = int(heap['at'], 16), int(heap['start'], 16), int(heap['size'])
    emu = emumem.Emulator(server)
    q = lambda p: struct.unpack('<Q', emu.read(p, 8))[0]
    def walk(lists):
        w = struct.unpack('<6Q', emu.read(at + lists, 48))
        used_list, off = at + lists + 0x18, struct.unpack('<i', struct.pack('<Q', w[5])[4:])[0]
        if off < 0 or off > 0x40: return None
        for v in (w[3], w[4]):
            if v != used_list and not start <= v < start + size: return None
        out, node = [], w[4]
        while node != used_list:
            block = node - off
            if not start <= block < start + size or len(out) > 2000000: return None
            out.append((block + 0x20, q(block + 0x18)))
            node = q(node + 8)
        return out
    blocks = walk(0xB0) or walk(0xD0)
    if blocks is None: raise SystemExit('%s: its list of used blocks does not hold together (another kind of heap, or it changed meanwhile)' % name)
    total = sum(s for _, s in blocks)
    print('%s: %d MB at %x, %d blocks taken, %.1f MB in them' % (heap['name'], size // MB, start, len(blocks), total / MB))
    for where, s in sorted(blocks, key=lambda b: -b[1]):
        if s < least * MB: break
        note = ''
        if written is not None and s >= written * MB:
            used, last = 0, 0
            for p in range(where & ~0xFFFF, where + s, 0x10000):
                lo, hi = max(p, where), min(p + 0x10000, where + s)
                d = emu.read(lo, hi - lo)
                if d.count(0) != len(d): used += hi - lo; last = hi - where
            note = '   holds something in %.1f MB of it, the last at %.1f MB in' % (used / MB, last / MB)
        print('  +%-10x %9.2f MB%s' % (where - start, s / MB, note))
    small = [s for _, s in blocks if s < least * MB]
    print('  and %d blocks under %.1f MB: %.1f MB' % (len(small), least, sum(small) / MB))

main()
