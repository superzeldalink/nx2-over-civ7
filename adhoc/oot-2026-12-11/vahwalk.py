"""vahwalk.py <server> <log> [most]: walk NinVirtualAddressHeap's list at +0x40 (its nodes 0x58 into each entry) and print each
entry's first words, to see what the entries are; then sizes by kind if the entries carry them."""
import os, struct, subprocess, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
EMUMEM = os.path.join(HERE, '..', '..', 'emu', 'emumem.py')
p = subprocess.Popen([sys.executable, '-I', EMUMEM, '--server', sys.argv[1], '--log', sys.argv[2]], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
def ask(line): p.stdin.write((line + '\n').encode()); p.stdin.flush()
def read(at, size):
    ask('read %x %x' % (at, size))
    return p.stdout.read(size) if p.stdout.readline().decode().strip() == 'ok' else None
def q(at): b = read(at, 8); return struct.unpack('<Q', b)[0] if b else None
def cstr(at):
    b = read(at, 64)
    if not b: return None
    s = b.split(b'\0')[0]
    return s.decode() if len(s) > 2 and all(32 <= c < 127 for c in s) else None
ask('regions')
while p.stdout.readline().decode().strip() not in ('end', ''): pass
OBJ = 0x1146a10020
most = int(sys.argv[3]) if len(sys.argv) > 3 else 30
head = OBJ + 0x40
node = q(head); k = 0; rows = []
while node and node != head and k < most:
    e = node - 0x58
    w = struct.unpack('<16Q', read(e, 128))
    rows.append((e, w)); node = w[0x58 // 8]; k += 1
for e, w in rows[:12]:
    print('%x: %s' % (e, ' '.join('%x' % x for x in w)))
    for j, x in enumerate(w):
        if x > 0x80000000 and x < 0x90000000 or 0x1000000000 < x < 0x3000000000:
            s = cstr(x)
            if s: print('    +%02x -> "%s"' % (8 * j, s))
ask('quit')
