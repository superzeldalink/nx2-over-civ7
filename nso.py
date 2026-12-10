"""An NSO's memory image (code, read-only data, data), unpacked. LZ4 is done here; a ZBIC part (system 22's way) is written again
as Zstandard by zbic2zstd (the loader's zbic.c built for this computer, beside this file) and unpacked by the zstd program."""
import os, struct, subprocess, tempfile


def zbic(raw, n):
    here = os.path.dirname(os.path.abspath(__file__))
    with tempfile.TemporaryDirectory() as tmp:
        a, b = os.path.join(tmp, 'in'), os.path.join(tmp, 'out')
        open(a, 'wb').write(raw)
        subprocess.run([os.path.join(here, 'zbic2zstd'), a, b], check=True)
        out = subprocess.run(['zstd', '-d', '-c', b], capture_output=True, check=True).stdout
    if len(out) != n: raise ValueError('ZBIC part: %d bytes where %d are expected' % (len(out), n))
    return out


def lz4_block(src, n):
    out = bytearray()
    i, end = 0, len(src)
    while i < end:
        t = src[i]; i += 1
        lit = t >> 4
        if lit == 15:
            while True:
                b = src[i]; i += 1; lit += b
                if b != 255: break
        out += src[i:i + lit]; i += lit
        if i >= end: break
        off = src[i] | src[i + 1] << 8; i += 2
        m = t & 15
        if m == 15:
            while True:
                b = src[i]; i += 1; m += b
                if b != 255: break
        m += 4
        s = len(out) - off
        if off >= m:
            out += out[s:s + m]
        else:
            for k in range(m): out.append(out[s + k])
    if len(out) != n: raise ValueError('LZ4 block: %d bytes where %d are expected' % (len(out), n))
    return bytes(out)


def image(nso):
    """(image bytes, build id hex, [(memory offset, size) of text, ro, data], bss size)"""
    if nso[:4] != b'NSO0': raise ValueError('not an NSO')
    flags = struct.unpack_from('<I', nso, 12)[0]
    segs = [struct.unpack_from('<IIII', nso, 0x10 + k * 0x10) for k in range(3)]
    packed = struct.unpack_from('<III', nso, 0x60)
    img = bytearray(max(s[1] + s[2] for s in segs))
    for k, (file_at, mem_at, size, _) in enumerate(segs):
        raw = nso[file_at:file_at + packed[k]]
        img[mem_at:mem_at + size] = raw[:size] if not flags >> k & 1 else zbic(raw, size) if raw[:4] == b'ZBIC' else lz4_block(raw, size)
    return bytes(img), nso[0x40:0x60].hex().upper(), [(s[1], s[2]) for s in segs], segs[2][3]
