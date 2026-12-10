# printable strings of a data file, in order (ASCII and UTF-8 runs of 3 and more)
import sys, re
d = open(sys.argv[1], 'rb').read()
n = int(sys.argv[2]) if len(sys.argv) > 2 else 3
seen = []
for m in re.finditer(rb'[\x20-\x7e\x80-\xf4]{%d,}' % n, d):
    try: s = m.group().decode('utf-8')
    except UnicodeDecodeError: s = m.group().decode('latin-1')
    seen.append(s)
print(' | '.join(seen))
