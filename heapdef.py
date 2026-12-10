"""A game's table of heaps (HeapDef, a BYML): read, and written again with other sizes."""
import collections, struct


def _strings(d, at):
    n = struct.unpack_from('<I', d, at)[0] >> 8
    offs = struct.unpack_from('<%dI' % (n + 1), d, at + 4)
    return [bytes(d[at + offs[i]:d.index(b'\0', at + offs[i])]).decode() for i in range(n)]


def _entries(d, keys, off):
    assert d[off] == 0xC1, 'not a dictionary at %x' % off
    for i in range(struct.unpack_from('<I', d, off)[0] >> 8):
        e = off + 4 + 8 * i
        yield keys[struct.unpack_from('<I', d, e)[0] & 0xFFFFFF], d[e + 3], e + 4


def table(d):
    """name -> (size KB, parent name), in the table's order"""
    assert d[:2] == b'YB', 'not a little-endian BYML'
    _, hk, st, root = struct.unpack_from('<HIII', d, 2)
    keys, values = _strings(d, hk), _strings(d, st) if st else []
    heaps = next(struct.unpack_from('<I', d, at)[0] for k, t, at in _entries(d, keys, root) if k == 'Heaps')
    out = collections.OrderedDict()
    for name, t, at in _entries(d, keys, heaps):
        size, parent = None, ''
        for k, tt, vat in _entries(d, keys, struct.unpack_from('<I', d, at)[0]):
            if k == 'Size' and tt == 0xD1: size = struct.unpack_from('<i', d, vat)[0]
            if k == 'Parent' and tt == 0xA0: parent = values[struct.unpack_from('<I', d, vat)[0]]
        out[name] = (size, parent)
    return out


def with_sizes(d, sizes):
    """the table's bytes with the sizes (name -> KB) given; every name must be in it"""
    d = bytearray(d)
    _, hk, st, root = struct.unpack_from('<HIII', d, 2)
    keys = _strings(d, hk)
    heaps = next(struct.unpack_from('<I', d, at)[0] for k, t, at in _entries(d, keys, root) if k == 'Heaps')
    done = set()
    for name, t, at in _entries(d, keys, heaps):
        if name not in sizes: continue
        for k, tt, vat in _entries(d, keys, struct.unpack_from('<I', d, at)[0]):
            if k == 'Size':
                assert tt == 0xD1, 'the size of %s is not a 32-bit integer' % name
                struct.pack_into('<i', d, vat, sizes[name])
                done.add(name)
    assert done == set(sizes), 'not in the table: %s' % sorted(set(sizes) - done)
    return bytes(d)


def packed(d):
    """as a .zs file: one Zstandard frame of raw blocks, no dictionary named (it unpacks the same whatever dictionary the reader has)"""
    size = len(d)
    out = b'\x28\xb5\x2f\xfd'
    if size < 256: out += bytes([0x20, size])
    elif size < 65536 + 256: out += bytes([0x60]) + struct.pack('<H', size - 256)
    else: out += bytes([0xA0]) + struct.pack('<I', size)
    blocks = [d[i:i + 0x10000] for i in range(0, size, 0x10000)] or [b'']
    for k, b in enumerate(blocks):
        out += struct.pack('<I', (k == len(blocks) - 1) | len(b) << 3)[:3] + b
    return out
