# compares the heap readings of several runs: how far the scene's loading got in each (data only)
import sys, re, hashlib
from collections import Counter
def load(p):
    raw = open(p, 'rb').read()
    lines = raw.decode('utf-8', 'replace').split('\n')
    cols = None; rows = []; head = []
    for l in lines:
        if l.startswith('# at'): cols = l[2:].split('\t'); continue
        if l.startswith('#'): head.append(l); continue
        if not cols or not l: continue
        f = l.split('\t')
        if len(f) >= len(cols): rows.append(dict(zip(cols, f)))
    return rows, head, hashlib.sha1(raw).hexdigest()[:8]
for p in sys.argv[1:]:
    rows, head, h = load(p)
    looks = max(int(r['seen']) for r in rows)
    live = [r for r in rows if r['gone'] == '0']
    print('== %s  (%s) rows %d live %d looks %d' % (p.split('new/')[-1], h, len(rows), len(live), looks))
    for l in head[:3]: print('   ' + l[:200])
    def show(rx, n=12):
        m = [r for r in rows if re.search(rx, r['name'])]
        print('   %-22s %s' % (rx[:22], '; '.join('%s %dK seen %s%s' % (r['name'][-34:], int(r['size']) >> 10, r['seen'], ' gone' if r['gone'] == '1' else '') for r in m[:n]) or '-'))
    show(r'^Player'); show(r'PouchPlayer|Tapestry|CollectMenu|3DUICamera'); show(r'LoadingFade|EventFade|OpeningTitle|MessageDemo|DemoNickname|Title_00')
    show(r'Dm_Title|Dm_Kokiri|Opening', 8); show(r'Npc_Navi|Dm_Npc_Base|Npc_Kokiri_Saria', 6)
    c = Counter(int(r['seen']) for r in live)
    young = sorted(c.items())[:8]
    print('   youngest live heaps (looks there:count): ' + ' '.join('%d:%d' % kv for kv in young))
    y = sorted(live, key=lambda r: int(r['seen']))[:10]
    print('   the 10 youngest: ' + ', '.join('%s(%s)' % (r['name'][-30:], r['seen']) for r in y))
