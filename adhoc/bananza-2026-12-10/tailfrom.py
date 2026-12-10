import sys, re
ls = open(sys.argv[1], encoding='utf-8', errors='replace').read().split('\n')
start = 0
for i, l in enumerate(ls):
    if re.search(sys.argv[2], l): start = i
print('from line', start + 1, 'of', len(ls))
prev = None; rep = 0
for l in ls[start:]:
    k = re.sub(r'[0-9a-f]{4,}', '#', l)[:70]
    if k == prev: rep += 1; continue
    if rep: print('      ... %d more alike' % rep); rep = 0
    prev = k
    print(l[:230])
if rep: print('      ... %d more alike' % rep)
