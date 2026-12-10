"""heapmap.py: the game's named heaps laid over the loader's map of written memory ([touch] lines of a log).

  python3 -I heapmap.py <log> <table the run used .byml(.zs)> <module order .json> [--host MB] [--before MB]

A game of this engine makes one heap for each of its modules, in the order of its list of modules, one after the other in its
first heap (read from the game's program: the list is filled by two functions, the engine's and the game's, and the heaps are made
in a loop over it). So where each heap is follows from the table's sizes and that order; only what is taken in the first heap
before the first module's heap (--before; found here by trying, if not given) is not known from the table.
The map says, for each 4 MB, whether any page of it was ever written to. What of a heap was never written to at its end is what
the heap never used up to the moment of the map (a heap fills from its start).

Said for each heap: where it is, how much of it was written to, and how much at its end never was. Not a proof: the map is of one
moment (when the game first ran short), and a block taken and never written to looks unused."""
import argparse, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heapdef, zs

MB = 1 << 20
CELL = 4 * MB


def cells(path):
    out, region = {}, None
    for l in open(path, 'rb'):
        l = l.decode('utf-8', 'replace')
        m = re.search(r'\[touch\]\s+(?:0x)?([0-9a-f]+): \d+ MB mapped, \d+ written to, \d+ not readable \|(.{64})\|', l)
        if m:
            base = int(m.group(1), 16)
            for k, c in enumerate(m.group(2)): out[base + k * CELL] = c
        m = re.search(r'the heap region begins at (?:0x)?([0-9a-f]+)', l)
        if m: region = int(m.group(1), 16)
    return out, region


def layout(table, order, first):
    """[(name, start, bytes)] of the modules' heaps from the address `first` on"""
    out, at = [], first
    for index, name in order:
        kb = table.get(name, (0, ''))[0] or 0
        if kb <= 0 or table[name][1]: continue
        at += 0x20                          # (the block's own words before it)
        out.append((name, at, kb * 1024))
        at = (at + kb * 1024 + 7) & ~7
    return out, at


def written(c, start, size):
    """(the cells' letters, MB written to as near as the letters say, bytes at the end in cells never written to)"""
    first, last = start // CELL * CELL, (start + size - 1) // CELL * CELL
    text, mb, tail = '', 0.0, 0
    for a in range(first, last + CELL, CELL):
        ch = c.get(a, ' ')
        text += ch
        lo, hi = max(a, start), min(a + CELL, start + size)
        part = (hi - lo) / MB
        mb += part if ch == '#' else part * (int(ch) + 0.5) / 10 if ch.isdigit() else part if ch == '?' else 0
    for a in range(last, first - CELL, -CELL):
        if c.get(a, ' ') != '.': break
        tail += min(a + CELL, start + size) - max(a, start)
    run = longest = 0
    for a in range(first, last + CELL, CELL):
        run = run + min(a + CELL, start + size) - max(a, start) if c.get(a, ' ') == '.' else 0
        longest = max(longest, run)
    return text, mb, tail, longest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('log'), ap.add_argument('table'), ap.add_argument('order')
    ap.add_argument('--host', type=int, default=132, help='the host\'s part of the heap before the game\'s, MB (the log\'s SetHeapSize line)')
    ap.add_argument('--malloc', type=int, default=36, help='what the game keeps at the start of its heap before its first heap, MB')
    ap.add_argument('--before', type=float, help='what is taken in the first heap before the first module\'s heap, MB')
    ap.add_argument('--json', help='write the heaps and their figures here')
    a = ap.parse_args()
    c, region = cells(a.log)
    raw = open(a.table, 'rb').read()
    table = heapdef.table(zs.unpack(raw) if raw[:4] == b'\x28\xb5\x2f\xfd' else raw)
    order = json.load(open(a.order))
    root = region + (a.host + a.malloc) * MB
    def score(before):
        heaps, end = layout(table, order, root + int(before * MB))
        bad = sum(1 for n, s, b in heaps if c.get(s // CELL * CELL, ' ') == '.')   # (a heap begins with its own words: that page is written)
        return bad, heaps, end
    if a.before is None:
        tries = [(score(k / 4)[0], k / 4) for k in range(0, 4 * 200)]
        least = min(t[0] for t in tries)
        good = [b for s, b in tries if s == least]
        runs, run = [], [good[0]]
        for b in good[1:]:
            if b - run[-1] <= 0.25: run.append(b)
            else: runs.append(run); run = [b]
        runs.append(run)
        print('what is taken before the first module\'s heap: with %d heap(s) beginning in never-written memory at the least, %s MB' % (
            least, ', '.join('%g to %g' % (r[0], r[-1]) for r in runs)))
        a.before = max(runs, key=len)[len(max(runs, key=len)) // 2]
    bad, heaps, end = score(a.before)
    print('the game\'s heap begins at %x; its first heap %d MB on; the modules\' heaps from %.2f MB after that; they end %d MB into the game\'s heap' % (
        region + a.host * MB, a.malloc, a.before, (end - region - a.host * MB) // MB))
    print('%-22s %9s %8s %9s %9s  %s' % ('heap', 'at, MB', 'MB', 'written', 'longest', 'a letter for each 4 MB'))
    print('%-22s %9s %8s %9s %9s' % ('', '', '', '', 'unwritten'))
    out, total, total_written = [], 0, 0.0
    for name, start, size in heaps:
        text, mb, tail, longest = written(c, start, size)
        out.append(dict(name=name, start=start, size=size, written_mb=mb, tail=tail, longest=longest))
        total += size
        total_written += mb
        if size >= MB: print('%-22s %9.1f %8.1f %9.0f %9.0f  |%s|' % (name, (start - region - a.host * MB) / MB, size / MB, mb, longest / MB, text if len(text) <= 120 else text[:117] + '...'))
    print('the modules\' heaps: %d MB, of which about %d MB were ever written to when the map was made' % (total // MB, total_written))
    print('(never written to is not the same as free: a block a heap has given out and that was not written to yet looks the same here)')
    if a.json: json.dump(out, open(a.json, 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
