"""exports.py <image> [name part...]: the functions a module gives to others, and where each is."""
import struct, sys


def exports(img):
    mod = struct.unpack_from('<I', img, 4)[0]
    dyn = mod + struct.unpack_from('<i', img, mod + 4)[0]
    tags = {}
    while True:
        tag, val = struct.unpack_from('<qQ', img, dyn)
        if tag == 0: break
        tags.setdefault(tag, val)
        dyn += 16
    symtab, strtab, strsz = tags[6], tags[5], tags[10]
    out = {}
    n = (strtab - symtab) // 24 if strtab > symtab else 0
    for i in range(1, n):
        st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', img, symtab + 24 * i)
        if st_shndx and st_value and st_name < strsz:
            out[img[strtab + st_name:img.index(b'\0', strtab + st_name)].decode('latin-1')] = (st_value, st_size)
    return out


if __name__ == '__main__':
    ex = exports(open(sys.argv[1], 'rb').read())
    for n in sorted(ex):
        if len(sys.argv) < 3 or any(p in n for p in sys.argv[2:]): print('%8x %6x %s' % (ex[n][0], ex[n][1], n))
