import sys
sys.path.insert(0, '.')
import imports
img = open(sys.argv[1], 'rb').read()
slots, stubs = imports.imports(img)
names = set(stubs.keys()) if isinstance(stubs, dict) else set()
names |= set(slots.values()) if isinstance(slots, dict) else set()
for n in sorted(names):
    if 'audio' in n:
        print('%8x  %s' % (stubs.get(n, 0), n))
