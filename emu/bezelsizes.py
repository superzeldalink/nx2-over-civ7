"""bezelsizes.py <main image of a bezel game> [<.ips to apply first>]: the buffers its renderer names and their sizes, by running the
program's own code for it in the emulator: the function that fills in the renderer's settings, the stretch that works out its
largest sizes, and the function that registers each named buffer (the call that registers is answered here, and what it was given
is written down). Nothing else of the game runs. With an .ips: the same with the patch applied, to see what it changes.

Addresses are those of "Nintendo Switch 2 Welcome Tour" (build 6E3D1176...), read from the program:
  main+f776c   the settings' defaults (x0: the settings)        main+f97a4..f9934   the largest sizes (x19: the renderer)
  main+f9a00   the named buffers (x0: the renderer), each by a call of main+5e55bc (x1: name, x2: sizes)
  [main+211ad50] -> the object that has the two modes' sizes at +296 and +304 (main+30c1ec answers them)"""
import json, struct, sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seadheaps
from seadheaps import ARENA, MB
from unicorn import arm64_const as A

BYTES = {0x1903: 16, 0x1505: 8, 0x201: 1}
DEFAULTS, MAXIMA, MAXIMA_END, NAMED, REGISTER, MODES_AT = 0xf776c, 0xf97a4, 0xf9934, 0xf9a00, 0x5e55bc, 0x30c1ec


def run(image):
    g = seadheaps.Game(image, 16 * MB)
    uc = g.uc
    R, GFX, CELLS = ARENA, ARENA + 0x10000, ARENA + 0x20000
    # the settings, by the program's own function
    g.call(DEFAULTS, R + 8)
    settings = struct.unpack('<34I', uc.mem_read(R + 8, 136))
    # the two modes' sizes, as the program's function answers them: mov x8,#h<<32 ; mov w9,#w ; orr x0,x9,x8 ; ret, twice
    def mode(at):
        a, b = struct.unpack_from('<2I', image, at)
        return (b >> 5 & 0xFFFF) | (a >> 5 & 0xFFFF) << 32
    uc.mem_write(GFX + 296, struct.pack('<2Q', mode(MODES_AT + 16), mode(MODES_AT)))
    uc.mem_write(CELLS, struct.pack('<2Q', GFX, CELLS + 0x100))
    for at in range(0x2100000, 0x2120000, 8):      # (any pointer the stretch takes from the program's data: a cell that points at the modes' object)
        if uc.mem_read(at, 8) == bytes(8): uc.mem_write(at, struct.pack('<Q', CELLS))
    uc.reg_write(A.UC_ARM64_REG_X19, R)
    uc.reg_write(A.UC_ARM64_REG_SP, seadheaps.STACK + seadheaps.STACK_SIZE - 0x2000)
    uc.emu_start(MAXIMA, MAXIMA_END, count=100000)
    largest = struct.unpack('<2I', uc.mem_read(R + 312, 8))
    # the named buffers: the registering call answers at once, and what it was given is kept
    uc.mem_write(REGISTER, struct.pack('<2I', 0xD2800000, 0xD65F03C0))
    seen = []
    def registered(uc, address, size, data):
        x1, x2 = uc.reg_read(A.UC_ARM64_REG_X1), uc.reg_read(A.UC_ARM64_REG_X2)
        name_at = struct.unpack('<Q', uc.mem_read(x1 + 8, 8))[0]
        name = bytes(uc.mem_read(name_at, 80)).split(b'\0')[0].decode('latin-1')
        sizes_at, count = struct.unpack('<2Q', uc.mem_read(x2, 16))
        seen.append((name, list(struct.unpack('<7I', uc.mem_read(sizes_at, 28))), count, uc.reg_read(A.UC_ARM64_REG_LR) - 4))
    from unicorn import UC_HOOK_CODE, UcError
    uc.hook_add(UC_HOOK_CODE, registered, begin=REGISTER, end=REGISTER)
    other = []
    def call_seen(uc, address, size, data):
        w = struct.unpack('<I', uc.mem_read(address, 4))[0]
        if w >> 26 == 0x25:
            to = address + ((w & 0x3FFFFFF ^ 0x2000000) - 0x2000000) * 4
            if to != REGISTER and to != g.stubs.get('log2'):
                other.append((address, to))
                uc.emu_stop()
    uc.hook_add(UC_HOOK_CODE, call_seen, begin=NAMED, end=NAMED + 0x1800)
    uc.reg_write(A.UC_ARM64_REG_X0, R)
    uc.reg_write(A.UC_ARM64_REG_SP, seadheaps.STACK + seadheaps.STACK_SIZE - 0x2000)
    uc.reg_write(A.UC_ARM64_REG_LR, g.back)
    try:
        uc.emu_start(NAMED, g.back, count=2000000)
    except UcError as e:
        other.append(('stopped: %s at %x' % (e, uc.reg_read(A.UC_ARM64_REG_PC)), 0))
    return settings, largest, seen, other


def patched(image, ips):
    d = bytearray(image)
    assert ips[:5] == b'PATCH'
    at = 5
    while ips[at:at + 3] != b'EOF':
        off, n = int.from_bytes(ips[at:at + 3], 'big') - 0x100, int.from_bytes(ips[at + 3:at + 5], 'big')
        d[off:off + n] = ips[at + 5:at + 5 + n]
        at += 5 + n
    return bytes(d)


def main():
    image = open(sys.argv[1], 'rb').read()
    runs = [('as shipped', run(image))]
    if len(sys.argv) > 2: runs.append(('patched', run(patched(image, open(sys.argv[2], 'rb').read()))))
    for what, (settings, largest, seen, other) in runs:
        print('%s: settings (as 32-bit words) %s' % (what, ' '.join('%d' % v if v < 100000 else '%x' % v for v in settings[:20])))
        print('  the largest size: %d by %d; %d named buffers registered; then: %s' % (largest[0], largest[1], len(seen), ['%s -> %x' % (a if isinstance(a, str) else '%x' % a, b) for a, b in other][:2]))
    names = [s[0] for s in runs[0][1][2]]
    if len(runs) == 2 and names != [s[0] for s in runs[1][1][2]]: print('THE NAMES DIFFER between the two')
    print('%-58s %s' % ('named buffer (format; width, height, then four more words)', ' | '.join(r[0] for r in runs)))
    total = [0] * len(runs)
    for k, name in enumerate(names):
        cells = []
        for r, (what, (settings, largest, seen, other)) in enumerate(runs):
            if k >= len(seen): cells.append('?'); continue
            f, w, h, a, b, c, d = seen[k][1]
            cells.append('%4x %5d x %-5d %d %d %d %d' % (f, w, h, a, b, c, d))
            # bytes, by what the formats' numbers seem to be (a guess from the sizes of the mappings a run showed: 16 bytes for 1903, 8 for 1505,
            # 1 for 201, 4 for the others); the word after the first 1 is how many smaller copies (a third more with them), the next how many layers
            total[r] += int(w * h * BYTES.get(f, 4) * max(1, c) * (4 / 3 if b > 1 else 1))
        print('%-58s %s' % (name.replace('BexRendererModule_', ''), ' | '.join(cells)))
    print('bytes in all, if the formats are what they seem: %s' % ' | '.join('%d MB' % (t >> 20) for t in total))


if __name__ == '__main__':
    main()
