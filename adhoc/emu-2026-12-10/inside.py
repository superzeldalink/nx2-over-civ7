"""inside.py <heaps.txt> <name>: the live heaps made directly in the heap called <name>: how many, their sizes added up, the
furthest end from the heap's start, and the larger ones."""
import sys
rows = []
for line in open(sys.argv[1], encoding='utf-8', errors='replace'):
    f = line.rstrip('\n').split('\t')
    if line.startswith('#') or len(f) < 19: continue
    try:
        if int(f[8]): continue
        rows.append(dict(at=f[0], parent=f[2], start=int(f[3], 16), size=int(f[4]), name=f[-1], kind=f[6]))
    except ValueError: continue
MB = 1 << 20
for h in [r for r in rows if r['name'] == sys.argv[2]]:
    kids = [r for r in rows if r['parent'] == h['at']]
    far = max((r['start'] + r['size'] - h['start'] for r in kids), default=0)
    print('%s %.1f MB: %d heaps in it, %.1f MB, the furthest ends at %.1f MB' % (h['name'], h['size'] / MB, len(kids),
          sum(r['size'] for r in kids) / MB, far / MB))
    for r in sorted(kids, key=lambda r: -r['size'])[:12]:
        print('   %-40s %8.1f MB  %s' % (r['name'], r['size'] / MB, r['kind']))
