"""Extend the four OoT 1.1.1 pool adjustments with the Market loading changes."""
import hashlib
import struct


BUILD = 'E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348'
BASE_IPS = '7a31c084eb8df60f1e6e9a96b7aadb83edcd57c904fd188e0ff1968b1775c55f'


def extend(image, original, reserve=256):
    if image[0x484c06c:0x484c080].hex().upper() != BUILD:
        raise ValueError('requires the OoT 1.1.1 main image')
    if hashlib.sha256(original).hexdigest() != BASE_IPS:
        raise ValueError('requires the original four changes from the 6962 MiB profile')
    if not 1 <= reserve <= 512:
        raise ValueError('reserve must be 1..512 MiB')
    data = bytearray(original[:-4])
    words = []

    def replace(at, old, *new):
        if len(old) != len(new) or image[at:at + 4 * len(old)] != struct.pack(f'<{len(old)}I', *old):
            raise ValueError(f'unexpected instructions at main+{at:x}')
        data.extend(struct.pack('>IH', at + 0x100, len(new) * 4))
        data.extend(struct.pack(f'<{len(new)}I', *new))
        words.extend((at + 4*i, a, b) for i, (a, b) in enumerate(zip(old, new)))

    # A failed actor task calls AbortImpl through a wrapper. Print its two
    # inline names (64 bytes each) via OutputDebugString on this path only.
    # The tail branch preserves the original return address in the report.
    site, pad, abort = 0x3b37c3c, 0x3b8dd24, 0x34fc280
    if image[pad - 4:pad] != bytes.fromhex('c0035fd6') or image[pad + 28:pad + 32] != bytes.fromhex('7f2303d5'):
        raise ValueError('unexpected code bordering the alignment padding')
    replace(site, [0x97e71191], 0x94000000 | ((pad - site) // 4))
    replace(pad, [0] * 7,
            0x91005260, 0x52800801, 0xd40004e1,   # x19+0x14, 64, svc 0x27
            0x91019260, 0x52800801, 0xd40004e1,   # x19+0x64, 64, svc 0x27
            0x14000000 | (((abort - (pad + 24)) // 4) & 0x3ffffff))

    # NinVirtualAddressHeap reports the free physical memory to the resource
    # manager in two places (including an inlined query). Leave headroom for
    # concurrent loads. SUBS sets the flags for CSEL HI / B.LS, so a shortage
    # returns zero instead of wrapping around. Keep the 4 KiB page rounding.
    mov = 0xd2a00009 | (reserve << 9)   # mov x9, #reserve << 20
    subs = 0xeb090108                    # subs x8, x8, x9
    replace(0x7ef060, [0x9274cd09], mov)
    replace(0x7ef068, [0xf13ffd1f], subs)
    replace(0x7ef06c, [0xd1400529], 0x9274cd09)
    replace(0x7ef110, [0xf13ffd1f], mov)
    replace(0x7ef114, [0x540002e9], subs)
    replace(0x7ef118, [0x9274cd08], 0x540002c9)   # b.ls 0x7ef170
    replace(0x7ef11c, [0xd1400500], 0x9274cd00)
    return bytes(data) + b'EEOF', words
