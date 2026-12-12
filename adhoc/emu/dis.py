"""dis.py <main.img> <hex offset> [count]: the instructions at a place in the game's main module (an unpacked memory image)."""
import site, sys
sys.path.append(site.getusersitepackages())  # (capstone is a user package; -I leaves the user site out)
import capstone
d = open(sys.argv[1], 'rb').read()
at = int(sys.argv[2], 16); n = int(sys.argv[3]) if len(sys.argv) > 3 else 16
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
for i in md.disasm(d[at:at + 4 * n], at):
    print('main+%x  %-8s %s' % (i.address, i.mnemonic, i.op_str))
