"""mkcave.py <main.img> <mod in> <mod out> <cave.bin> <cave at>: an emulator mod with OoT's calls of Relocate sent to the cave.
The mod's exefs IPS gets the cave's bytes and the five calls (bl main+0x3c424f0) changed to bl <cave at>; the rest is copied."""
import os, sys, shutil, struct
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
import ips

CALLS = (0x436394, 0x439c4c, 0x439c90, 0x772e14, 0x129d1b4)
LINK = 0x3c424f0


def bl(at, to):
    return struct.pack('<I', 0x94000000 | (((to - at) >> 2) & 0x3FFFFFF))


def parse(b):
    big = b[:5] == b'IPS32'
    w = 4 if big else 3
    k, out = 5, []
    while True:
        if b[k:k + w] == (b'EEOF' if big else b'EOF'): return out
        at = int.from_bytes(b[k:k + w], 'big'); k += w
        n = int.from_bytes(b[k:k + 2], 'big'); k += 2
        if n == 0: raise ValueError('RLE hunk')
        out.append((at - 0x100, b[k:k + n])); k += n


img, src, dst, cave_f, cave_at = sys.argv[1:6]
cave_at = int(cave_at, 0)
d = open(img, 'rb').read()
cave = open(cave_f, 'rb').read()
assert d[cave_at:cave_at + len(cave)] == bytes(len(cave)) and cave_at + len(cave) <= 0x3c47000, 'the cave is not spare zeros'
for c in CALLS: assert d[c:c + 4] == bl(c, LINK), hex(c)
if os.path.exists(dst): shutil.rmtree(dst)
shutil.copytree(src, dst, copy_function=os.link)
(name,) = [f for f in os.listdir(os.path.join(dst, 'exefs')) if f.endswith('.ips')]
p = os.path.join(dst, 'exefs', name)
hunks = parse(open(p, 'rb').read())
for at, b in hunks: assert at + len(b) <= cave_at or at >= cave_at + len(cave), 'the mod writes into the cave'
hunks += [(cave_at, cave)] + [(c, bl(c, cave_at)) for c in CALLS]
os.unlink(p)
open(p, 'wb').write(ips.build(hunks))
print('%s: %d hunks, the cave %d bytes at main+%x, %d calls sent to it' % (p, len(hunks), len(cave), cave_at, len(CALLS)))
