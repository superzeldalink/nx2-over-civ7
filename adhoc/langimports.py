import sys
sys.path.insert(0, '.')
import imports
for path in sys.argv[1:]:
    img = open(path, 'rb').read()
    slots, stubs = imports.imports(img)
    names = set(slots.values()) if isinstance(slots, dict) else set()
    names |= set(stubs.keys()) if isinstance(stubs, dict) else set()
    hit = sorted(n for n in names if any(w in n for w in ('Language', 'Region', 'Locale', 'GetDesired')))
    print(path.split('/')[-2])
    for n in hit:
        print('   ', n)
