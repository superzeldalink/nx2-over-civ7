import sys
sys.path.insert(0, '.')
import heapdef, zs
src = sys.argv[1]; out = sys.argv[2]
new = {}
for s in sys.argv[3:]:
    n, mb = s.split('=')
    new[n] = int(float(mb) * 1024)
raw = open(src, 'rb').read()
cur = heapdef.table(raw)
tab = heapdef.with_sizes(raw, new)
packed = heapdef.packed(tab)
open(out, 'wb').write(tab); open(out + '.zs', 'wb').write(packed)
back = heapdef.table(zs.unpack(packed, None))
assert zs.unpack(packed, None) == tab
for n, (kb, parent) in back.items():
    if cur[n][0] != kb: print('%-22s %8d KB -> %8d KB   (%.1f -> %.1f MB)' % (n, cur[n][0], kb, cur[n][0] / 1024, kb / 1024))
print('same names and parents:', [(n, p) for n, (k, p) in back.items()] == [(n, p) for n, (k, p) in cur.items()])
print(out, len(tab), 'bytes;', out + '.zs', len(packed), 'bytes')
