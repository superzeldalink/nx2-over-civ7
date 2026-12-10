"""heapdiff.py <heaps.txt A> <heaps.txt B>: heaps by name in two readings: names (live) that A has and B lacks, and heaps of
1 MB and more whose free room differs (size, free now in each)."""
import collections, sys
def read(p):
    out = collections.defaultdict(list)
    for line in open(p, encoding='utf-8', errors='replace'):
        f = line.rstrip('\n').split('\t')
        if line.startswith('#') or len(f) < 19: continue
        try:
            if int(f[8]): continue
            out[f[-1]].append((int(f[4]), int(f[9]), f[6]))
        except ValueError: continue
    return out
a, b = read(sys.argv[1]), read(sys.argv[2])
MB = 1 << 20
print('in A, not in B (count, MB):')
for n in sorted(a, key=lambda n: -sum(s for s, _, _ in a[n])):
    if n not in b: print('  %-50s %3d  %8.1f' % (n, len(a[n]), sum(s for s, _, _ in a[n]) / MB))
print('fewer in B than in A:')
for n in sorted(a):
    if n in b and len(b[n]) < len(a[n]): print('  %-50s %3d -> %3d' % (n, len(a[n]), len(b[n])))
print('1 MB and more, size / free now in A -> B:')
for n in sorted(set(a) & set(b)):
    sa, fa, k = max(a[n]); sb, fb, _ = max(b[n])
    if max(sa, sb) >= MB and (abs(sa - sb) >= MB or abs(fa - fb) >= MB):
        print('  %-50s %8.1f / %7.1f -> %8.1f / %7.1f  %s' % (n, sa / MB, fa / MB, sb / MB, fb / MB, k))
