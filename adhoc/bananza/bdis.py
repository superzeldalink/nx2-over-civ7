import sys, struct
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
IMG = 'cache/040074a01bf12000/main.img'
d = open(IMG, 'rb').read()
RO0, RO1, END = 0x1b7f000, 0x21f9000, len(d)
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
def cstr(t):
    if not (RO0 <= t < RO1): return None
    e = d.find(b'\0', t)
    s = d[t:e]
    if 1 < len(s) < 90 and all(32 <= c < 127 for c in s): return s.decode()
    return None
def dis(at, n):
    pages = {}
    for i in md.disasm(d[at:at + n], at):
        note = ''
        w = struct.unpack_from('<I', d, i.address)[0]
        if i.mnemonic == 'adrp':
            rd = w & 31
            imm = (((w >> 5) & 0x7FFFF) << 2) | ((w >> 29) & 3)
            if imm & (1 << 20): imm -= 1 << 21
            pages[rd] = (i.address & ~0xFFF) + (imm << 12)
        elif i.mnemonic == 'add' and (w & 0xFFC00000) == 0x91000000:
            rn = (w >> 5) & 31
            if rn in pages:
                t = pages[rn] + ((w >> 10) & 0xFFF)
                s = cstr(t)
                note = '   ; %x%s' % (t, ' "%s"' % s if s else '')
        elif i.mnemonic in ('ldr', 'ldrsw', 'ldrb', 'ldrh') and (w & 0x3B000000) == 0x39000000:
            rn = (w >> 5) & 31
            if rn in pages:
                size = w >> 30
                t = pages[rn] + (((w >> 10) & 0xFFF) << size)
                if t + 8 <= END:
                    v = struct.unpack_from('<Q', d, t)[0]
                    s = cstr(v) if RO0 <= v < RO1 else None
                    note = '   ; [%x] = %x%s' % (t, v if size == 3 else v & 0xFFFFFFFF, ' "%s"' % s if s else '')
        print('%8x  %-7s %s%s' % (i.address, i.mnemonic, i.op_str, note))
if __name__ == '__main__':
    dis(int(sys.argv[1], 16), int(sys.argv[2], 16))
