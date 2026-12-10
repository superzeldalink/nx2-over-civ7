"""full.py <heaps.txt>: heaps with no children of their own (in this reading) that were full or nearly so at some look:
size, free least, largest free block least, never written least; and the parent's name."""
import sys
rows, parents = [], set()
for line in open(sys.argv[1], encoding='utf-8', errors='replace'):
    f = line.rstrip('\n').split('\t')
    if line.startswith('#') or len(f) < 19:
        continue
    try:
        r = dict(at=f[0], parent=f[2], size=int(f[4]), kind=f[6], gone=int(f[8]), free_least=int(f[11]), hole_least=int(f[12]),
                 blocks=int(f[13]), name=f[-1])
    except ValueError:
        continue
    rows.append(r); parents.add(r['parent'])
names = dict((r['at'], r['name']) for r in rows)
MB = 1 << 20
for r in sorted(rows, key=lambda r: -r['size']):
    if r['at'] in parents or r['kind'] != 'exp' or r['size'] < 2 * MB: continue
    if r['hole_least'] < max(r['size'] // 50, 256 << 10):
        print('%8.1f MB  free least %7.1f  largest free least %7.1f  %s%s  (in %s)' % (r['size'] / MB, r['free_least'] / MB, r['hole_least'] / MB,
              r['name'], ' (gone)' if r['gone'] else '', names.get(r['parent'], '?')))
