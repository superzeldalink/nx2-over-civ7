import struct, sys
d = open('cache/040074a01bf12000/main.img', 'rb').read()
CODE_END = 0x1b7e460
makers = {0x202024: 'exp', 0x64cebc: 'exp', 0x401c40: 'unit', 0x401920: 'sep', 0x401660: 'sep', 0x3f52f8: 'fixed', 0x1fe180: 'frame', 0x6bd830: 'frame-clamped'}
def u32(a): return struct.unpack_from('<I', d, a)[0]
def cstr(a):
    e = d.find(b'\0', a, a + 80)
    s = d[a:e]
    try: s = s.decode('ascii')
    except Exception: return None
    return s if len(s) >= 3 and all(32 <= ord(c) < 127 for c in s) else None
for a in range(0, CODE_END, 4):
    w = u32(a)
    if (w & 0xFC000000) not in (0x94000000, 0x14000000): continue
    off = w & 0x3FFFFFF
    if off & 0x2000000: off -= 0x4000000
    t = a + off * 4
    if t not in makers: continue
    names = []; consts = []
    reg = {}
    for b in range(max(0, a - 4 * 40), a, 4):
        x = u32(b)
        if (x & 0x9F000000) == 0x90000000:  # adrp
            imm = ((x >> 5) & 0x7FFFF) << 2 | ((x >> 29) & 3)
            if imm & 0x100000: imm -= 0x200000
            reg[x & 31] = ((b >> 12) + imm) << 12
        elif (x & 0xFFC00000) == 0x91000000:  # add imm
            rn = (x >> 5) & 31
            if rn in reg:
                s = cstr(reg[rn] + ((x >> 10) & 0xFFF))
                if s: names.append(s)
        elif (x & 0x7F800000) == 0x52800000:  # movz
            sh = ((x >> 21) & 3) * 16
            v = ((x >> 5) & 0xFFFF) << sh
            if v >= 0x100000: consts.append('%.1f MB (w%d)' % (v / 2**20, x & 31))
        elif (x & 0x7F800000) == 0x72800000 and ((x >> 21) & 3) == 1:  # movk lsl16
            v = ((x >> 5) & 0xFFFF) << 16
            consts.append('+%.1f MB (w%d)' % (v / 2**20, x & 31))
    print('%7x -> %-14s names %s consts %s' % (a, makers[t], names[-2:], consts[-3:]))
