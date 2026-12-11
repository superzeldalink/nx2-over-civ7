"""The compat modules as the loader reads them: each an NSO (its parts as they are, no compression of its own), kept as one
Zstandard frame. From modules.py's images of the console's memory (never relocated: kaiHEN's code stood in for rtld).
    python3 -I mknso.py <cache/compat> <out folder>
Writes compat0.nso.zst (nnCompatTrampoline), compat1.nso.zst (nnCompatThin), compat2.nso.zst (nnCompat): console code,
for the card only (never committed)."""
import json, struct, sys, os, hashlib, site
sys.path.append(site.getusersitepackages())
import zstandard
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
for n, name in enumerate(('nnCompatTrampoline', 'nnCompatThin', 'nnCompat')):
    img = open(os.path.join(src, name + '.img'), 'rb').read()
    lay = json.load(open(os.path.join(src, name + '.json')))
    p = lay['pieces']
    text_off, ro_off, data_off = p[0]['off'], p[1]['off'], p[2]['off']
    text_size, ro_size = p[0]['size'], p[1]['size']
    bss_start, bss_end = lay['bss']
    assert text_off == 0 and ro_off == text_size and data_off == ro_off + ro_size and data_off <= bss_start <= bss_end
    data_size = bss_start - data_off
    bss_size = bss_end - bss_start
    text, ro, data = img[:text_size], img[ro_off:ro_off + ro_size], img[data_off:bss_start]
    assert len(text) == text_size and len(ro) == ro_size and len(data) == data_size
    assert img[4:8] == struct.pack('<I', lay['mod0']) and img[lay['mod0']:lay['mod0'] + 4] == b'MOD0'
    # (the dynamic symbols, as the header says them: relative to the read-only part)
    t, k = {}, lay['dynamic']
    while True:
        tag, val = struct.unpack_from('<qQ', img, k); k += 16
        if tag == 0: break
        t.setdefault(tag, val)
    dynsym_off, dynstr_off, dynstr_size = t[6] - ro_off, t[5] - ro_off, t[10]
    dynsym_size = lay['nsym'] * 24
    assert 0 <= dynsym_off < ro_size and 0 <= dynstr_off < ro_size, (hex(t[6]), hex(t[5]))
    build_id = hashlib.sha256(text + ro + data).digest()[:0x20]  # (none was seen: the console's NSO headers aren't in memory)
    h = bytearray(0x100)
    h[0:4] = b'NSO0'
    file_off = 0x100
    segs = []
    for mem, seg in ((0, text), (ro_off, ro), (data_off, data)):
        segs.append((file_off, mem, len(seg))); file_off += len(seg)
    struct.pack_into('<III', h, 0x10, *segs[0]); struct.pack_into('<I', h, 0x1C, 0)
    struct.pack_into('<III', h, 0x20, *segs[1]); struct.pack_into('<I', h, 0x2C, 0)
    struct.pack_into('<III', h, 0x30, *segs[2]); struct.pack_into('<I', h, 0x3C, bss_size)
    h[0x40:0x60] = build_id
    struct.pack_into('<III', h, 0x60, len(text), len(ro), len(data))
    struct.pack_into('<IIIIII', h, 0x88, 0, 0, dynstr_off, dynstr_size, dynsym_off, dynsym_size)
    nso = bytes(h) + text + ro + data
    z = zstandard.ZstdCompressor(level=19, write_content_size=True, threads=-1).compress(nso)
    path = os.path.join(out, 'compat%d.nso.zst' % n)
    open(path, 'wb').write(z)
    print('%s -> %s: NSO %d bytes (code %x, read-only %x, data %x, bss %x), kept as %d bytes' % (name, path, len(nso), len(text), len(ro), len(data), bss_size, len(z)))
