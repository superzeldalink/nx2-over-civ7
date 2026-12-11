"""Where a module calls named imports (through its PLT), and which fields of the returned pointer the next instructions read.
    python3 -I uses.py <image> <layout.json> <symbol substring>..."""
import struct, sys, json, re, site
sys.path.append(site.getusersitepackages())
import capstone
img = open(sys.argv[1], 'rb').read(); lay = json.load(open(sys.argv[2]))
t, k = {}, lay['dynamic']
while True:
    tag, val = struct.unpack_from('<qQ', img, k); k += 16
    if tag == 0: break
    t.setdefault(tag, val)
symtab, strtab = t[6], t[5]
got = {}
for k in range(0, t.get(2, 0), 24):
    off, info, add = struct.unpack_from('<QQq', img, t[23] + k)
    si = info >> 32; st = struct.unpack_from('<I', img, symtab + 24 * si)[0]
    e = img.find(b'\0', strtab + st); got[off] = img[strtab + st:e].decode()
text = img[:lay['pieces'][0]['size']]
stubs = {}
for i in range(0, len(text) - 8, 4):
    w0, w1 = struct.unpack_from('<II', text, i)
    if (w0 & 0x9f00001f) == 0x90000010 and (w1 & 0xffc003ff) == 0xf9400211:
        immlo, immhi = (w0 >> 29) & 3, (w0 >> 5) & 0x7ffff
        page = (i & ~0xfff) + (((immhi << 2) | immlo) << 12)
        o = ((w1 >> 10) & 0xfff) * 8
        if page + o in got: stubs[i] = got[page + o]
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
for want in sys.argv[3:]:
    targets = {a: n for a, n in stubs.items() if want in n}
    fields = {}
    ncalls = 0
    for i in range(0, len(text), 4):
        w = struct.unpack_from('<I', text, i)[0]
        if w >> 26 != 0b100101: continue
        imm = w & 0x3ffffff
        if imm >> 25: imm -= 1 << 26
        if i + imm * 4 not in targets: continue
        ncalls += 1
        regs = {'x0'}
        for ins in md.disasm(text[i + 4:i + 4 + 4 * 40], i + 4):
            m = re.match(r'(mov) (x\d+), (x\d+)$', ins.mnemonic + ' ' + ins.op_str)
            if m and m.group(3) in regs: regs.add(m.group(2))
            m = re.match(r'(ldr|ldrb|ldrh|ldrsw|ldp|ldur|ldrsb|ldrsh) ([wx]\d+)(?:, [wx]\d+)?, \[(x\d+)(?:, #(0x[0-9a-f]+|-?\d+))?\]', ins.mnemonic + ' ' + ins.op_str)
            if m and m.group(3) in regs:
                fields.setdefault(int(m.group(4) or '0', 0), set()).add(ins.mnemonic + ('' if m.group(2)[0] == 'x' else '(w)'))
            if ins.mnemonic in ('bl', 'blr', 'ret', 'retab', 'b') and ins.address > i + 4: 
                if ins.mnemonic != 'bl' or len(regs) == 1: pass
            if ins.mnemonic in ('ret', 'retab'): break
            # (the register is overwritten: stop following it)
            m = re.match(r'\w+ (x\d+|w\d+),', ins.mnemonic + ' ' + ins.op_str)
            if m and ins.mnemonic not in ('str', 'stp', 'strb', 'strh', 'cmp', 'cbz', 'cbnz', 'tbz', 'tbnz') and 'x' + m.group(1)[1:] in regs and not ins.mnemonic.startswith('ld'):
                if ins.mnemonic != 'mov': regs.discard('x' + m.group(1)[1:])
    print('%s: %d calls; fields read after: %s' % (want, ncalls, ', '.join('+%x %s' % (o, '/'.join(sorted(v))) for o, v in sorted(fields.items()))))
