"""actors.py <folder of one run> ... : for each look of each run, the actors' heap: its size, the heaps in it, how far they reach,
and whether the reading was torn (then its figures are not to be trusted)."""
import glob, os, sys
MB = 1 << 20
def rows(p):
    cols, out, head = None, [], {}
    for l in open(p, errors='replace').read().split('\n'):
        if l.startswith('# at'): cols = l[2:].split('\t'); continue
        if not cols:
            w = l.split()
            if w: head[w[0]] = w[1:]
            continue
        if l and l[0] != '#':
            f = l.split('\t')
            if len(f) >= len(cols): out.append(dict(zip(cols, f)))
    return head, out
for top in sys.argv[1:]:
    print('==', os.path.basename(top.rstrip('/')))
    for d in sorted(glob.glob(top + '/look-*')):
        p = d + '/heaps.txt'
        if not os.path.exists(p): print('  %s: no reading' % os.path.basename(d)); continue
        head, rs = rows(p)
        torn = head.get('looks', ['?', 'torn', '?'])[2]
        live = [r for r in rs if r['gone'] == '0']
        ai = [r for r in live if r['name'] == 'ActorInstanceHeap']
        if not ai: print('  %s: %d heaps, no ActorInstanceHeap%s' % (os.path.basename(d), len(live), ' (TORN)' if torn != '0' else '')); continue
        a = ai[0]; lo = int(a['start'], 16)
        kids = [r for r in live if r['parent'] == a['at']]
        far = max((int(r['start'], 16) + int(r['size']) for r in kids), default=lo) - lo
        print('  %s: %4d heaps%s; ActorInstanceHeap %d MB: %4d heaps, %.1f MB in them, the furthest ends %.1f MB in' %
              (os.path.basename(d), len(live), ' (TORN)' if torn != '0' else '', int(a['size']) // MB, len(kids), sum(int(r['size']) for r in kids) / MB, far / MB))
