"""texhalf_test.py <nup> [--every N]: the loader's texhalf.c (built for the PC) against texmip.py, for the game's texture files.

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
TOP = os.path.dirname(TOOLS) if os.path.basename(TOOLS) == 'nx2-fit' else TOOLS  # the workspace: the folder above , or the tools' own folder at the root of a clone of nx2-over-civ7
SRC = os.path.join(TOP, 'nx2-flow', 'loader', 'runtime', 'texhalf.c')
LIB = os.path.join(tempfile.mkdtemp(prefix='texhalf-'), 'libtexhalf.so')  # (built afresh each run)
_lib = None


def lib():
    global _lib
    if _lib is None:
        _lib = ctypes.CDLL(LIB)
        _lib.nx2_texhalf_file.restype = ctypes.c_void_p
        _lib.nx2_texhalf_file.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    return _lib


def one(args):
    nupf, p = args
    st = T._open(nupf)
    d, _ = T.unzs(st, T.raw(st['f'], st['toc'], st['paths'][p]))
    want, done, reason = T.smaller(d, 512)
    buf = ctypes.create_string_buffer(bytes(d), len(d))
    base = ctypes.addressof(buf)
    r = lib().nx2_texhalf_file(base, 512)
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
    if lib().nx2_texhalf_file(base, 512): return p, 'made smaller a second time'
    return p, 'same: changed'


def main():
    a = sys.argv[1:]
    every = int(a[a.index('--every') + 1]) if '--every' in a else 1
    subprocess.run(['gcc', '-O2', '-Wall', '-shared', '-fPIC', '-DNX2_TEXHALF_TEST', '-o', LIB, SRC], check=True)
    st = T._open(a[0])
    ps = T.tex_paths(st)[::every]
    res = collections.Counter(); bad = []
    with multiprocessing.Pool(16) as pool:
        for p, r in pool.imap_unordered(one, [(a[0], p) for p in ps], 16):
            res[r.split(' (')[0] if r.startswith('changed here') else r] += 1
            if not r.startswith('same'): bad.append((p, r))
    print('%d files: %s' % (len(ps), dict(res)))
    for p, r in bad[:12]: print('  %s: %s' % (p, r))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
