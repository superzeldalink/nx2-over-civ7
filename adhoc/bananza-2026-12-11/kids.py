"""heaps.txt: a heap (by name and a size range in MB) and its children, two levels, by parent address.
Use: python3 -I kids.py <heaps.txt> <name> <MB from> <MB to>"""
import sys
rows = [l.split('\t') for l in open(sys.argv[1], 'rb').read().decode('utf-8', 'replace').splitlines()]
rows = [p for p in rows if len(p) >= 20 and p[1].isdigit()]
mb = lambda x: (int(x, 16) if x.startswith('0x') else int(x)) / 2**20 if x not in ('', '-') else -1
def line(p, ind):
    return '%s%-26s size %7.1f free %7.1f hole %7.1f | least free %7.1f hole %7.1f  fresh least %7.1f  start %s' % (
        '  ' * ind, p[19][:26], mb(p[4]), mb(p[9]), mb(p[10]), mb(p[11]), mb(p[12]), mb(p[17]), p[3])
want = sys.argv[2]
lo, hi = float(sys.argv[3]), float(sys.argv[4])
for top in rows:
    if top[19] == want and lo < mb(top[4]) < hi:
        print(line(top, 0))
        for p in rows:
            if p[2] == top[0] and mb(p[4]) >= 1:
                print(line(p, 1))
                for q in rows:
                    if q[2] == p[0] and mb(q[4]) >= 10: print(line(q, 2))
