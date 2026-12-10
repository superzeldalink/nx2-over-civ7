import sys
p = 'logs/nx2-flow/0400486024dec000/heaps.txt'
rows = []
for line in open(p, encoding='utf-8', errors='replace'):
    if line.startswith('#'):
        if 'depth' in line or 'fresh' in line: print(line.rstrip()[:300])
        continue
    f = line.rstrip('\n').split('\t')
    if len(f) < 20: continue
    try: size = int(f[4]); gone = f[8]; free_least = int(f[11]); fresh = int(f[17]); depth = int(f[1])
    except ValueError: continue
    if gone == '0' and free_least >= 8 << 20: rows.append((free_least, fresh, size, depth, f[19], f[2]))
for fl, fr, size, depth, name, parent in sorted(rows, reverse=True):
    print('%7.1f MB free at the least, %7.1f never written, of %7.1f MB  depth %d  %s' % (fl / 1048576, fr / 1048576, size / 1048576, depth, name))
