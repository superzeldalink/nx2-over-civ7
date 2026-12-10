"""imports.py <image> [name part...]: the functions a module takes from others, and where its code calls each through (its PLT stub).
The image is an NSO's memory image (unnso.py)."""
import struct, sys


def imports(img):
    mod = struct.unpack_from('<I', img, 4)[0]
    assert img[mod:mod + 4] == b'MOD0', 'no MOD0'
    dyn = mod + struct.unpack_from('<i', img, mod + 4)[0]
    tags = {}
    while True:
        tag, val = struct.unpack_from('<qQ', img, dyn)
        if tag == 0: break
        tags.setdefault(tag, val)
        dyn += 16
    symtab, strtab = tags[6], tags[5]
    def name(i):
        st_name = struct.unpack_from('<I', img, symtab + 24 * i)[0]
        return img[strtab + st_name:img.index(b'\0', strtab + st_name)].decode('latin-1')
    slots = {}
    for table, size in ((tags.get(23), tags.get(2)), (tags.get(7), tags.get(8))):   # JMPREL, RELA
        if not table: continue
        for k in range(size // 24):
            off, info, add = struct.unpack_from('<QQq', img, table + 24 * k)
            if info & 0xFFFFFFFF in (1026, 1025, 257) and info >> 32: slots[off] = name(info >> 32)
    # a PLT stub: adrp x16, page; ldr x17, [x16, #lo]; add x16, x16, #lo; br x17
    stubs = {}
    for at in range(0, len(img) - 16, 4):
        a, b, c, d = struct.unpack_from('<4I', img, at)
        if d != 0xD61F0220 or (a & 0x9F00001F) != 0x90000010 or (b & 0xFFC003FF) != 0xF9400211: continue
        imm = ((a >> 5 & 0x7FFFF) << 2 | a >> 29 & 3)
        if imm & 1 << 20: imm -= 1 << 21
        slot = (at & ~0xFFF) + (imm << 12) + (b >> 10 & 0xFFF) * 8
        if slot in slots: stubs[slots[slot]] = at
    return slots, stubs


if __name__ == '__main__':
    img = open(sys.argv[1], 'rb').read()
    slots, stubs = imports(img)
    for n in sorted(set(slots.values())):
        if len(sys.argv) < 3 or any(p in n for p in sys.argv[2:]):
            print('%8s %s' % ('%x' % stubs[n] if n in stubs else '-', n))
