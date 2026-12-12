import sys, re, collections
p = 'logs/nx2-flow/0400486024dec000/' + sys.argv[1]
kinds = collections.Counter(); ex = {}
n = 0
for i, line in enumerate(open(p, encoding='utf-8', errors='replace'), 1):
    if not line.startswith('[nvn]'): continue
    n += 1
    k = re.sub(r'[0-9a-f]{6,}', 'X', line)
    k = re.sub(r'\d+', 'N', k)[:70]
    kinds[k] += 1
    ex.setdefault(k, (i, line.rstrip()[:260]))
print(n, 'nvn lines')
for k, c in kinds.most_common(40): print(c, '|', ex[k][0], ex[k][1])
