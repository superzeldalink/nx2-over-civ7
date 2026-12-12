import sys
path = sys.argv[1]
cols = None
for line in open(path, encoding='utf-8', errors='replace'):
    line = line.rstrip('\n')
    if line.startswith('#'): cols = line[2:].split('\t'); continue
    f = line.split('\t')
    if len(f) < 20: continue
    r = dict(zip(cols, f))
    if r['table'] != 'main+23c2ce8': continue
    size = int(r['size']); start = int(r['start'], 16)
    if size < (16 << 20): continue
    w = [int(x, 16) for x in r['words'].split()]
    head, tail = w[4], w[5]
    at = int(r['at'], 16)
    print('%-28s d%s at %x start %x size %8.1f MB  end %x | head %x tail %x | front used %8.1f  back used %8.1f  free %8.1f | seen %s gone %s' % (
        r['name'][:28], r['depth'], at, start, size / 2**20, start + size, head, tail, (head - start) / 2**20, (start + size - tail) / 2**20, (tail - head) / 2**20, r['seen'], r['gone']))
