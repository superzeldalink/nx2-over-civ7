import sys, json
sys.path.insert(0, '.')
sys.path.insert(0, 'oot-heapdef')
import nup, extract, zs, byml
NUP = 'games/Donkey Kong Bananza [040074A01BF12000][v458752].nup'
f = open(NUP, 'rb'); toc = nup.parse(f)
dicts = None
for want in sys.argv[1:]:
    data = extract.read(f, toc, 0, want)
    if data is None: print('not found', want); continue
    if data[:4] == b'\x28\xb5\x2f\xfd':
        if zs.frame_dict_id(data) and dicts is None:
            dicts = zs.dictionaries(extract.read(f, toc, 0, 'romfs/Pack/ZsDic.pack.zs'))
        data = zs.unpack(data, dicts)
    out = 'rom/' + want.replace('/', '_')
    open(out, 'wb').write(data)
    try:
        j = byml.load(data)
        open(out + '.json', 'w').write(json.dumps(j, indent=1, ensure_ascii=False))
        print(want, len(data), 'bytes ->', out + '.json')
    except Exception as e:
        print(want, len(data), 'bytes; not read as BYML:', e)
