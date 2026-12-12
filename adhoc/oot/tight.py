# heaps that came close to full in a reading: free and largest hole, now and at their least (data only)
import sys
def load(p):
    cols = None; rows = []
    for l in open(p, 'rb').read().decode('utf-8', 'replace').split('\n'):
        if l.startswith('# at'): cols = l[2:].split('\t'); continue
        if not cols or not l or l[0] == '#': continue
        f = l.split('\t')
        if len(f) >= len(cols): rows.append(dict(zip(cols, f)))
    return rows, cols
for p in sys.argv[1:]:
    rows, cols = load(p)
    print('== ' + p.split('new/')[-1]); print('   columns: ' + ' | '.join(cols))
    kinds = {}
    for r in rows: kinds[r['kind']] = kinds.get(r['kind'], 0) + 1
    print('   kinds: %s' % kinds)
    out = []
    for r in rows:
        try: size = int(r['size']); fl = int(r['free least']); hl = int(r['hole least']); fn = int(r['free now']); hn = int(r['hole now'])
        except ValueError: continue
        if size < (1 << 20) or r['kind'] == 'other': continue
        if hl < size // 20 or hl < (2 << 20): out.append((hl, r, size, fl, fn, hn))
    out.sort(key=lambda t: t[0])
    for hl, r, size, fl, fn, hn in out[:40]:
        print('   %-44s d%s size %8d K  free now %8d K hole now %8d K | free least %8d K hole least %8d K  seen %s%s' % (r['name'][-44:], r['depth'], size >> 10, fn >> 10, hn >> 10, fl >> 10, hl >> 10, r['seen'], ' gone' if r['gone'] == '1' else ''))
