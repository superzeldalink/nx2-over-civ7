import sys, struct
sys.path.insert(0, '.')
import imports, exports
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
img = open(sys.argv[1], 'rb').read()
at = int(sys.argv[2], 16); n = int(sys.argv[3], 16)
slots, stubs = imports.imports(img)
by = dict((v, k) for k, v in stubs.items())
ex = dict((v[0], k) for k, v in exports.exports(img).items())
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
for i in md.disasm(img[at:at + n], at):
    note = ''
    if i.mnemonic in ('bl', 'b'):
        t = int(i.op_str.lstrip('#'), 16)
        note = '   ; ' + (by.get(t) or ex.get(t) or '')
    print('%8x  %-7s %s%s' % (i.address, i.mnemonic, i.op_str, note))
