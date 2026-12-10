import struct, sys
for p in sys.argv[1:]:
    d = open(p, 'rb').read()
    if d[:4] != b'NSO0': print(p, 'not NSO', len(d)); continue
    flags = struct.unpack_from('<I', d, 0xc)[0]
    segs = [struct.unpack_from('<III', d, 0x10 + i*0x10) for i in range(3)]
    bss = struct.unpack_from('<I', d, 0x3c)[0]
    bid = d[0x40:0x60].hex()[:16]
    print(f"{p}: {len(d)} bytes flags {flags:#x} text/ro/data mem sizes {[hex(s[2]) for s in segs]} bss {bss:#x} build id {bid}")
