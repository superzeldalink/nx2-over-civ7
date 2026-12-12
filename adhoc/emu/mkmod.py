"""mkmod.py [--told MB] <out mod folder> <heap MB> <words: comma list of foliage,tex or -> [Name=KB ...]
An emulator mod for Ocarina of Time (build E0F3CCFA...) that puts the game in a console's condition: the game's own table of heaps
with the sizes given (romfs/System/HeapSize/...), the console recipe's words asked for (exefs/<build>.ips), and the word that fixes
the heap the game asks for at <heap MB> (the console: what it is told less 2802 MB), since the emulator always gives 12 GiB.
<heap MB>: 0 leaves the heap as the emulator makes it (6860 MB); under 4096, one word at main+260bbe8 (mov x19, #heap); from 5567
to 6860, one word at main+260bbe4 (the 2802 MB the game takes off what it is told, made larger: the emulator tells it of 9662 MB).
--told: what the game is told, if not 9662 (6192 with EDEN_NX2_APP_POOL_MIB=6339, as on the console); from 4096 MB on, the heap
is then made by the second word (what is taken off what it is told), which any heap from told - 4094 to told can use."""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
import heapdef
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..'))
TOP = os.path.dirname(TOOLS) if os.path.basename(TOOLS) == 'nx2-fit' else TOOLS  # the workspace: the folder above , or the tools' own folder at the root of a clone of nx2-over-civ7
BUILD = 'E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348'
movz = lambda rd, v, x=0: (0xD2800000 if x else 0x52800000) | ((v >> 16 and 1) << 21) | (((v >> 16) or v) & 0xFFFF) << 5 | rd
WORDS = {'foliage': [(0x2C00934, 0x52A15000)],                                    # the foliage pool 248 -> 168 MB
         'tex': [(0x344D78, 0x52818003), (0xC30C24, 0x52818003), (0xC30C2C, 0x52818004)]}   # three textures 12288 -> 3072

def main():
    a = sys.argv[1:]; told = 9662
    if a[0] == '--told': told = int(a[1]); a = a[2:]
    out, heap_mb, words = a[0], int(a[1]), a[2]
    sizes = dict((x.split('=')[0], int(x.split('=')[1])) for x in a[3:])
    assert heap_mb % 2 == 0, 'a multiple of 2 MB'
    if not heap_mb: recs = []
    elif heap_mb < 4096: recs = [(0x260BBE8, 0xD2A00000 | ((heap_mb << 20 >> 16) & 0xFFFF) << 5 | 19)]     # mov x19, #<heap>
    else:
        apart = told - heap_mb                # what is taken off what the game is told, MB
        assert 0 < apart < 4096, 'a heap from %d to %d MB when told %d' % (told - 4094, told - 2, told)
        recs = [(0x260BBE4, 0xF2A00009 | ((0x10000 - (apart << 4)) & 0xFFFF) << 5)]                          # movk x9, #-apart's high half, lsl #16
    for w in words.split(','):
        if w != '-': recs += WORDS[w]
    os.makedirs(os.path.join(out, 'exefs'), exist_ok=True)
    open(os.path.join(out, 'exefs', BUILD + '.ips'), 'wb').write(
        b'IPS32' + b''.join(struct.pack('>IH', o + 0x100, 4) + struct.pack('<I', v) for o, v in sorted(recs)) + b'EEOF')
    raw = open(os.path.join(TOP, 'oot-heapdef', 'heapdef.original.byml'), 'rb').read()
    have = heapdef.table(raw)
    for n in sizes: assert n in have, n
    if sizes:
        d = os.path.join(out, 'romfs', 'System', 'HeapSize'); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'Product.Nin_Ounce_NVN2.HeapDef.byml.zs'), 'wb').write(heapdef.packed(heapdef.with_sizes(raw, sizes)))
    if not recs: os.remove(os.path.join(out, 'exefs', BUILD + '.ips')); os.rmdir(os.path.join(out, 'exefs'))
    print('%s: heap %d MB%s, words %s, %s' % (os.path.basename(out), heap_mb, ' (told %d)' % told if heap_mb >= 4096 else '', words, ', '.join('%s %d MB (was %d)' % (n, kb >> 10, have[n][0] >> 10) for n, kb in sizes.items())))

main()
