"""startup.py: the heap a game asks the system for at its start, found by running its own start-up code in a CPU emulator.

  python3 startup.py <main image (unnso.py)> [told MB ...]

A game's nninitStartup asks how much memory there is (nn::os::QueryMemoryInfo) and sets its heap from the answer
(nn::os::SetMemoryHeapSize): one game takes all of it less a fixed figure, another a fixed size, another nothing here. Which, and
the figure, are read off by running that function with a made-up answer: nothing of the game runs on this machine itself, what it
calls in other modules is answered here (see seadheaps.py), and the run ends at the first SetMemoryHeapSize.

The loader's answer is what is given here: a total of 128 MB and what the game is told of, 128 MB of it in use (runtime/svc.c).

  asked(image, told_mb) -> bytes asked for, or None when the function sets no heap
  rule(image) -> ('less', MB) | ('fixed', MB) | ('none', 0) | ('other', {told: asked MB})
"""
import os, struct, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exports
from seadheaps import Game, MISC, MB
from unicorn import arm64_const as A

QUERY, SET_HEAP = '_ZN2nn2os15QueryMemoryInfoEPNS0_10MemoryInfoE', '_ZN2nn2os17SetMemoryHeapSizeEm'


def relocated(img):
    """the image with its own addresses filled in, as its loader would for a start at 0 (what other modules give stays empty)"""
    d = bytearray(img)
    mod = struct.unpack_from('<I', d, 4)[0]
    dyn = mod + struct.unpack_from('<i', d, mod + 4)[0]
    tags = {}
    while True:
        tag, val = struct.unpack_from('<qQ', d, dyn)
        if tag == 0: break
        tags.setdefault(tag, val)
        dyn += 16
    symtab = tags.get(6)
    for table, size in ((tags.get(7), tags.get(8)), (tags.get(23), tags.get(2))):      # RELA, JMPREL
        for k in range((size or 0) // 24 if table else 0):
            off, info, add = struct.unpack_from('<QQq', d, table + 24 * k)
            kind, sym = info & 0xFFFFFFFF, info >> 32
            if kind == 1027: struct.pack_into('<Q', d, off, add & (1 << 64) - 1)       # RELATIVE
            elif kind in (257, 1025, 1026) and sym and symtab:                           # ABS64, GLOB_DAT, JUMP_SLOT
                shndx, value = struct.unpack_from('<HQ', d, symtab + 24 * sym + 6)
                if shndx: struct.pack_into('<Q', d, off, (value + (add if kind == 257 else 0)) & (1 << 64) - 1)
    if tags.get(36) and tags.get(35):                                                    # RELR: at 0 nothing is added
        pass
    return bytes(d)


class Start(Game):
    def __init__(self, image, told_mb):
        Game.__init__(self, relocated(image), arena_size=16 * MB)
        self.total, self.used, self.asked_for = (128 + told_mb) * MB, 128 * MB, None

    def called(self, uc, intno, data):
        name = self.names[uc.reg_read(A.UC_ARM64_REG_X16)]
        x0 = uc.reg_read(A.UC_ARM64_REG_X0)
        if name == QUERY:
            # nn::os::MemoryInfo: all there is, in use, the heap's size, of it taken, the program, stacks, threads
            uc.mem_write(x0, struct.pack('<6QI', self.total, self.used, 0, 0, 96 * MB, 1 * MB, 1))
            return
        if name == SET_HEAP:
            self.asked_for = x0
            uc.reg_write(A.UC_ARM64_REG_PC, self.back)     # (the run ends here)
            return
        Game.called(self, uc, intno, data)


def asked(image, told_mb):
    ex = exports.exports(image)
    if 'nninitStartup' not in ex: return None
    g = Start(image, told_mb)
    uc = g.uc
    from seadheaps import STACK, STACK_SIZE
    from unicorn import UcError
    uc.reg_write(A.UC_ARM64_REG_SP, STACK + STACK_SIZE - 0x1000)
    uc.reg_write(A.UC_ARM64_REG_LR, g.back)
    try:
        uc.emu_start(ex['nninitStartup'][0], g.back, count=20_000_000)
    except UcError as e:
        if g.asked_for is None: raise SystemExit('the emulator stopped in nninitStartup: %s (pc %x)' % (e, uc.reg_read(A.UC_ARM64_REG_PC)))
    return g.asked_for


def rule(image, tolds=(5000, 6130, 7000, 8992)):
    got = dict((t, asked(image, t)) for t in tolds)
    if all(v is None for v in got.values()): return 'none', 0
    if any(v is None for v in got.values()): return 'other', got
    mb = dict((t, v // MB) for t, v in got.items())
    if len(set(mb.values())) == 1: return 'fixed', mb[tolds[0]]
    # (a game rounds what it is told of down to 2 MB before it takes its figure off)
    less = set((t & ~1) - m for t, m in mb.items())
    if len(less) == 1: return 'less', less.pop()
    return 'other', mb


if __name__ == '__main__':
    args = sys.argv[1:]
    as_json = args[:1] == ['--json']
    if as_json: args = args[1:]
    img = open(args[0], 'rb').read()
    if as_json:   # (for prepare.py, which runs this as a program of its own: the emulator is not a module it needs itself)
        import json
        kind, figure = rule(img)
        print(json.dumps({'rule': [kind, figure], 'asked': dict((t, asked(img, int(t))) for t in args[1:])}))
        sys.exit(0)
    print(rule(img))
    for t in args[1:]:
        a = asked(img, int(t))
        print('told of %s MB: %s' % (t, 'no heap set' if a is None else 'a heap of %d MB (%d bytes)' % (a // MB, a)))
