"""vah.py <server> <log> [words]: OoT's NinVirtualAddressHeap, read from the emulator through emumem.py: the object the game keeps
at main+4e7f460, its first <words> words (0x40 if not given), and the name, start and size where a sead heap has them."""
import os, struct, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
EMUMEM = os.path.join(HERE, '..', '..', 'emu', 'emumem.py')
p = subprocess.Popen([sys.executable, '-I', EMUMEM, '--server', sys.argv[1], '--log', sys.argv[2]], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
def ask(line):
    p.stdin.write((line + '\n').encode()); p.stdin.flush()
def regions():
    ask('regions'); out = []
    while True:
        l = p.stdout.readline().decode().strip()
        if l == 'end' or not l: return out
        out.append(l.split())
def read(at, size):
    ask('read %x %x' % (at, size))
    if p.stdout.readline().decode().strip() != 'ok': return None
    return p.stdout.read(size)
rs = regions()
main = next(int(r[2], 16) for r in rs if r[0] == 'image' and r[1] == 'main')
for r in rs: print(' '.join(r))
ptr, = struct.unpack('<Q', read(main + 0x4e7f460, 8))
print('main %x; NinVirtualAddressHeap object at %x' % (main, ptr))
n = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x40
w = struct.unpack('<%dQ' % n, read(ptr, 8 * n))
for k in range(0, n, 4): print('+%03x: %s' % (8 * k, ' '.join('%16x' % x for x in w[k:k + 4])))
def cstr(at):
    b = read(at, 64)
    return b.split(b'\0')[0] if b else None
for k, x in enumerate(w):
    if x > 0x1000000:
        s = cstr(x)
        if s and len(s) > 3 and all(32 <= c < 127 for c in s): print('+%03x -> "%s"' % (8 * k, s.decode()))
ask('quit')
