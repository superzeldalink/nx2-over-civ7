"""across.py <label>=<heaps.txt> ... [--least MB]: one row a heap (by its path in the tree), one column a reading:
size / what is taken of it that is not its children's (MB). Only heaps of --least MB and more somewhere, and only rows
where the readings differ."""
import sys
MB = 1 << 20
def rows(p):
    cols, out = None, []
    for l in open(p, errors='replace').read().split('\n'):
        if l.startswith('# at'): cols = l[2:].split('\t'); continue
        if cols and l and l[0] != '#':
            f = l.split('\t')
            if len(f) >= len(cols): out.append(dict(zip(cols, f)))
    return [r for r in out if r['gone'] == '0']
def tree(rs):
    by = dict((r['at'], r) for r in rs); kids = {}
    for r in rs: kids.setdefault(r['parent'], []).append(r)
    def path(r):
        p, seen = [], set()
        while r and r['at'] not in seen:
            seen.add(r['at']); p.append(r['name']); r = by.get(r['parent'])
        p = list(reversed(p))
        return '/'.join(p[2:]) if len(p) > 2 else '/'.join(p)
    d = {}
    for r in rs:
        size = int(r['size']); below = sum(int(c['size']) for c in kids.get(r['at'], []))
        own = (size - below - int(r['free now'])) if r['kind'] == 'exp' else None
        k = path(r)
        if k not in d or size > d[k][0]: d[k] = (size, own, int(r['free now']) if r['kind'] == 'exp' else None, len(kids.get(r['at'], [])))
    return d
a = sys.argv[1:]; least = 8
if '--least' in a: i = a.index('--least'); least = float(a[i + 1]); del a[i:i + 2]
labels = [x.split('=')[0] for x in a]; trees = [tree(rows(x.split('=', 1)[1])) for x in a]
keys = set().union(*trees)
print('%-46s' % 'heap: size / own use / free (MB), children' + ''.join(' | %-25s' % l for l in labels))
def cell(t, k):
    if k not in t: return '-'
    size, own, free, n = t[k]
    return '%.0f / %s / %s, %d' % (size / MB, '?' if own is None else '%.1f' % (own / MB), '?' if free is None else '%.1f' % (free / MB), n)
for k in sorted(keys, key=lambda k: -max(t.get(k, (0,))[0] for t in trees)):
    if max(t.get(k, (0,))[0] for t in trees) < least * MB: continue
    cells = [cell(t, k) for t in trees]
    if len(set(cells)) == 1: continue
    print('%-46s' % k[-46:] + ''.join(' | %-25s' % c for c in cells))
