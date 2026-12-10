import sys
path, name, mind = sys.argv[1], sys.argv[2], float(sys.argv[3])
cols = None; rows = []
for line in open(path, encoding='utf-8', errors='replace'):
    line = line.rstrip('\n')
    if line.startswith('#'):
        if '\t' in line: cols = line[2:].split('\t')
        continue
    f = line.split('\t')
    if len(f) < 20: continue
    rows.append(dict(zip(cols, f)))
top = [r for r in rows if r['name'] == name][-1]
lo = int(top['start'], 16); hi = lo + int(top['size'])
sel = [r for r in rows if lo <= int(r['start'], 16) < hi and int(r['size']) >= mind * 2**20 and r['gone'] == '0']
sel.sort(key=lambda r: (int(r['start'], 16), -int(r['size'])))
tot = 0
for r in sel:
    d = int(r['depth']) - int(top['depth'])
    if d == 1: tot += int(r['size'])
    print('%s%-44s %8.1f MB %-5s free %8.1f least %8.1f blocks %s' % ('  ' * d, r['name'][:44], int(r['size']) / 2**20, r['kind'], int(r['free now']) / 2**20, int(r['free least']) / 2**20, r['blocks']))
print('direct children listed: %.1f MB of %.1f' % (tot / 2**20, int(top['size']) / 2**20))
