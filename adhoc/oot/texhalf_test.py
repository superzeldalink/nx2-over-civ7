"""texhalf_test.py <nup> [--every N] [--side N]: compare the loader with texmip.py at the selected threshold (default 512).

For each romfs/Tex file: unpacked, given to nx2_texhalf_file() in a buffer as the game would have it before its relocation, and
the result compared with texmip.smaller() (the files the emulator showed right): the same bytes up to the new end (with the
mark texhalf.c puts at the relocation table's +0x0C), or both leave the file as it is. Then the same buffer a second time: it
must be left as it is (a file relocated again isn't made smaller twice).

Game files are data here: nothing of them runs. Run with python3 -I."""
import os, sys, ctypes, subprocess, collections, multiprocessing, struct, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import texmip as T

TOOLS = os.path.abspath(os.path.join(HERE, '..', '..'))
TOP = os.path.dirname(TOOLS) if os.path.basename(TOOLS) == 'nx2-fit' else TOOLS
SRC = os.path.join(TOP, 'nx2-flow', 'loader', 'runtime', 'texhalf.c')


def load_library(path):
    global transform
    transform = ctypes.CDLL(path).nx2_texhalf_file
    transform.restype = ctypes.c_void_p
    transform.argtypes = [ctypes.c_void_p, ctypes.c_uint32]


def one(args):
    nupf, p, side = args
    st = T._open(nupf)
    d, _ = T.unzs(st, T.raw(st['f'], st['toc'], st['paths'][p]))
    want, done, reason = T.smaller(d, side)
    buf = ctypes.create_string_buffer(bytes(d), len(d))
    base = ctypes.addressof(buf)
    r = transform(base, side)
    got = buf.raw
    if want is None:
        if r: return p, 'changed here, not by texmip (%s)' % reason
        if got != d: return p, 'left as it is, but bytes were written'
        return p, 'same: left'
    if not r: return p, 'texmip changed it, this left it'
    n = len(want)
    w = bytearray(want)
    rlt = struct.unpack_from('<I', w, 0x18)[0]
    struct.pack_into('<I', w, rlt + 0xc, 0x464C4148)
    if r - base != rlt: return p, 'the table is at +%x, texmip has it at +%x' % (r - base, rlt)
    if got[:n] != bytes(w):
        k = next(i for i in range(n) if got[i] != w[i])
        return p, 'differs at +%x of %x' % (k, n)
    if transform(base, side): return p, 'made smaller a second time'
    return p, 'same: changed'


def main():
    a = sys.argv[1:]
    every = int(a[a.index('--every') + 1]) if '--every' in a else 1
    side = int(a[a.index('--side') + 1]) if '--side' in a else 512
    if not 1 <= side <= 0xffffffff:
        sys.exit('--side must be a positive 32-bit integer')
    st = T._open(a[0])
    ps = T.tex_paths(st)[::every]
    res = collections.Counter(); bad = []
    with tempfile.TemporaryDirectory(prefix='texhalf-') as tmp:
        lib = os.path.join(tmp, 'libtexhalf.so')
        subprocess.run(['gcc', '-O2', '-Wall', '-shared', '-fPIC', '-DNX2_TEXHALF_TEST', '-o', lib, SRC], check=True)
        with multiprocessing.Pool(16, initializer=load_library, initargs=(lib,)) as pool:
            for p, r in pool.imap_unordered(one, [(a[0], p, side) for p in ps], 16):
                res[r.split(' (')[0] if r.startswith('changed here') else r] += 1
                if not r.startswith('same'): bad.append((p, r))
    print('%d files: %s' % (len(ps), dict(res)))
    for p, r in bad[:12]: print('  %s: %s' % (p, r))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
