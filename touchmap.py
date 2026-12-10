"""touchmap.py <log> <heap start hex> [size MB]: the [touch] map of a loader log from an address on, 32 cells (4 MB each) a line."""
import re, sys
def cells(path):
    out = {}
    for l in open(path, 'rb'):
        l = l.decode('utf-8', 'replace')
        m = re.search(r'\[touch\]\s+(?:0x)?([0-9a-f]+): \d+ MB mapped, \d+ written to, \d+ not readable \|(.{64})\|', l)
        if m:
            base = int(m.group(1), 16)
            for k, c in enumerate(m.group(2)): out[base + k * (4 << 20)] = c
    return out
if __name__ == '__main__':
    c = cells(sys.argv[1]); start = int(sys.argv[2], 16); size = int(sys.argv[3]) if len(sys.argv) > 3 else 4852
    first = start & ~((4 << 20) - 1)
    print('cells begin %d MB before the start' % ((start - first) >> 20))
    for row in range(0, size, 128):
        print('%5d |%s|' % (row, ''.join(c.get(first + (row + 4 * k << 20), ' ') for k in range(32))))
