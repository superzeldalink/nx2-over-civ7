"""lay.py <log> <heaps.txt> <table .byml> <module order .json>: the run's measured heaps, and the table's for those not measured,
over the log's map of written memory (4 MB cells)."""
import os, sys, re, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heapdef
log, heaps, table, order = sys.argv[1:5]
MB = 1 << 20
cells = {}
for l in open(log, 'rb'):
    l = l.decode('utf-8', 'replace')
    m = re.search(r'\[touch\]\s+(?:0x)?([0-9a-f]+): \d+ MB mapped, \d+ written to, \d+ not readable \|(.{64})\|', l)
    if m:
        base = int(m.group(1), 16)
        for k, c in enumerate(m.group(2)): cells[base + k * 4 * MB] = c
R = []
for l in open(heaps, encoding='utf-8', errors='replace'):
    if l.startswith('#') or '\t' not in l: continue
    R.append(l.rstrip('\n').split('\t'))
root = int(R[0][0], 16)
def cover(a, b):
    """(never written MB, written MB (by tenths), unreadable MB, the map as text) of [a, b) bytes"""
    never = wr = un = 0.0; text = ''
    c = a & ~(4 * MB - 1)
    while c < b:
        ch = cells.get(c, ' ')
        part = (min(b, c + 4 * MB) - max(a, c)) / MB
        if ch == '.': never += part
        elif ch == '#': wr += part
        elif ch == '?': un += part
        elif ch.isdigit(): wr += part * (int(ch) + 0.5) / 10; never += part * (9.5 - int(ch)) / 10
        text += ch; c += 4 * MB
    return never, wr, un, text
def say(depth, name, a, size, note=''):
    n, w, u, t = cover(a, a + size)
    if len(t) > 110: t = t[:54] + '~' + t[-55:]
    print('%s%-28s +%7.1f %7.1f MB: never %7.1f, written %6.1f, unread %5.1f %s |%s|' % ('  ' * depth, name[:28], (a - root) / MB, size / MB, n, w, u, note, t))
seen = set()
for p in R:
    at, d, size, gone = int(p[0], 16), int(p[1]), int(p[4]), p[8]
    if gone == '1' or size < 3 * MB: continue
    say(d, p[-1], int(p[3], 16), size, p[6] + (' free %d MB' % (int(p[9]) >> 20) if p[6] == 'exp' else ''))
    if d == 3: seen.add(p[-1])
# those after the last measured module heap, by the table
t = heapdef.table(open(table, 'rb').read())
mods = [p for p in R if p[1] == '3' and p[8] != '1']
last = max(int(p[3], 16) + int(p[4]) for p in mods)
big = [p for p in R if p[-1] == 'ModuleSystem' and int(p[4]) > (1 << 30)][0]
end = int(big[3], 16) + int(big[4]) - int(big[9])
print('measured module heaps end at +%.1f MB; the modules\' heap is used up to +%.1f MB (its free block is at its end, if it is one block)' % ((last - root) / MB, (end - root) / MB))
names = [n for i, n in json.load(open(order))]
at = last
start = names.index('Effect')
print('by the table from there on (each may be up to some MB earlier; no heap is assumed made smaller):')
for n in names[start:]:
    kb = t.get(n, (None, ''))[0]
    if not kb or kb <= 0: continue
    if n in ('Porter',): continue
    say(3, n, at, kb * 1024, 'table')
    at += kb * 1024 + 0x100
print('ends at +%.1f MB by the table' % ((at - root) / MB))
