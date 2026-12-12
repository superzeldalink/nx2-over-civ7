# candidate tables for the third trial, from the game's own table; nothing outside this folder is written
import sys, os, struct, json, glob
TOP = ''
sys.path.insert(0, TOP + 'nx2-fit')
import heapdef, zs
OUT = os.path.dirname(os.path.abspath(__file__))
original = open(TOP + 'oot-heapdef/heapdef.original.byml', 'rb').read()
orig = heapdef.table(original)
j = json.load(open(TOP + 'oot-heapdef/heapdef.json', encoding='utf-8'))['Heaps']
assert all(orig[n][0] == v.get('Size') for n, v in j.items()) and len(orig) == len(j), 'the byml and the json differ'
sd = TOP + 'sd/nx2-flow/0400486024dec000/'
def diff(t): return {n: (orig[n][0], t[n][0]) for n in orig if t[n][0] != orig[n][0]}
now = heapdef.table(zs.unpack(open(sd + 'fit-next.zs', 'rb').read()))
held = heapdef.table(zs.unpack(open(glob.glob(sd + 'mods/**/*.zs', recursive=True)[0], 'rb').read()))
print('told in sd:', open(sd + 'told').read(), '| fit-state:', open(sd + 'fit-state.txt').read().replace('\n', ' / '))
print('table in place (mods):', {n: '%d > %d MB' % (a >> 10, b >> 10) for n, (a, b) in diff(held).items()})
print('trial 2 (fit-next):   ', {n: '%d > %d MB' % (a >> 10, b >> 10) for n, (a, b) in diff(now).items()})
trial2 = {n: b for n, (a, b) in diff(now).items()}
A = dict(trial2); A['ゲームグラフィックス'] = trial2['ゲームグラフィックス'] - 80 * 1024
B = dict(A); B['DynamicTextureAllocatorMem'] = orig['DynamicTextureAllocatorMem'][0] - 96 * 1024; B['Graphics'] = orig['Graphics'][0] - 96 * 1024
for name, sizes, told in (('trial3a', A, 6654 - 80), ('trial3b', B, 6654 - 80 - 96)):
    t = heapdef.with_sizes(original, sizes)
    open(os.path.join(OUT, name + '.byml'), 'wb').write(t)
    z = heapdef.packed(t)
    assert zs.unpack(z) == t
    open(os.path.join(OUT, name + '.zs'), 'wb').write(z)
    open(os.path.join(OUT, name + '.told'), 'w').write('%d' % told)
    tt = heapdef.table(t)
    apart = tt['VirtualAddressMemory'][0] >> 10
    heap = (told & ~1) - apart
    fixed = sum(kb for kb, parent in tt.values() if not parent and kb and kb > 0) >> 10
    print(name, 'told', told, 'heap', heap, 'MB; beside the heap', 6194 - heap, 'MB; roots of the table', fixed, 'MB; heap + 64 <= 6194:', heap + 64 <= 6194, '; roots <= heap:', fixed <= heap)
    print('   differs from the game\'s own table in:', {n: '%d > %d MB (%d KB)' % (a >> 10, b >> 10, b) for n, (a, b) in diff(tt).items()})
