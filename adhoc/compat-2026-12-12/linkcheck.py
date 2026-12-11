"""Metroid Prime 4's modules and the Switch 2's modules for Switch games, linked on paper in the console's order (rtld, main,
compat0-2, subsdk0, sdk: the order of the address space under Civ VII, nnCompat* right after main): which of the game's imports
the nnCompat* modules give, which of their own imports nothing gives, and which symbols two modules both give.

    python3 -I linkcheck.py <the game's .nup> <the compat cache folder (modules.py's out)> <out folder>
"""
import json, os, struct, sys, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import nup, nx2fit, nso

nup_path, compat_dir, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)

def symbols(img, mod0):
    dyn = mod0 + struct.unpack_from('<i', img, mod0 + 4)[0]
    d, k = {}, dyn
    while True:
        tag, val = struct.unpack_from('<qQ', img, k)
        k += 16
        if tag == 0: break
        d.setdefault(tag, []).append(val)
    symtab, strtab = d[6][0], d[5][0]
    nsym = struct.unpack_from('<I', img, d[4][0] + 4)[0] if 4 in d else (strtab - symtab) // 24
    gives, asks = {}, set()
    for i in range(1, nsym):
        st_name, info, other, shndx, value, size = struct.unpack_from('<IBBHQQ', img, symtab + 24 * i)
        e = img.find(b'\0', strtab + st_name)
        n = img[strtab + st_name:e].decode('ascii', 'replace')
        if shndx: gives[n] = (info >> 4, info & 0xF)   # (binding, type)
        else: asks.add(n)
    return gives, asks

f = open(nup_path, 'rb')
toc = nup.parse(f)
paths = nx2fit.files_of(toc)
mods = {}
for name in ('rtld', 'main', 'subsdk0', 'sdk'):
    if 'exefs/' + name not in paths: continue
    img, build, segs, bss = nso.image(nx2fit.read(f, toc, paths['exefs/' + name]))
    open(os.path.join(out, name + '.img'), 'wb').write(img)
    mod0 = struct.unpack_from('<I', img, 4)[0]
    mods[name] = symbols(img, mod0) + (build,)
for name in ('nnCompatTrampoline', 'nnCompatThin', 'nnCompat'):
    img = open(os.path.join(compat_dir, name + '.img'), 'rb').read()
    mods[name] = symbols(img, struct.unpack_from('<I', img, 4)[0]) + ('',)

order = ['rtld', 'main', 'nnCompatTrampoline', 'nnCompatThin', 'nnCompat', 'subsdk0', 'sdk']
order = [m for m in order if m in mods]
def dm(names):
    p = subprocess.run(['c++filt'], input='\n'.join(names), capture_output=True, text=True)
    return p.stdout.split('\n')
report = open(os.path.join(out, 'link.txt'), 'w')
for m in order:
    g, a, b = mods[m]
    print('%-20s gives %5d, asks %5d %s' % (m, len(g), len(a), ('build ' + b[:16]) if b else ''))
# each module's imports: who gives them first
for m in order:
    g, a, _ = mods[m]
    bound = {}
    for s in sorted(a):
        who = next((o for o in order if s in mods[o][0] and mods[o][0][s][0] != 0), None)   # (not a local)
        bound.setdefault(who, []).append(s)
    report.write('== %s asks %d: %s\n' % (m, len(a), ', '.join('%s %d' % (k, len(v)) for k, v in bound.items())))
    if None in bound:
        report.write('   given by none: %s\n' % '; '.join(dm(bound[None])))
    print('%-20s its imports given by: %s' % (m, ', '.join('%s %d' % (k, len(v)) for k, v in sorted(bound.items(), key=lambda kv: -len(kv[1])))))
# the game's symbols that the compat modules give too (theirs win: they come before subsdk0 and sdk)
for m in ('main', 'subsdk0', 'sdk'):
    if m not in mods: continue
    both = sorted(s for s in mods[m][0] if any(s in mods[c][0] for c in ('nnCompatTrampoline', 'nnCompatThin', 'nnCompat')))
    report.write('== given by %s and by nnCompat* too: %d\n%s\n' % (m, len(both), '\n'.join(dm(both))))
    print('%-20s gives %d symbols the nnCompat* modules give too' % (m, len(both)))
used = sorted(s for s in mods['main'][1] if any(s in mods[c][0] for c in ('nnCompatTrampoline', 'nnCompatThin', 'nnCompat')))
report.write('== main asks, and nnCompat* give: %d\n%s\n' % (len(used), '\n'.join(dm(used))))
print('main asks %d symbols that the nnCompat* modules give' % len(used))
