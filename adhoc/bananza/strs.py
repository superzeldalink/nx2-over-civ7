import sys, re
d = open(sys.argv[1],'rb').read()
pats = [b'SubScene', b'SceneHeap', b'VoxelSceneFixed', b'HeapSizeDB', b'SequenceHeap', b'StationedHeap', b'HeapDef', b'MultimediaHeap', b'Sequence\0', b'Scene\0', b'Stationed\0', b'Reserved\0',b'RootHeap']
for p in pats:
    for m in re.finditer(re.escape(p), d):
        a = m.start()
        # expand to full string
        s = a
        while s>0 and d[s-1]!=0: s-=1
        e = d.index(b'\0', a)
        print(hex(s), d[s:e][:100])
