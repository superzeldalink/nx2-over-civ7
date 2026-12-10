"""seadheaps.py: the game's own heap code, run in a CPU emulator on this PC, to make heaps the way the game makes them.

  python3 -I seadheaps.py <main image (unnso.py)> <out folder>

For checking the loader's reader of heaps (runtime/heaps.c) against the real thing without the console: the game's functions
that make a heap over a piece of memory, make a heap inside another, take and give back blocks are called here with made-up
sizes, in memory that is only the emulator's (nothing of the game runs on this machine itself, and it has no way out of the
emulator: what it would call in the system is answered here). Then the game's own answers (a heap's free size, its largest
block that can be taken) are asked, and the memory is written to <out>/arena.bin with <out>/truth.json beside it.

The addresses are those of the game "The Legend of Zelda: Ocarina of Time" (build E0F3CCFA...), found by reading it:
  main+9be1f0  a heap over memory (start, size, name, lock)
  main+9bf710  a heap inside another (size, name, parent, alignment, direction, lock)
  a heap's table of functions: +0x30 take, +0x38 give back, +0x68 start, +0x70 end, +0x78 size, +0x80 free size, +0x88 size in use,
  +0x90 the largest block that can be taken (alignment)
  (+0x60 gives everything back, its children with it)
"""
import json, os, struct, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import imports
from unicorn import Uc, UcError, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_INTR, UC_HOOK_MEM_UNMAPPED
from unicorn import arm64_const as A

MB = 1 << 20
ARENA, ARENA_SIZE = 0x100000000, 256 * MB       # the made-up "game's heap"
STACK, STACK_SIZE = 0x400000000, 4 * MB
MISC = 0x410000000                               # names, a thread's block, the address calls come back to
CREATE_OVER, CREATE_IN = 0x9be1f0, 0x9bf710


class Game:
    def __init__(self, image, arena_size=ARENA_SIZE):
        self.img, self.arena_size = image, arena_size
        uc = self.uc = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
        uc.ctl_set_cpu_model(A.UC_CPU_ARM64_MAX)
        size = (len(image) + 0x400000 + 0xFFF) & ~0xFFF     # (its data that begins as zeros follows the image)
        uc.mem_map(0, size)
        uc.mem_write(0, image)
        uc.mem_map(ARENA, arena_size)
        uc.mem_map(STACK, STACK_SIZE)
        uc.mem_map(MISC, MB)
        uc.reg_write(A.UC_ARM64_REG_CPACR_EL1, 3 << 20)      # (floating point and vectors allowed)
        uc.reg_write(A.UC_ARM64_REG_TPIDRRO_EL0, MISC + 0x80000)
        uc.reg_write(A.UC_ARM64_REG_TPIDR_EL0, MISC + 0x90000)
        self.back = MISC + 0xF0000
        uc.mem_write(self.back, struct.pack('<I', 0xD4200000))   # brk: never run, calls stop on reaching it
        self.next_text = MISC
        # what the game calls in other modules: each stub is made "x16 = its number; svc; ret", answered in called()
        slots, stubs = imports.imports(image)
        self.names = sorted(stubs)
        self.stubs = stubs
        for k, name in enumerate(self.names):
            uc.mem_write(stubs[name], struct.pack('<3I', 0xD2800010 | k << 5, 0xD4000001, 0xD65F03C0))
        self.calls = {}
        uc.hook_add(UC_HOOK_INTR, self.called)
        uc.hook_add(UC_HOOK_MEM_UNMAPPED, self.unmapped)

    def unmapped(self, uc, access, address, size, value, data):
        print('  memory that is not there: %x (access %d) at pc %x, lr %x' % (address, access, uc.reg_read(A.UC_ARM64_REG_PC), uc.reg_read(A.UC_ARM64_REG_LR)))
        return False

    def called(self, uc, intno, data):
        name = self.names[uc.reg_read(A.UC_ARM64_REG_X16)]
        self.calls[name] = self.calls.get(name, 0) + 1
        x = [uc.reg_read(A.UC_ARM64_REG_X0 + k) for k in range(4)]
        out = 0
        if name == 'memset':
            uc.mem_write(x[0], bytes([x[1] & 0xFF]) * x[2]); out = x[0]
        elif name in ('memcpy', 'memmove'):
            uc.mem_write(x[0], bytes(uc.mem_read(x[1], x[2]))); out = x[0]
        elif name == 'strlen':
            n = 0
            while uc.mem_read(x[0] + n, 1)[0]: n += 1
            out = n
        elif name == '__cxa_guard_acquire':
            out = 1
        elif name == 'log2':
            import math
            v = struct.unpack('<d', struct.pack('<Q', uc.reg_read(A.UC_ARM64_REG_D0) & (1 << 64) - 1))[0]
            uc.reg_write(A.UC_ARM64_REG_D0, struct.unpack('<Q', struct.pack('<d', math.log2(v) if v > 0 else float('-inf')))[0])
        uc.reg_write(A.UC_ARM64_REG_X0, out)

    def text(self, s):
        """a name in the emulator's memory: the address of a pointer to it (what the game's functions take)"""
        at = self.next_text
        b = s.encode() + b'\0'
        self.uc.mem_write(at + 16, b)
        self.uc.mem_write(at, struct.pack('<Q', at + 16))
        self.next_text += (16 + len(b) + 15) & ~15
        return at

    def call(self, fn, *args):
        uc = self.uc
        for k in range(8): uc.reg_write(A.UC_ARM64_REG_X0 + k, args[k] & (1 << 64) - 1 if k < len(args) else 0)
        uc.reg_write(A.UC_ARM64_REG_SP, STACK + STACK_SIZE - 0x1000)
        uc.reg_write(A.UC_ARM64_REG_LR, self.back)
        try:
            uc.emu_start(fn, self.back, count=50_000_000)
        except UcError as e:
            raise SystemExit('the emulator stopped in a call of %x: %s (pc %x)' % (fn, e, uc.reg_read(A.UC_ARM64_REG_PC)))
        if uc.reg_read(A.UC_ARM64_REG_PC) != self.back: raise SystemExit('a call of %x did not come back (pc %x)' % (fn, uc.reg_read(A.UC_ARM64_REG_PC)))
        return uc.reg_read(A.UC_ARM64_REG_X0)

    def q(self, at): return struct.unpack('<Q', self.uc.mem_read(at, 8))[0]
    def method(self, heap, offset, *args): return self.call(self.q(self.q(heap) + offset), heap, *args)
    def take(self, heap, size, align=8): return self.method(heap, 0x30, size, align)
    def give(self, heap, ptr): return self.method(heap, 0x38, ptr)
    def wrote(self, ptr, size): self.uc.mem_write(ptr, b'\xAA' * size)   # (the game writing to what it took)
    def over(self, name, start, size): return self.call(CREATE_OVER, start, size, self.text(name), 0, 0)
    def inside(self, name, parent, size, direction=1, lock=1): return self.call(CREATE_IN, size, self.text(name), parent, 8, direction, lock)

    def dump(self, path):
        """the made-up heap as a file with holes where nothing was written (it is several GB of mostly nothing)"""
        step, zeros = 16 * MB, bytes(16 * MB)
        with open(path, 'wb') as f:
            for at in range(0, self.arena_size, step):
                n = min(step, self.arena_size - at)
                b = bytes(self.uc.mem_read(ARENA + at, n))
                if b != zeros[:n]:
                    f.seek(at)
                    f.write(b)
            f.truncate(self.arena_size)


def main():
    image, out = open(sys.argv[1], 'rb').read(), sys.argv[2]
    os.makedirs(out, exist_ok=True)
    g = Game(image)
    heaps = {}
    def over(name, start, size):
        h = g.call(CREATE_OVER, start, size, g.text(name), 0, 0)
        heaps[name] = h
        return h
    def inside(name, parent, size, direction=1, lock=1):
        h = g.call(CREATE_IN, size, g.text(name), parent, 8, direction, lock)
        if not h: raise SystemExit('the game made no heap "%s"' % name)
        heaps[name] = h
        return h
    # as the game: its first heap 36 MB into its heap, a heap for each module after the other, children in some
    root = over('RootHeap', ARENA + 36 * MB, ARENA_SIZE - 36 * MB)
    print('the first heap: %x' % root)
    g.take(root, 5 * MB + 0x1230)                              # (what the game takes before its modules' heaps)
    actor = inside('Actor', root, 40 * MB)
    inst = inside('ActorInstanceHeap', actor, 24 * MB)
    bake = inside('Bake', root, 20 * MB)
    sound = inside('Sound', root, 30 * MB)
    back = inside('ゲームグラフィックス', root, 50 * MB)
    tex = inside('TextureHeap', back, 32 * MB)
    rev = inside('FromTheEnd', root, 10 * MB, direction=-1)   # (a heap whose own words are at its end)
    blocks = {}
    def took(heap, name, size, align=8, write=True):
        p = g.take(heap, size, align)
        if not p: raise SystemExit('nothing given for %s' % name)
        if write: g.wrote(p, size)
        blocks[name] = (heap, p, size)
        return p
    # Actor: blocks taken and some given back (holes), one from its end; its child: a block written to and given back
    for k in range(5): took(actor, 'a%d' % k, MB + 0x40 * k)
    g.give(actor, blocks['a1'][1]); g.give(actor, blocks['a3'][1])
    took(actor, 'a-end', 2 * MB, -8)
    took(inst, 'i0', 3 * MB); took(inst, 'i1', 5 * MB); g.give(inst, blocks['i0'][1])
    # Bake: a large block taken and never written to (it looks unused from outside, and is not free)
    took(bake, 'b-reserved', 12 * MB, write=False)
    # Sound: full to the last MB
    took(sound, 's0', 29 * MB - 0x400)
    # the textures: taken, all given back (written and free)
    for k in range(6): took(tex, 't%d' % k, 4 * MB)
    for k in range(6): g.give(tex, blocks['t%d' % k][1])
    took(rev, 'r0', 3 * MB)
    truth = {}
    for name, h in heaps.items():
        truth[name] = dict(at=h, start=g.method(h, 0x68), end=g.method(h, 0x70), size=g.method(h, 0x78), free=g.method(h, 0x80),
                           used=g.method(h, 0x88), largest=g.method(h, 0x90, 8), parent=g.q(h + 0x38), table=g.q(h))
        print('%-22s at %x: %x to %x, size %d, free %d, the largest block that can be taken %d' % (
            name, h, truth[name]['start'], truth[name]['end'], truth[name]['size'], truth[name]['free'], truth[name]['largest']))
    open(os.path.join(out, 'arena.bin'), 'wb').write(bytes(g.uc.mem_read(ARENA, ARENA_SIZE)))
    open(os.path.join(out, 'misc.bin'), 'wb').write(bytes(g.uc.mem_read(MISC, MB)))
    json.dump(dict(arena=ARENA, size=ARENA_SIZE, misc=MISC, heaps=truth, blocks=dict((n, (p, s)) for n, (h, p, s) in blocks.items())),
              open(os.path.join(out, 'truth.json'), 'w'), ensure_ascii=False, indent=1)
    print('what the game called in other modules:', ', '.join('%s x%d' % kv for kv in sorted(g.calls.items())))


if __name__ == '__main__':
    main()
