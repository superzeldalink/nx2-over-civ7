import sys
sys.path.insert(0, '.')
import heapdef, zs
def load(p):
    d = open(p, 'rb').read()
    if d[:4] == b'\x28\xb5\x2f\xfd':
        d = zs.unpack(d)
    return d
a = heapdef.table(load(sys.argv[1]))
b = heapdef.table(load(sys.argv[2])) if len(sys.argv) > 2 else None
kids = {}
for n, (s, p) in a.items(): kids.setdefault(p, []).append(n)
def show(n, d):
    s, p = a[n]
    extra = ''
    if b is not None and b.get(n, (None,))[0] != s: extra = '   <-- other table: %s' % (b.get(n),)
    print('%s%-40s %10s KB %8.1f MB%s' % ('  ' * d, n, s, (s or 0) / 1024, extra))
    for k in kids.get(n, []): show(k, d + 1)
for n in kids.get('', []): show(n, 0)
roots = [n for n, (s, p) in a.items() if p and p not in a]
print('parents not in the table:', sorted(set(a[n][1] for n in roots)))
for n in roots: show(n, 1)
