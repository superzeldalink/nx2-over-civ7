# takes files out of the game's package into a data folder (data only; .zs is unpacked when it can be)
import sys, os, re
sys.path.insert(0, '.')
import nup, nx2fit, zs
nupf, out = sys.argv[1], sys.argv[2]
f = open(nupf, 'rb')
toc = nup.parse(f)
paths = nx2fit.files_of(toc)
dicts = None
for pat in sys.argv[3:]:
    rx = re.compile(pat)
    for p in sorted(paths):
        if not rx.search(p): continue
        d = nx2fit.read(f, toc, paths[p])
        name = p.replace('romfs/', '').replace('/', '__')
        if p.endswith('.zs'):
            try:
                if dicts is None:
                    try: dicts = zs.dictionaries(nx2fit.read(f, toc, paths['romfs/Pack/ZsDic.pack.zs']))
                    except Exception as e: dicts = {}; print('no dictionaries:', e)
                d = zs.unpack(d, dicts); name = name[:-3]
            except Exception as e: print('  (kept packed: %s)' % e)
        open(os.path.join(out, name), 'wb').write(d)
        print('%8d %s' % (len(d), name))
