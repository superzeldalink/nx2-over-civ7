"""IPS patch files as nx2-flow's loader and Atmosphere read them: offsets are those of the NSO's memory image plus 0x100."""


def build(hunks):
    """hunks: [(memory offset, bytes)] -> the file's bytes (IPS, or IPS32 when an offset needs it)"""
    big = any(at + 0x100 + len(b) > 0xFFFFFF for at, b in hunks)
    out = bytearray(b'IPS32' if big else b'PATCH')
    for at, b in sorted(hunks):
        at += 0x100
        if not big and at == 0x454F46: raise ValueError('an offset that reads as "EOF"')
        for i in range(0, len(b), 0xFFFF):
            piece = b[i:i + 0xFFFF]
            out += (at + i).to_bytes(4 if big else 3, 'big') + len(piece).to_bytes(2, 'big') + piece
    return bytes(out + (b'EEOF' if big else b'EOF'))
