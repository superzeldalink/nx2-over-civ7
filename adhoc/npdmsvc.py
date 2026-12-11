import sys, struct, site
sys.path.append(site.getusersitepackages())
sys.path.insert(0, '.')
import nup, nx2fit
def services(d):
    aci_off, aci_size, acid_off, acid_size = struct.unpack_from('<IIII', d, 0x70)
    if d[acid_off + 0x200:acid_off + 0x204] != b'ACID':
        print('   (layout: META %d bytes, ACI0 at %x %s, ACID at %x %r)' % (len(d), aci_off, d[aci_off:aci_off + 4], acid_off, d[acid_off:acid_off + 4]))
        aci = d.find(b'ACI0'); so, ss = struct.unpack_from('<II', d, aci + 0x28); acid_off = aci
    else:
        so, ss = struct.unpack_from('<II', d, acid_off + 0x228)
    out, p = [], acid_off + so
    while p < min(acid_off + so + ss, len(d)):
        c = d[p]; n = (c & 7) + 1
        out.append(('serves:' if c & 0x80 else '') + d[p + 1:p + 1 + n].decode('ascii', 'replace')); p += 1 + n
    return out
for path in sys.argv[1:]:
    f = open(path, 'rb'); toc = nup.parse(f); paths = nx2fit.files_of(toc)
    fl = toc[3][paths['exefs/main.npdm'][1]]
    f.seek(fl['at']); raw = f.read(fl['kept'])
    if fl['codec'] == 1:
        import zstandard; raw = zstandard.ZstdDecompressor().decompressobj().decompress(raw)
    assert raw[:4] == b'META', raw[:8]
    s = services(raw)
    print(path.rsplit('/', 1)[-1][:46], '| titles:', [hex(t.get('title', 0)) for t in toc[1]])
    print('   graphics/streaming:', [x for x in s if x.startswith(('nv', 'stpl', 'vi', 'ngc', 'ounce', 'gpu'))], '| all', len(s))
