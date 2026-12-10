"""cmp_heaps.py <heaps.txt from the emulator (memtest)> <heaps.txt from the console> [least MB]
A game's heaps with nothing cut (the emulator) beside the same heaps on the console: size, in use, and where the console's whole
size is less than what the game has in use in the emulator."""
import sys
MB = 1 << 20
def rows(p):
    cols, out = None, []
    for l in open(p, errors='replace').read().split('\n'):
        if l.startswith('# at'): cols = l[2:].split('\t'); continue
        if cols and l and l[0] != '#':
            f = l.split('\t')
            if len(f) >= len(cols): out.append(dict(zip(cols, f)))
    return out
def tree(rs):
    by = dict((r['at'], r) for r in rs)
    def path(r):
        p, seen = [], set()
        while r and r['at'] not in seen:
            seen.add(r['at']); p.append(r['name']); r = by.get(r['parent'])
        return '/'.join(reversed(p))
    d = {}
    for r in rs:
        if r['gone'] != '0': continue
        k = path(r)
        if k not in d or int(r['size']) > int(d[k]['size']): d[k] = r
    return d
e, c = tree(rows(sys.argv[1])), tree(rows(sys.argv[2]))
least = float(sys.argv[3]) if len(sys.argv) > 3 else 8
used = lambda r: int(r['size']) - int(r['free now']) if r['kind'] == 'exp' else None
print('%-58s %8s %8s | %8s %8s | %s' % ('heap (MB)', 'emu size', 'emu used', 'con size', 'con used', ''))
short = []
for k in sorted(set(e) | set(c), key=lambda k: -(int(e[k]['size']) if k in e else int(c[k]['size']))):
    a, b = e.get(k), c.get(k)
    big = max(int(a['size']) if a else 0, int(b['size']) if b else 0)
    if big < least * MB: continue
    f = lambda v: '%8.1f' % (v / MB) if v is not None else '%8s' % '-'
    ua, ub = (used(a) if a else None), (used(b) if b else None)
    note = ''
    if a and b and ua is not None and ua > int(b['size']): note = 'CONSOLE SMALLER THAN USED HERE by %.1f' % ((ua - int(b['size'])) / MB); short.append(k)
    elif a and not b: note = '(not on the console now)'
    elif b and not a: note = '(not in the emulator now)'
    print('%-58s %s %s | %s %s | %s' % (k[-58:], f(int(a['size']) if a else None), f(ua), f(int(b['size']) if b else None), f(ub), note))
print('heaps of that size: where the console\'s is smaller than what is in use here: %d' % len(short))
