# the heaps with no heap inside them that came closest to full (data only)
import sys
def load(p):
    cols = None; rows = []
    for l in open(p, 'rb').read().decode('utf-8', 'replace').split('\n'):
        if l.startswith('# at'): cols = l[2:].split('\t'); continue
        if not cols or not l or l[0] == '#': continue
        f = l.split('\t')
        if len(f) >= len(cols): rows.append(dict(zip(cols, f)))
    return rows
for p in sys.argv[1:]:
    rows = load(p)
    parents = set(r['parent'] for r in rows)
    print('== ' + p.split('new/')[-1])
    out = []
    for r in rows:
        if r['kind'] != 'exp' or r['at'] in parents: continue
        size = int(r['size']); fl = int(r['free least']); hl = int(r['hole least'])
        if size < (256 << 10): continue
        out.append((hl / size, r, size, fl, hl))
    out.sort(key=lambda t: t[0])
    print('   %d heaps of the kind read with nothing inside them, 256 KB and more; the 28 tightest:' % len(out))
    for ratio, r, size, fl, hl in out[:28]:
        print('   %-46s d%s size %8d K | free now %8d K hole now %8d K | free least %8d K hole least %8d K (%4.1f%%) blocks %s seen %s%s' % (r['name'][-46:], r['depth'], size >> 10, int(r['free now']) >> 10, int(r['hole now']) >> 10, fl >> 10, hl >> 10, 100 * ratio, r['blocks'], r['seen'], ' gone' if r['gone'] == '1' else ''))
