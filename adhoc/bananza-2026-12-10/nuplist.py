import sys
sys.path.insert(0, '.')
import nup
f = open(sys.argv[1], 'rb')
sb, pk, dirs, files, ch = nup.parse(f)
pats = [p.lower() for p in sys.argv[2:]]
for k, p in enumerate(pk):
    out = []
    nup.walk(dirs, files, ch, p['root'], '', out)
    n = 0
    for path, i in out:
        low = path.lower()
        if any(q in low for q in pats):
            fl = files[i]; n += 1
            if n <= 60: print(k, path, fl['size'], fl['kept'], fl['codec'])
    print('package', k, hex(p['title']), 'kind', p['kind'], len(out), 'files;', n, 'matched')
