import sys, struct
sys.path.insert(0, '.')
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
img = open(sys.argv[1], 'rb').read()
at = int(sys.argv[2], 16); n = int(sys.argv[3], 16)
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
def cstr(a):
    if 0 <= a < len(img):
        e = img.find(b'\0', a)
        s = img[a:e]
        if 3 <= len(s) <= 80 and all(0x20 <= c < 0x7f or c >= 0x80 for c in s):
            try: return s.decode('utf-8')
            except Exception: return None
    return None
page = {}
for i in md.disasm(img[at:at + n], at):
    note = ''
    if i.mnemonic == 'adrp':
        r, v = i.op_str.split(', ')
        page[r] = int(v.lstrip('#'), 16)
    elif i.mnemonic == 'add' and i.op_str.count(',') == 2:
        d, s, v = [x.strip() for x in i.op_str.split(',')]
        if s in page and v.startswith('#'):
            try:
                a = page[s] + int(v.lstrip('#'), 16)
                t = cstr(a)
                note = '   ; %x %s' % (a, repr(t) if t else '')
            except ValueError: pass
    print('%8x  %-7s %s%s' % (i.address, i.mnemonic, i.op_str, note))
