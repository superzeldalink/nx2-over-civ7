import sys
path = sys.argv[1]; pat = sys.argv[2] if len(sys.argv) > 2 else ''
minmb = float(sys.argv[3]) if len(sys.argv) > 3 else 0
cols = None; n = 0
for line in open(path, encoding='utf-8', errors='replace'):
    line = line.rstrip('\n')
    if line.startswith('#'): cols = line[2:].split('\t'); continue
    f = line.split('\t')
    if len(f) < 20: continue
    r = dict(zip(cols, f)); n += 1
    try: mb = int(r['size']) / 1048576
    except ValueError: continue
    if (pat in r['name']) and mb >= minmb:
        print('%-44s d%s size %8.1f free %8.1f least %8.1f looks %s seen %s gone %s at %s parent %s kind %s' % (r['name'][:44], r['depth'], mb, int(r['free now'])/1048576, int(r['free least'])/1048576, r['looks'], r['seen'], r['gone'], r['at'], r['parent'], r['kind']))
print('rows', n)
