"""heapscan.py <log>: the [heaps] lines of a loader log, as a table (start MB into the heap, size MB, name)."""
import re, sys, collections
rows = []
lo = None
for l in open(sys.argv[1], 'rb'):
    l = l.decode('utf-8', 'replace')
    m = re.search(r'\[heaps\] the game.s own heaps, looked for in the kernel.s heap \((\S+) to (\S+),', l)
    if m: lo = int(m.group(1), 16)
    m = re.search(r'\[heaps\]\s+(\S+): memory from (\S+) \((\d+) KB into the heap\), (\d+) KB, parent (\S+), name "(.*?)"; words (.*)', l)
    if m: rows.append(m.groups())
print(len(rows), 'lines; heap region from', hex(lo or 0))
c = collections.Counter(r[5] for r in rows)
print(c.most_common(8))
big = len(sys.argv) > 2 and int(sys.argv[2]) or 1024
for r in rows:
    if int(r[3]) >= big:
        print('%s obj, mem %s: %8.1f MB in, %8.1f MB, parent %s, %r' % (r[0][-10:], r[1][-10:], int(r[2]) / 1024, int(r[3]) / 1024, r[4][-10:], r[5]))
