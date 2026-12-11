"""Disassemble functions of a module image by symbol name (capstone), with adrp/add/ldr targets and calls named.
    python3 -I dis.py <image> <layout.json or MOD0 image> <symbol substring>... [--n 60]"""
import struct, sys, json, site, re
sys.path.append(site.getusersitepackages())
import capstone
img = open(sys.argv[1], 'rb').read()
args = [a for a in sys.argv[2:] if not a.startswith("--")]
N = int(sys.argv[sys.argv.index('--n') + 1]) if '--n' in sys.argv else 60
if '--n' in sys.argv: args.remove(sys.argv[sys.argv.index('--n') + 1])
mod0 = struct.unpack_from('<I', img, 4)[0]
dyn = mod0 + struct.unpack_from('<i', img, mod0 + 4)[0]
t, k = {}, dyn
while True:
    tag, val = struct.unpack_from('<qQ', img, k); k += 16
    if tag == 0: break
    t.setdefault(tag, val)
symtab, strtab = t[6], t[5]
n = struct.unpack_from('<I', img, t[4] + 4)[0] if 4 in t else (strtab - symtab) // 24
syms, byaddr = {}, {}
for i in range(1, n):
    st_name, info, other, shndx, value, size = struct.unpack_from('<IBBHQQ', img, symtab + 24 * i)
    e = img.find(b'\0', strtab + st_name); nm = img[strtab + st_name:e].decode()
    syms[nm] = (shndx, value, size, i)
    if shndx: byaddr[value] = nm
# PLT: JMPREL entries -> GOT place -> symbol
plt_got = {}
if 23 in t:
    for k in range(0, t[2], 24):
        off, info, add = struct.unpack_from('<QQq', img, t[23] + k)
        si = info >> 32
        st_name = struct.unpack_from('<I', img, symtab + 24 * si)[0]
        e = img.find(b'\0', strtab + st_name); plt_got[off] = img[strtab + st_name:e].decode()
glob = {}
for k in range(0, t.get(8, 0), 24):
    off, info, add = struct.unpack_from('<QQq', img, t[7] + k)
    if info & 0xffffffff in (1025, 257):
        si = info >> 32; st_name = struct.unpack_from('<I', img, symtab + 24 * si)[0]
        e = img.find(b'\0', strtab + st_name); glob[off] = img[strtab + st_name:e].decode()
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
def stub_target(a):   # a PLT stub: adrp x16; ldr x17,[x16,#o]; add; br x17
    ins = list(md.disasm(img[a:a + 16], a))
    if len(ins) >= 2 and ins[0].mnemonic == 'adrp' and ins[1].mnemonic == 'ldr':
        page = int(ins[0].op_str.split('#')[1], 16)
        m = re.search(r'#(0x[0-9a-f]+|\d+)\]', ins[1].op_str)
        if not m or ins[1].op_str.split(',')[0] != 'x17': return None
        return plt_got.get(page + int(m.group(1), 0))
for want in args:
    for nm in sorted(s for s in syms if want in s and syms[s][0]):
        sh, v, sz, i = syms[nm]
        print('==', nm, hex(v), hex(sz))
        regs = {}
        for ins in md.disasm(img[v:v + max(sz, 4 * N)][:4 * N], v):
            note = ''
            ops = ins.op_str
            if ins.mnemonic == 'adrp':
                r = ops.split(',')[0]; regs[r] = int(ops.split('#')[1], 16)
            elif ins.mnemonic in ('add', 'ldr', 'str', 'ldrb', 'strb', 'ldp', 'stp', 'ldrsw') and '#' in ops:
                m = re.search(r'\[(x\d+), #(0x[0-9a-f]+|\d+)\]', ops) or re.search(r'^(?:x|w)\d+, (x\d+), #(0x[0-9a-f]+|\d+)$', ops)
                if m and m.group(1) in regs:
                    a = regs[m.group(1)] + int(m.group(2), 0)
                    note = ' ; @%x%s%s' % (a, ' ' + byaddr[a] if a in byaddr else '', ' GOT->' + glob[a] if a in glob else '')
            elif ins.mnemonic == 'bl' or ins.mnemonic == 'b':
                a = int(ops.split('#')[1], 16)
                note = ' ; ' + (byaddr.get(a) or ('plt:' + str(stub_target(a))))
            print('  %x: %s %s%s' % (ins.address, ins.mnemonic, ops, note))
            if ins.mnemonic == 'ret' and sz and ins.address >= v + sz - 4: break
