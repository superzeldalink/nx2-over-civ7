"""Names places in a game's modules from the loader's logs: for sdk+X, the exported function X is in; for main+X, the import
that the call just before X goes to (through main's PLT).

    python3 -I where.py <cache folder with main.img and sdk.img> <module+offset> ...
"""
import os, struct, subprocess, sys

def dynamic(img):
    mod0 = struct.unpack_from('<I', img, 4)[0]
    k = mod0 + struct.unpack_from('<i', img, mod0 + 4)[0]
    d = {}
    while True:
        tag, val = struct.unpack_from('<qQ', img, k)
        k += 16
        if tag == 0: break
        d.setdefault(tag, []).append(val)
    return d

def symtab(img, d):
    sym, strt = d[6][0], d[5][0]
    n = struct.unpack_from('<I', img, d[4][0] + 4)[0] if 4 in d else (strt - sym) // 24
    out = []
    for i in range(n):
        st_name, info, other, shndx, value, size = struct.unpack_from('<IBBHQQ', img, sym + 24 * i)
        e = img.find(b'\0', strt + st_name)
        out.append((img[strt + st_name:e].decode('ascii', 'replace'), shndx, value, size, info & 0xF))
    return out

def demangle(names):
    p = subprocess.run(['c++filt'], input='\n'.join(names), capture_output=True, text=True)
    return p.stdout.split('\n')

def in_function(img, off):
    syms = [s for s in symtab(img, dynamic(img)) if s[1] and s[4] == 2 and s[2] <= off]
    if not syms: return '?'
    best = max(syms, key=lambda s: s[2])
    return '%s+%x%s' % (best[0], off - best[2], '' if not best[3] or off < best[2] + best[3] else ' (past its end)')

def plt_target(img, call_site):
    """The import a bl at call_site goes to, through a PLT stub (adrp x16; ldr x17,[x16,#o]; add; br x17)."""
    w = struct.unpack_from('<I', img, call_site)[0]
    if w >> 26 != 0x25: return None
    imm = w & 0x3FFFFFF
    if imm & 0x2000000: imm -= 0x4000000
    stub = call_site + imm * 4
    adrp, ldr = struct.unpack_from('<II', img, stub)
    if adrp & 0x9F00001F != 0x90000010: return 'a local function at main+%x' % stub
    immlo, immhi = (adrp >> 29) & 3, (adrp >> 5) & 0x7FFFF
    page = ((immhi << 2 | immlo) << 12)
    if page & (1 << 32): page -= 1 << 33
    got = (stub & ~0xFFF) + page + ((ldr >> 10) & 0xFFF) * 8
    d = dynamic(img)
    syms = symtab(img, d)
    rel, size = d[23][0], d[2][0]
    for k in range(rel, rel + size, 24):
        r_off, r_info, addend = struct.unpack_from('<QQq', img, k)
        if r_off == got:
            return syms[r_info >> 32][0]
    return 'PLT stub at main+%x, slot %x (no relocation)' % (stub, got)

cache = sys.argv[1]
imgs = {}
for arg in sys.argv[2:]:
    mod, off = arg.split('+')
    off = int(off, 16)
    if mod not in imgs: imgs[mod] = open(os.path.join(cache, mod + '.img'), 'rb').read()
    img = imgs[mod]
    if mod == 'main':
        t = plt_target(img, off - 4)
        print(arg, '-> calls', demangle([t])[0] if t else '(not a bl before it)')
    else:
        print(arg, 'in', demangle([in_function(img, off)])[0])
