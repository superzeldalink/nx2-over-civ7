#!/usr/bin/env python3
"""Set the system resource size of a main.npdm.

    python3 -I npdm_sysres.py <main.npdm in> <main.npdm out> <MB>

The size is the 32-bit word at 0x14 of the META header, which the signature does not cover (the ACID and ACI0 parts,
which kaiHEN checks against the game's own, are left as they are). The npdm to start from is the host title's own, which
kaiHEN saves as /kaihen/bin/game/main.npdm; the result goes to /kaihen/contents/<title id>/exefs/main.npdm (the one the
system's loader reads for the process's settings) and .../homebrew/main.npdm.

Civilization VII's own is 2 MB. 24 MB is what is on the card since 2026-12-08 (the most seen in use: 5.4 MB).
"""
import struct
import sys


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    data = bytearray(open(sys.argv[1], 'rb').read())
    if data[:4] != b'META' or len(data) < 0x80:
        sys.exit('not a main.npdm (no META at its start)')
    mb = int(sys.argv[3])
    if not 0 <= mb <= 510 or mb % 2:
        sys.exit('MB: an even figure from 0 to 510 (the system takes it in steps of 2 MB)')
    was, = struct.unpack_from('<I', data, 0x14)
    struct.pack_into('<I', data, 0x14, mb << 20)
    open(sys.argv[2], 'wb').write(data)
    print(f'system resource: {was >> 20} MB -> {mb} MB')


if __name__ == '__main__':
    main()
