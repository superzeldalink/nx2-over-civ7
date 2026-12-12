"""Disassembles a function of a game module, naming the calls (local functions by their nearest symbol, imports by PLT).

    python3 -I dis.py <module .img> <start hex> <length hex>
"""
import bisect, os, site, sys
sys.path.append(site.getusersitepackages())
import capstone
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'where.py')).read().split('cache = sys.argv[1]')[0]
ns = {}
exec(src, ns)
img = open(sys.argv[1], 'rb').read()
start, size = int(sys.argv[2], 16), int(sys.argv[3], 16)
syms = ns['symtab'](img, ns['dynamic'](img))
funcs = sorted((v, n) for n, sh, v, sz, t in syms if sh and t == 2)
fa = [v for v, n in funcs]
cache = {}
def name(a):
    if a in cache: return cache[a]
    t = ns['plt_target'](img, a - 4 + 4) if False else None
    i = bisect.bisect_right(fa, a) - 1
    out = '?'
    if i >= 0:
        v, n = funcs[i]
        out = ns['demangle']([n])[0][:110] + ('+%x' % (a - v) if a != v else '')
    cache[a] = out
    return out
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
for i in md.disasm(img[start:start + size], start):
    extra = ''
    if i.mnemonic in ('bl', 'b') and i.op_str.startswith('#'):
        t = ns['plt_target'](img, i.address) if i.mnemonic == 'bl' else None
        if t and not t.startswith('a local') and not t.startswith('PLT'):
            extra = '   ; import ' + ns['demangle']([t])[0][:110]
        else:
            extra = '   ; ' + name(int(i.op_str[1:], 16))
    print('%6x  %-8s %s%s' % (i.address, i.mnemonic, i.op_str, extra))
