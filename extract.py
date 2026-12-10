"""Extract one file of a NUP: extract.py <nup> <path in the package> <out> [package index, -1 the last]"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nup


def read(f, toc, package, want):
    sb, pk, dirs, files, ch = toc
    out = []
    nup.walk(dirs, files, ch, pk[package]['root'], '', out)
    for path, i in out:
        if path == want:
            fl = files[i]
            f.seek(fl['at'])
            data = f.read(fl['kept'])
            if fl['codec'] == 1:
                data = subprocess.run(['zstd', '-d', '-c'], input=data, capture_output=True, check=True).stdout
            elif fl['codec'] != 0:
                raise SystemExit('codec %d is not read here' % fl['codec'])
            if len(data) != fl['size']: raise SystemExit('%s: %d bytes where %d are expected' % (want, len(data), fl['size']))
            return data
    return None


if __name__ == '__main__':
    f = open(sys.argv[1], 'rb')
    data = read(f, nup.parse(f), int(sys.argv[4]) if len(sys.argv) > 4 else -1, sys.argv[2])
    if data is None: raise SystemExit('not found')
    open(sys.argv[3], 'wb').write(data)
    print(sys.argv[2], len(data))
