"""memserve.py: a helper for memtest that gives memory out of files (a test of memtest itself, and for memory that was saved).

  python3 -I memserve.py heap:<at>:<file>[:<offset in the file>] image:<name>:<at>:<module's start>:<file>[:<offset>] other:<at>:<file>[:<offset>] ...

(addresses and offsets in hex; a region is as long as its file from the offset on, up to a whole page)
"""
import os, sys

def main():
    regions = []
    for a in sys.argv[1:]:
        f = a.split(':')
        kind = f[0]
        if kind == 'image':
            name, at, base, path, off = f[1], int(f[2], 16), int(f[3], 16), f[4], int(f[5], 16) if len(f) > 5 else 0
        else:
            name, at, base, path, off = '', int(f[1], 16), 0, f[2], int(f[3], 16) if len(f) > 3 else 0
        size = (os.path.getsize(path) - off + 0xFFF) & ~0xFFF
        regions.append((kind, name, at, size, base, open(path, 'rb'), off))
    i, o = sys.stdin.buffer, sys.stdout.buffer
    while True:
        line = i.readline()
        if not line:
            return
        w = line.decode('ascii', 'replace').split()
        if w[:1] == ['regions']:
            for kind, name, at, size, base, _, _ in regions:
                if kind == 'image':
                    o.write(b'image %s %x %x %x\n' % (name.encode(), at, size, base))
                else:
                    o.write(b'%s %x %x\n' % (kind.encode(), at, size))
            o.write(b'end\n')
        elif w[:1] == ['read'] and len(w) == 3:
            at, n = int(w[1], 16), int(w[2], 16)
            for kind, name, r_at, size, base, f, off in regions:
                if r_at <= at and at + n <= r_at + size and n <= 1 << 24:
                    f.seek(off + at - r_at)
                    data = f.read(n)
                    o.write(b'ok\n' + data + bytes(n - len(data)))
                    break
            else:
                o.write(b'no\n')
        else:
            o.write(b'no\n')
        o.flush()

main()
