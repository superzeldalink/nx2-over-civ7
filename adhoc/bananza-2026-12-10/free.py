import sys
path = sys.argv[1]; maxd = int(sys.argv[2]); minmb = float(sys.argv[3])
cols = None
for line in open(path, encoding='utf-8', errors='replace'):
    line = line.rstrip('\n')
    if line.startswith('#'):
        if '\t' in line: cols = line[2:].split('\t')
        continue
    f = line.split('\t')
    if len(f) < 20: continue
    r = dict(zip(cols, f))
    d = int(r['depth']); sz = int(r['size'])
    if d > maxd or sz < minmb * 2**20: continue
    m = lambda k: '%8.1f' % (int(r[k]) / 2**20)
    print('%s%-34s %8.1f MB %-5s free now %s hole now %s | free least %s hole least %s | blocks %6s seen %3s gone %s looks %s' % (
        '  ' * d, r['name'][:34], sz / 2**20, r['kind'], m('free now'), m('hole now'), m('free least'), m('hole least'), r['blocks'], r['seen'], r['gone'], r['looks']))
