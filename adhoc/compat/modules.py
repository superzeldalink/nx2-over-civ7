"""The Switch 2's modules for Switch games (nnCompatTrampoline, nnCompatThin, nnCompat), as dumped from the
console's memory (logs/nx2-flow/0100c3601518c000/): each made whole again (code, read-only data, data, its zeros at the end put back)
into <out>/<name>.img with <name>.json (its pieces' offsets), and its symbols listed: what it gives, what it asks of other modules.

    python3 -I modules.py <the folder with hostcode.txt> <out folder>
"""
import json, os, re, struct, sys

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
pieces = []
for line in open(os.path.join(src, 'hostcode.txt'), encoding='utf-8', errors='replace'):
    m = re.match(r'([0-9a-f]+) +([0-9a-f]+) kind +([0-9a-f]+) access (\d) attribute ([0-9a-f]+): piece (\d+), ([0-9a-f]+) bytes kept', line)
    if m:
        addr, size, kind, acc, attr, piece, kept = int(m[1], 16), int(m[2], 16), int(m[3], 16), int(m[4]), int(m[5], 16), int(m[6]), int(m[7], 16)
        names = sorted(f for f in os.listdir(src) if f.startswith('hostcode-%02d-' % piece))
        data = b''.join(open(os.path.join(src, f), 'rb').read() for f in names)
        assert len(data) == kept, (piece, len(data), kept)
        pieces.append(dict(addr=addr, size=size, acc=acc, piece=piece, data=data + bytes(size - kept)))

# a module: a piece with access 5 (code), and the pieces right after it up to the next code
mods = []
for p in pieces:
    if p['acc'] == 5:
        mods.append([p])
    elif mods and p['addr'] == mods[-1][-1]['addr'] + mods[-1][-1]['size']:
        mods[-1].append(p)

def cstr(b, at):
    e = b.find(b'\0', at)
    return b[at:e].decode('ascii', 'replace')

for parts in mods:
    base = parts[0]['addr']
    img = b''.join(p['data'] for p in parts)
    ro = parts[1]['data']
    n = struct.unpack_from('<I', ro, 0x10)[0]
    name = ro[0x14:0x14 + n].decode('ascii', 'replace') if 0 < n < 64 else '?'  # (u32 length at +0x10, the name at +0x14)
    if 'nnCompat' not in name:
        continue
    mod0 = struct.unpack_from('<I', img, 4)[0]
    assert img[mod0:mod0 + 4] == b'MOD0', name
    dyn_off, bss_s, bss_e, eh_s, eh_e, obj = struct.unpack_from('<iiiiii', img, mod0 + 4)
    dyn = mod0 + dyn_off
    d = {}
    k = dyn
    while True:
        tag, val = struct.unpack_from('<qQ', img, k)
        k += 16
        if tag == 0:
            break
        d.setdefault(tag, []).append(val)
    symtab, strtab, strsz = d[6][0], d[5][0], d[10][0]
    # (the number of symbols: DT_HASH's nchain, or the strings' table right after the symbols)
    nsym = struct.unpack_from('<I', img, d[4][0] + 4)[0] if 4 in d else (strtab - symtab) // 24
    exp, imp = [], []
    for i in range(1, nsym):
        st_name, info, other, shndx, value, size = struct.unpack_from('<IBBHQQ', img, symtab + 24 * i)
        n = cstr(img, strtab + st_name)
        (exp if shndx else imp).append((n, value, size, info & 0xF))
    rela = d.get(7, [0])[0], d.get(8, [0])[0]
    jmp = d.get(23, [0])[0], d.get(2, [0])[0]
    layout = dict(name=name, base=hex(base), pieces=[dict(off=p['addr'] - base, size=p['size'], acc=p['acc']) for p in parts], mod0=mod0,
                  dynamic=dyn, bss=[mod0 + bss_s, mod0 + bss_e], module_object=mod0 + obj, symtab=symtab, strtab=strtab, nsym=nsym,
                  rela=rela, jmprel=jmp, needed=[cstr(img, strtab + v) for v in d.get(1, [])], tags=sorted(d))
    open(os.path.join(out, name + '.img'), 'wb').write(img)
    json.dump(layout, open(os.path.join(out, name + '.json'), 'w'), indent=1)
    with open(os.path.join(out, name + '.symbols.txt'), 'w') as f:
        for n, v, s, t in sorted(exp):
            f.write('gives %s %x %x %s\n' % ('func' if t == 2 else 'obj ' if t == 1 else 't%d ' % t, v, s, n))
        for n, v, s, t in sorted(imp):
            f.write('asks  %s\n' % n)
    print('%-20s base %x, %d pieces, %.1f MB; %d symbols: gives %d, asks %d; needed %s; rela %x bytes, plt %x bytes' % (
        name, base, len(parts), len(img) / 2**20, nsym, len(exp), len(imp), layout['needed'], rela[1], jmp[1]))
