# lists the files of the game's package whose path matches a regex (data only)
import sys, re
sys.path.insert(0, '.')
import nup, nx2fit
f = open(sys.argv[1], 'rb')
toc = nup.parse(f)
paths = nx2fit.files_of(toc)
pat = re.compile(sys.argv[2], re.I)
n = 0
for p in sorted(paths):
    if pat.search(p):
        n += 1
        if n <= int(sys.argv[3]) if len(sys.argv) > 3 else 80: print(p)
print(n, 'of', len(paths), 'paths match')
