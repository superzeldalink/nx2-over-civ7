# python3 sym.py <image> <regex> [bytes]: disassemble every export whose name matches
import sys, re
sys.path.insert(0, '.')
import imports, exports
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
img = open(sys.argv[1], 'rb').read()
want = re.compile(sys.argv[2]); n = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x80
slots, stubs = imports.imports(img)
by = dict((v, k) for k, v in stubs.items())
exs = exports.exports(img)
ex = dict((v[0], k) for k, v in exs.items())
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
for name, v in sorted(exs.items()):
    if not want.search(name): continue
    at = v[0]
    print('==== %s at %x' % (name, at))
    for i in md.disasm(img[at:at + n], at):
        note = ''
        if i.mnemonic in ('bl', 'b'):
            t = int(i.op_str.lstrip('#'), 16)
            note = '   ; ' + (by.get(t) or ex.get(t) or '')
        print('%8x  %-7s %s%s' % (i.address, i.mnemonic, i.op_str, note))
        if i.mnemonic in ('ret', 'retab', 'retaa') : break
