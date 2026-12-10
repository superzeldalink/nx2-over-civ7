"""oot_pools.py: two pools of Ocarina of Time (0400486024dec000) whose sizes are numbers in its code, made smaller.

  python3 -I oot_pools.py <main, unpacked memory image> <build id> <folder for the .ips> [--foliage MB] [--shadow SIDE]

What the console measured (logs/nx2-flow/0400486024dec000/allocs.txt, 2026-12-09):
  - "Foliage Scene Heap": 248 MB asked at main+2c00934 (mov w0, #0xf800000), 121 MB of it never taken, 189 MB never written to.
  - a texture of 12288 x 12288 at 2 bytes a point, 288 MB, made at main+c30c24 (width, height) or through main+c2f3f0 from
    main+344d78 (the side): every page of it still zero when the game ran short.
Each word is checked to be the instruction expected before it is changed; anything else and nothing is written.
The table of heaps has to lose as much in the same step (Foliage, and the module of the textures): trial.py."""
import argparse, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ips


def movz(reg, value):
    """mov wN, #value for a value of 16 bits, or of 16 bits shifted by 16"""
    if value < 0x10000: return 0x52800000 | value << 5 | reg
    if value & 0xFFFF or value >> 32: raise SystemExit('%#x does not fit one mov' % value)
    return 0x52A00000 | (value >> 16) << 5 | reg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('main'); ap.add_argument('build'); ap.add_argument('out')
    ap.add_argument('--foliage', type=int, default=168); ap.add_argument('--shadow', type=int, default=6144)
    a = ap.parse_args()
    d = open(a.main, 'rb').read()
    if not 16 <= a.foliage <= 248 or a.shadow % 1024 or not 1024 <= a.shadow <= 12288: raise SystemExit('sizes out of range')
    sites = [  # (offset, register, value now, value then)
        (0x2C00934, 0, 248 << 20, a.foliage << 20),
        (0xC30C24, 3, 12288, a.shadow), (0xC30C2C, 4, 12288, a.shadow), (0x344D78, 3, 12288, a.shadow)]
    hunks = []
    for at, reg, now, then in sites:
        word = int.from_bytes(d[at:at + 4], 'little')
        if word != movz(reg, now): raise SystemExit('main+%x is %08x, not mov w%d, #%#x: not this build' % (at, word, reg, now))
        if then != now: hunks.append((at, movz(reg, then).to_bytes(4, 'little')))
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, a.build.upper() + '.ips')
    open(path, 'wb').write(ips.build(hunks))
    print('%s: %d words (Foliage Scene Heap %d MB, the 288 MB texture %d x %d = %d MB)' % (
        path, len(hunks), a.foliage, a.shadow, a.shadow, a.shadow * a.shadow * 2 >> 20))


main()
