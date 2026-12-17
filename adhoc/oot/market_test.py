"""python3 market_test.py MAIN_IMG PROFILE_DIR: check the prepared profile in Unicorn."""
import sys
from pathlib import Path

# The adjacent dis.py shadows the standard library module used by Unicorn.
here = str(Path(__file__).resolve().parent)
if sys.path and sys.path[0] == here:
    sys.path.pop(0)

import argparse
import random
import struct

from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_INTR
from unicorn.arm64_const import (UC_ARM64_REG_SP, UC_ARM64_REG_LR, UC_ARM64_REG_PC, UC_ARM64_REG_X0,
                                 UC_ARM64_REG_X1, UC_ARM64_REG_X8, UC_ARM64_REG_X19)

sys.path.insert(0, str(Path(here).parents[1]))
import oot_market as market
sys.path.pop(0)


def reject_wrong_inputs(image, original):
    # Check both version guards and the exact instructions overwritten by
    # the patch. A matching build ID alone doesn't rule out a modified image.
    def rejected(data, ips, reserve):
        try:
            market.extend(data, ips, reserve)
        except ValueError:
            return
        raise AssertionError('unexpected input accepted')

    rejected(image, original[:-1], 256)
    rejected(image, original, 0)
    rejected(image, original, 513)
    changed = bytearray(image)
    for addr in (0x484c06c, 0x3b37c3c, 0x3b8dd20, 0x3b8dd24, 0x3b8dd40,
                 0x7ef060, 0x7ef068, 0x7ef06c, 0x7ef110, 0x7ef114, 0x7ef118, 0x7ef11c):
        changed[addr] ^= 1
        rejected(changed, original, 256)
        changed[addr] ^= 1


def emulate(image, patch, margin):
    code = bytearray(image)
    pos = 5
    while patch[pos:pos + 4] != b'EEOF':
        off, size = struct.unpack_from('>IH', patch, pos)
        pos += 6
        off -= 0x100
        code[off:off + size] = patch[pos:pos + size]
        pos += size
    assert pos + 4 == len(patch)
    cpu = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
    for page in (0x7ef000, 0x3b37000, 0x3b8d000, 0x34fc000):
        cpu.mem_map(page, 4096)
        cpu.mem_write(page, bytes(code[page:page + 4096]))
    cpu.mem_map(0x10000, 4096)
    cpu.reg_write(UC_ARM64_REG_SP, 0x10000)
    rng = random.Random(257)
    cases = [0, 1, 4095, 4096, 1 << 32, 6193 << 20]
    cases.extend(margin + n for n in (-4096, -1, 0, 1, 4095, 4096, 65535, 65536, 69632))
    cases.extend(rng.randint(0, 7 << 30) for _ in range(1000))
    for free in cases:
        expected = max(0, free - margin) & ~4095
        cpu.reg_write(UC_ARM64_REG_X8, free)
        cpu.emu_start(0x7ef060, 0x7ef074, count=6)
        assert cpu.reg_read(UC_ARM64_REG_X0) == expected
        cpu.reg_write(UC_ARM64_REG_X8, free)
        cpu.reg_write(UC_ARM64_REG_X0, 123)
        cpu.emu_start(0x7ef110, 0x7ef174 if free <= margin else 0x7ef120, count=5)
        assert cpu.reg_read(UC_ARM64_REG_X0) == expected

    # The original fatal path must still run, with the same caller address.
    printed = []

    def output(uc, interrupt, _):
        assert interrupt == 2 and uc.reg_read(UC_ARM64_REG_X1) == 64
        printed.append(bytes(uc.mem_read(uc.reg_read(UC_ARM64_REG_X0), 64)))
        uc.reg_write(UC_ARM64_REG_X0, 0)

    cpu.hook_add(UC_HOOK_INTR, output)
    cpu.reg_write(UC_ARM64_REG_X19, 0x10800)
    cpu.mem_write(0x10814, b'A' * 64)
    cpu.mem_write(0x10864, b'B' * 64)
    cpu.emu_start(0x3b37c3c, 0x34fc280, count=9)
    assert cpu.reg_read(UC_ARM64_REG_PC) == 0x34fc280
    assert printed == [b'A' * 64, b'B' * 64]
    assert cpu.reg_read(UC_ARM64_REG_LR) == 0x3b37c40
    assert cpu.reg_read(UC_ARM64_REG_SP) == 0x10000
    print(f'{margin >> 20} MiB: {len(cases) * 2} free-memory checks and actor error path passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('profile', type=Path)
    args = parser.parse_args()
    image = args.image.read_bytes()
    patch = (args.profile / 'exefs_patches' / (market.BUILD + '.ips')).read_bytes()
    original = patch[:5 + 4 * 10] + b'EEOF'
    assert market.extend(image, original)[0] == patch
    assert (args.profile / 'texhalf').read_bytes() == b'256 release\n'
    reject_wrong_inputs(image, original)
    for mb in (1, 128, 256, 320, 384, 512):
        emulate(image, market.extend(image, original, mb)[0], mb << 20)
