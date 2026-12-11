"""heaps.txt of several runs side by side: each heap of depth 3 or less and 5 MB or more, its least free room and largest piece.
Use: python3 -I top.py <heaps.txt> [<heaps.txt> ...]"""
import sys
def load(f):
    rows = [l.split('\t') for l in open(f, 'rb').read().decode('utf-8', 'replace').splitlines()]
    return [p for p in rows if len(p) >= 20 and p[1].isdigit()]
mb = lambda x: (int(x, 16) if x.startswith('0x') else int(x)) / 2**20 if x not in ('', '-') else -1
out = {}
for i, f in enumerate(sys.argv[1:]):
    for p in load(f):
        if int(p[1]) <= 3 and mb(p[4]) >= 5:
            out.setdefault((p[19], round(mb(p[4]))), [None] * (len(sys.argv) - 1))[i] = (mb(p[11]), mb(p[12]))
print('%-34s %7s   %s' % ('heap', 'size', '   '.join('least free / largest  %-10s' % a.split('/')[-3][:10] for a in sys.argv[1:])))
for (name, size), v in sorted(out.items(), key=lambda kv: -kv[0][1]):
    print('%-34s %7d   %s' % (name[:34], size, '   '.join('%8.1f / %8.1f            ' % x if x else '%-31s' % '      (none)' for x in v)))
