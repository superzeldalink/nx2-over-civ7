"""emu.py: the game's own routine that builds the voxel heaps of a stage (main+4010dc), run in Unicorn on a made-up
scene heap, to see what a given "SubScene" size holds.  Nothing of the game runs on this PC's processor.

  python3 emu.py <scene MB> <SubScene MB> <Fixed MB> <Raw MB> <Hermite MB> <Octree MB> [<block MB> ...]

After the heaps are built, each <block MB> is asked of the voxel scene heap the way main+176648 asks (size + 0x118, align 0x40).
"""
import struct, sys
from unicorn import *
from unicorn.arm64_const import *

IMG = 'cache/040074a01bf12000/main.img'
MB = 1 << 20
scene_mb, sub_mb, fixed_mb, raw_mb, herm_mb, oct_mb = [float(x) for x in sys.argv[1:7]]
blocks = [float(x) for x in sys.argv[7:]]

img = open(IMG, 'rb').read()
uc = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
uc.ctl_set_cpu_model(UC_CPU_ARM64_MAX)
IMG_SPAN = 0x3000000
uc.mem_map(0, IMG_SPAN)
uc.mem_write(0, img)
uc.mem_protect(0, 0x1000, UC_PROT_NONE)            # a null pointer with a small offset must fault, as on the console

STACK, MISC, FAKE, ARENA = 0x70000000, 0x60000000, 0x50000000, 0x100000000
uc.mem_map(STACK, 0x100000); uc.mem_map(MISC, 0x4000000); uc.mem_map(FAKE, 0x10000)
arena_size = int(scene_mb * MB) & ~0xFFF
uc.mem_map(ARENA, (arena_size + 0xFFF) & ~0xFFF)
RET = struct.pack('<I', 0xD65F03C0)

# the made-up parent (the scene's heap): a bump allocator behind a table of functions that are hooks here
PARENT, VT, HOOKV, STOP = FAKE, FAKE + 0x1000, FAKE + 0x2000, FAKE + 0x3000
uc.mem_write(HOOKV, RET * 64); uc.mem_write(STOP, RET)
uc.mem_write(VT, b''.join(struct.pack('<Q', HOOKV + 4 * i) for i in range(64)))
uc.mem_write(PARENT, struct.pack('<Q', VT))
uc.mem_write(PARENT + 0x28, struct.pack('<QQ', ARENA, arena_size))
uc.mem_write(PARENT + 0x80, struct.pack('<i', 1))
state = dict(head=ARENA, misc=MISC + 0x1000, log=[], plt={})

def bump(size, align):
    align = max(abs(align), 8)
    p = (state['head'] + align - 1) & ~(align - 1)
    if p + size > ARENA + arena_size: return 0
    state['head'] = p + size
    return p

def new(size):
    p = (state['misc'] + 15) & ~15
    state['misc'] = p + size
    assert state['misc'] < MISC + 0x4000000
    return p

TLS = new(0x200); THREADMGR = new(0x200)
uc.mem_write(TLS + 0x88, struct.pack('<Q', PARENT))          # the thread's current heap
uc.mem_write(0x26cdee8, struct.pack('<Q', THREADMGR))        # so that reading its slot number does not go through null

PLT_LO, PLT_HI = 0x1b7abb0, 0x1b7e460
uc.mem_write(PLT_LO, RET * ((PLT_HI - PLT_LO) // 4))
STUBS = {0x2621c0: 'new', 0x28ba40: 'alloc', 0x2081a4: 'format', 0x401670: 'name', 0x5bf790: 'register'}
for a in STUBS: uc.mem_write(a, RET)

def reg(n): return uc.reg_read(UC_ARM64_REG_X0 + n)
def sx32(v): return v - (1 << 32) if v & 0x80000000 else v

def on_code(uc, addr, size, user):
    if HOOKV <= addr < HOOKV + 256:
        slot = (addr - HOOKV) // 4 * 8
        if slot == 0x30:
            p = bump(reg(1), sx32(reg(2) & 0xFFFFFFFF))
            state['log'].append('scene heap: asked %.1f MB -> %s' % (reg(1) / MB, 'given' if p else 'NOT GIVEN'))
            uc.reg_write(UC_ARM64_REG_X0, p)
        elif slot == 0x90:
            uc.reg_write(UC_ARM64_REG_X0, max(0, ARENA + arena_size - state['head'] - 64))
        else:
            uc.reg_write(UC_ARM64_REG_X0, 0)
    elif PLT_LO <= addr < PLT_HI:
        state['plt'][addr] = state['plt'].get(addr, 0) + 1
        if addr == 0x1b7ae50: uc.reg_write(UC_ARM64_REG_X0, TLS)
        elif addr == 0x1b7b130: uc.mem_write(reg(0), bytes([reg(1) & 0xFF]) * reg(2))
    elif addr in STUBS:
        k = STUBS[addr]
        if k == 'new' or k == 'alloc': uc.reg_write(UC_ARM64_REG_X0, new(reg(0)))

uc.hook_add(UC_HOOK_CODE, on_code, begin=HOOKV, end=HOOKV + 256)
uc.hook_add(UC_HOOK_CODE, on_code, begin=PLT_LO, end=PLT_HI)
for a in STUBS: uc.hook_add(UC_HOOK_CODE, on_code, begin=a, end=a)

def on_bad(uc, access, addr, size, value, user):
    pc = uc.reg_read(UC_ARM64_REG_PC)
    state['fault'] = 'memory fault at address %#x, pc main+%x' % (addr, pc)
    return False
uc.hook_add(UC_HOOK_MEM_UNMAPPED | UC_HOOK_MEM_PROT, on_bad)

def call(pc, *args):
    for i, a in enumerate(args): uc.reg_write(UC_ARM64_REG_X0 + i, a & 0xFFFFFFFFFFFFFFFF)
    uc.reg_write(UC_ARM64_REG_SP, STACK + 0xF0000)
    uc.reg_write(UC_ARM64_REG_X30, STOP)
    state.pop('fault', None)
    try:
        uc.emu_start(pc, STOP, count=400000000)
    except UcError as e:
        state.setdefault('fault', 'stopped: %s at pc main+%x' % (e, uc.reg_read(UC_ARM64_REG_PC)))
    return uc.reg_read(UC_ARM64_REG_X0)

uc.reg_write(UC_ARM64_REG_CPACR_EL1, 0x300000)
holder = new(0x100); sizes = new(0x40)
uc.mem_write(sizes, struct.pack('<6Q', int(sub_mb * MB), int(fixed_mb * MB), int(raw_mb * MB), int(herm_mb * MB), int(oct_mb * MB), 450 * MB))
print('scene heap %.1f MB; "SubScene" %.1f MB; Fixed %g, Raw %g, Hermite %g, Octree %g MB' % (scene_mb, sub_mb, fixed_mb, raw_mb, herm_mb, oct_mb))
call(0x4010dc, holder, sizes)
for l in state['log']: print('  ' + l)
if 'fault' in state:
    print('  main+4010dc did not finish: ' + state['fault'])
    sys.exit(1)
h = struct.unpack('<17Q', uc.mem_read(holder, 0x88))
names = {1: 'VoxelSceneHeap', 2: 'VoxelSceneFixedHeap', 3: 'VoxelSceneRawDataUnitHeap', 5: 'VoxelSceneHermiteDataUnitHeap', 6: 'VoxelDisplayMeshUnitHeap',
         7: 'VoxelDisplayMeshAttrCreateUnitHeap', 8: 'VoxelSceneTempResourceHeap', 9: 'CoreSeparate0', 10: 'CoreSeparate1', 11: 'CoreSeparate2',
         12: 'CoreSeparate3', 13: 'CoreSeparate4', 14: 'CoreSeparate5'}
total = 0
for i, n in names.items():
    p = h[i]
    if not p: print('  %-36s NOT MADE' % n); continue
    start, size = struct.unpack('<QQ', uc.mem_read(p + 0x28, 16))
    lo, hi = min(p, start), max(p + 0xe0, start + size)
    span = hi - lo; p = lo
    if i != 1: total += span
    print('  %-36s at +%9.1f MB, %9.2f MB with its head' % (n, (p - ARENA) / MB, span / MB))
print('  the heaps inside take %.2f MB' % (total / MB))
vsh = h[1]
vt = struct.unpack('<Q', uc.mem_read(vsh, 8))[0]
fmax = struct.unpack('<Q', uc.mem_read(vt + 0x90, 8))[0]; falloc = struct.unpack('<Q', uc.mem_read(vt + 0x30, 8))[0]
left = call(fmax, vsh, 8)
print('  left in VoxelSceneHeap, largest piece: %.2f MB%s' % (left / MB, '  (' + state['fault'] + ')' if 'fault' in state else ''))
for b in blocks:
    p = call(falloc, vsh, int(b * MB) | 0x118, 0x40)
    left = call(fmax, vsh, 8)
    print('  a block of %g MB asked of VoxelSceneHeap: %s; largest piece left %.2f MB%s' % (b, 'given' if p else 'NOT GIVEN (null)', left / MB,
          '  (' + state['fault'] + ')' if 'fault' in state else ''))
print('  import stubs reached:', ', '.join('main+%x x%d' % kv for kv in sorted(state['plt'].items())))
