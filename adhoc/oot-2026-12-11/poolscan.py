"""poolscan.py <server> <log> <heaps.txt> [name]: how much of a heap's span has been written (the emulator gives memory zeroed),
in 64 KB pages, and the furthest one; for the texture pool by default (agl::TextureDataMgr::InitializeHeap)."""
import os, struct, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
EMUMEM = os.path.join(HERE, '..', '..', 'emu', 'emumem.py')
name = sys.argv[4] if len(sys.argv) > 4 else 'agl::TextureDataMgr::InitializeHeap'
at = size = None
for line in open(sys.argv[3], encoding='utf-8', errors='replace'):
    c = line.rstrip('\n').split('\t')
    if len(c) > 18 and c[-1] == name: at, size = int(c[0], 16), int(c[4]); break
if at is None: raise SystemExit('no heap named %s in %s' % (name, sys.argv[3]))
p = subprocess.Popen([sys.executable, '-I', EMUMEM, '--server', sys.argv[1], '--log', sys.argv[2]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
def ask(line): p.stdin.write((line + '\n').encode()); p.stdin.flush()
ask('regions')
while p.stdout.readline().decode().strip() not in ('end', ''): pass
PAGE, CHUNK = 1 << 16, 1 << 16
written = 0; furthest = 0; unread = 0; files = []   # (texture files whole in the span: where, their size)
zero = bytes(PAGE)
o = 0
while o < size:
    n = min(CHUNK, size - o)
    ask('read %x %x' % (at + o, n))
    if p.stdout.readline().decode().strip() != 'ok': unread += n; o += n; continue
    b = p.stdout.read(n)
    for k in range(0, n, PAGE):
        if b[k:k + PAGE] != zero[:len(b[k:k + PAGE])]: written += 1; furthest = o + k + PAGE
    j = b.find(b'BNTX\0\0\0\0')
    while j >= 0:
        if b[j + 0x20:j + 0x24] == b'Ounc': files.append((o + j, struct.unpack_from('<I', b, j + 0x1c)[0] if j + 0x20 <= len(b) else 0))
        j = b.find(b'BNTX\0\0\0\0', j + 1)
    o += n
ask('quit')
MB = 1 << 20
print('%s: %.1f MB at %x; written %.1f MB (64 KB pages), the furthest at %.1f MB; unread %.1f MB' % (name, size / MB, at, written * PAGE / MB, furthest / MB, unread / MB))
print('texture files (BNTX, Ounc) whole in it: %d, %.1f MB by their headers' % (len(files), sum(sz for _, sz in files) / MB))
for at_, sz in files[:5]: print('  +%.1f MB: %d bytes' % (at_ / MB, sz))
