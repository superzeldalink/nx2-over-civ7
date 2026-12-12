"""vahall.py <server> <log> <out.tsv>: every entry of NinVirtualAddressHeap's list (nodes 0x58 in): its address, size (+0x30),
name (+0x20); written as a table, then sums by kind of file and by the name's first part."""
import os, struct, subprocess, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
EMUMEM = os.path.join(HERE, '..', '..', 'emu', 'emumem.py')
p = subprocess.Popen([sys.executable, '-I', EMUMEM, '--server', sys.argv[1], '--log', sys.argv[2]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
def ask(line): p.stdin.write((line + '\n').encode()); p.stdin.flush()
def read(at, size):
    ask('read %x %x' % (at, size))
    return p.stdout.read(size) if p.stdout.readline().decode().strip() == 'ok' else None
ask('regions')
while p.stdout.readline().decode().strip() not in ('end', ''): pass
OBJ = 0x1146a10020
head = OBJ + 0x40
node = struct.unpack('<Q', read(head, 8))[0]; rows = []
while node and node != head and len(rows) < 20000:
    e = node - 0x58
    w = struct.unpack('<12Q', read(e, 96))
    b = read(w[4], 128) if w[4] else None
    name = b.split(b'\0')[0].decode('utf-8', 'replace') if b else '?'
    rows.append((e, w[6], name)); node = w[11]
ask('quit')
with open(sys.argv[3], 'w') as f:
    for e, s, n in rows: f.write('%x\t%d\t%s\n' % (e, s, n))
MB = 1 << 20
print('%d entries, %.1f MB' % (len(rows), sum(s for _, s, _ in rows) / MB))
kind = collections.Counter(); first = collections.Counter(); cnt = collections.Counter()
for _, s, n in rows:
    ext = n.rsplit('.', 1)[-1] if '.' in n else '-'
    kind[n.split('/')[0] + ' .' + ext] += s
    base = n.split('/')[-1].split('.')[0]
    part = '_'.join(base.split('_')[:2])
    first[part] += s; cnt[part] += 1
for k, s in kind.most_common(15): print('  %-40s %8.1f MB' % (k, s / MB))
print('by name:')
for k, s in first.most_common(40): print('  %-40s %8.1f MB  %5d' % (k, s / MB, cnt[k]))
