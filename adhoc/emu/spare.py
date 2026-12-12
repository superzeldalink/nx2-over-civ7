"""spare.py <heaps.txt>: heaps of 4 MB and more with memory free all run long (free least, and never written in one piece)."""
import sys
rows = []
for line in open(sys.argv[1], encoding='utf-8', errors='replace'):
    f = line.rstrip('\n').split('\t')
    if line.startswith('#') or len(f) < 19:
        continue
    try:
        size, gone, free_least, fresh_least = int(f[4]), int(f[8]), int(f[11]), int(f[17])
    except ValueError:
        continue
    rows.append((fresh_least, free_least, size, int(f[1]), gone, f[-1]))
rows.sort(reverse=True)
MB = 1 << 20
print('never written MB, free least MB, size MB, depth, name')
for fr, fl, size, depth, gone, name in rows[:40]:
    if size >= 4 * MB and fl >= 2 * MB and not gone:
        print('%8.1f %8.1f %8.1f  d%d  %s' % (fr / MB, fl / MB, size / MB, depth, name))
