import sys
path = sys.argv[1]
maxdepth = int(sys.argv[2]) if len(sys.argv) > 2 else 99
minmb = float(sys.argv[3]) if len(sys.argv) > 3 else 0
head = []; rows = []
for line in open(path, encoding='utf-8', errors='replace'):
    line = line.rstrip('\n')
    if line.startswith('#'):
        cols = line[2:].split('\t'); continue
    f = line.split('\t')
    if len(f) < 20:
        head.append(line); continue
    rows.append(dict(zip(cols, f)))
for h in head: print(h)
kids = {}
for r in rows:
    kids.setdefault(r['parent'], []).append(r)
def mb(x): return int(x) / 1048576
def show(r, d):
    if d > maxdepth: return
    if mb(r['size']) >= minmb or d <= 1:
        print('%s%-34s size %8.1f  free now %8.1f hole %8.1f  free least %8.1f  looks %s seen %s gone %s  start %s  kind %s' % ('  ' * d, r['name'][:34], mb(r['size']), mb(r['free now']), mb(r['hole now']), mb(r['free least']), r['looks'], r['seen'], r['gone'], r['start'], r['kind']))
    for k in sorted(kids.get(r['at'], []), key=lambda k: int(k['start'], 16)):
        show(k, d + 1)
for r in rows:
    if r['parent'] == '0':
        show(r, 0)
