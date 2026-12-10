import sys, re
for p in sys.argv[1:]:
    ls = open(p, encoding='utf-8', errors='replace').read().split('\n')
    print('=====', p.split('/')[-1], len(ls), 'lines')
    for l in ls:
        if 'table of heaps' in l or 'told' in l.lower()[:60] or 'SetHeapSize' in l: print('  ', l[:260])
    thr = [l for l in ls if re.search(r'thread \d+', l)]
    print('  last thread lines:', [re.search(r'thread (\d+)', l).group(1) for l in thr[-8:]])
    w = [l for l in ls if '[watch]' in l]
    print('  watch lines', len(w), '| last:', w[-1][:160] if w else None)
    for l in ls[-7:]: print('  >', l[:200])
