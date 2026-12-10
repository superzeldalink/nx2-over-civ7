import struct, sys, lz4.block
d = open(sys.argv[1], 'rb').read()
out = sys.argv[2]
assert d[:4] == b'PFS0'
n, strsz = struct.unpack_from('<II', d, 4)
base = 0x10 + n * 0x18 + strsz
for i in range(n):
    off, size, nameoff = struct.unpack_from('<QQI', d, 0x10 + i * 0x18)
    name = d[0x10 + n * 0x18 + nameoff:].split(b'\0')[0].decode('ascii', 'replace')
    print(name, size)
    if name == 'main':
        nso = d[base + off: base + off + size]
        assert nso[:4] == b'NSO0'
        flags = struct.unpack_from('<I', nso, 0xC)[0]
        img = bytearray()
        for s in range(3):
            foff, moff, msize = struct.unpack_from('<III', nso, 0x10 + s * 0x10)
            fsize = struct.unpack_from('<I', nso, 0x60 + s * 4)[0]
            raw = nso[foff:foff + fsize]
            if flags >> s & 1:
                raw = lz4.block.decompress(raw, uncompressed_size=msize)
            print(' seg', s, hex(moff), hex(msize))
            if len(img) < moff: img += b'\0' * (moff - len(img))
            img[moff:moff + msize] = raw
        print(' bss', hex(struct.unpack_from('<I', nso, 0x3C)[0]))
        open(out, 'wb').write(img)
