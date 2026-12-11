"""cavetest.py <nup> <cave.bin> <cave at> <cave_texhalf at> [--every N]: the cave's ARM code run under Unicorn on the game's
texture files, against texmip.smaller(). Game files are data here; the only code run is the cave, built from texhalf.c."""
import os, sys, struct, site, collections
sys.path.append(site.getusersitepackages())
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import texmip as T
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM
from unicorn.arm64_const import UC_ARM64_REG_X0, UC_ARM64_REG_X30, UC_ARM64_REG_SP

a = sys.argv[1:]
nup, cave = a[0], open(a[1], 'rb').read()
cave_at, fn = int(a[2], 0), int(a[3], 0)
every = int(a[a.index('--every') + 1]) if '--every' in a else 1
BASE, FILE, STACK, RET = 0x80000000, 0x100000000, 0x200000000, 0x300000000
st = T._open(nup)
ps = T.tex_paths(st)[::every]
res = collections.Counter(); bad = []
for p in ps:
    d, _ = T.unzs(st, T.raw(st['f'], st['toc'], st['paths'][p]))
    want, done, reason = T.smaller(d, 512)
    mu = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
    mu.mem_map(BASE, 0x200000)
    mu.mem_write(BASE + (cave_at & 0xFFF), cave)
    size = (len(d) + 0xFFFF) & ~0xFFFF
    mu.mem_map(FILE, size); mu.mem_write(FILE, bytes(d))
    mu.mem_map(STACK, 0x40000); mu.mem_map(RET, 0x1000)
    mu.reg_write(UC_ARM64_REG_SP, STACK + 0x3F000)
    mu.reg_write(UC_ARM64_REG_X30, RET)
    rlt = struct.unpack_from('<I', d, 0x18)[0]
    mu.reg_write(UC_ARM64_REG_X0, FILE + rlt)
    mu.emu_start(BASE + (fn - (cave_at & ~0xFFF)), RET, timeout=60 * 1000000)
    r = mu.reg_read(UC_ARM64_REG_X0)
    got = bytes(mu.mem_read(FILE, len(d)))
    if want is None:
        k = 'same: left' if (r == FILE + rlt and got == bytes(d)) else 'changed here, not by texmip'
    else:
        w = bytearray(want)
        nr = struct.unpack_from('<I', w, 0x18)[0]
        struct.pack_into('<I', w, nr + 0xc, 0x464C4148)
        k = 'same: changed' if (r == FILE + nr and got[:len(w)] == bytes(w)) else 'differs'
    res[k] += 1
    if not k.startswith('same'): bad.append((p, k))
print('%d files: %s' % (len(ps), dict(res)))
for p, k in bad[:10]: print('  %s: %s' % (p, k))
sys.exit(1 if bad else 0)
