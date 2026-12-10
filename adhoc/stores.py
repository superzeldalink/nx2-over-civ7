import sys
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
img = open(sys.argv[1], 'rb').read()
lo, hi = int(sys.argv[2], 16), int(sys.argv[3], 16)
want = sys.argv[4:]
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
md.skipdata = True
for i in md.disasm(img[lo:hi], lo):
    if i.mnemonic.startswith(('str', 'stp', 'ldr', 'ldp', 'add')) and any(('#' + w + ']') in i.op_str or i.op_str.endswith('#' + w) for w in want):
        print('%8x  %-6s %s' % (i.address, i.mnemonic, i.op_str))
