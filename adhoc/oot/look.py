import sys, json, re
top = ''
t = json.load(open(top + 'oot-heapdef/heapdef.json', encoding='utf-8'))
print('top keys', list(t.keys()))
for k, v in t.items():
    if k != 'Heaps': print(k, str(v)[:600])
h = t['Heaps']
for n in ('DynamicTextureAllocatorMem', 'AglFrame', 'ModelWorkBuffer', 'MaxDisplayListSize', 'Graphics', 'ゲームグラフィックス', 'TextureHeap'):
    print(n, h.get(n))
print('children of Graphics:', [(n, v) for n, v in h.items() if isinstance(v, dict) and v.get('Parent') == 'Graphics'])
log = top + 'logs/nx2-flow/0400486024dec000/'
for f in ('log.txt', 'log.prev.txt'):
    print('==', f)
    n = 0
    for line in open(log + f, encoding='utf-8', errors='replace'):
        if re.search(r'\[heaps\].*(CreateModelScene|ゲームグラフィックス|gsys::SystemTask|ProbeHeap|Foliage Scene)', line): print(line.rstrip()[:230])
        if line.startswith('[nvn]') and ('40c70' in line or 'pool' in line.lower()) and n < 14: n += 1; print(line.rstrip()[:230])
