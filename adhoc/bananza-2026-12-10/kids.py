import sys
path = sys.argv[1]; lo = int(sys.argv[2], 16); hi = int(sys.argv[3], 16)
cols = None; out = []
for line in open(path, encoding='utf-8', errors='replace'):
    line = line.rstrip('\n')
    if line.startswith('#'):
        if '\t' in line: cols = line[2:].split('\t')
        else: print(line)
        continue
    f = line.split('\t')
    if len(f) < 20: 
        if f and f[0]: print('short row:', line[:100])
        continue
    r = dict(zip(cols, f))
    st = int(r['start'], 16); sz = int(r['size'])
    if lo <= st < hi:
        out.append((st, sz, r))
out.sort(key=lambda t: (t[0], -t[1]))
for st, sz, r in out:
    print('d%s start %x size %9.2f MB end %x kind %-5s seen %s gone %s free %s hole %s  %s' % (r['depth'], st, sz / 2**20, st + sz, r['kind'], r['seen'], r['gone'], r['free now'], r['hole now'], r['name'][:44]))
