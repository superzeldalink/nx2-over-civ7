import json, sys
v = json.load(open('rom/romfs_RSDB_VoxelHeapSize.Product.200.rstbl.byml.zs.json'))
h = json.load(open('rom/romfs_RSDB_HeapSize.Product.200.rstbl.byml.zs.json'))
def rows(t):
    return t if isinstance(t, list) else t.get('rows', t)
print('VoxelHeapSize rows: need = Raw + Hermite + 51.3 + 0.4 + 90 + Fixed + Octree + 80')
out = []
for r in rows(v):
    n = r.get('__RowId', '?').split('/')[-1].split('.')[0]
    F, H, O, R, T = [r.get(k, 0) for k in ('FixedHeapSize', 'HermiteDataUnitHeapSize', 'OctreeNodeUnitHeapSize', 'RawDataUnitHeapSize', 'HeapSize')]
    out.append((R + H + 51.3 + 0.4 + 90 + F + O + 80, n, F, H, O, R, T))
for need, n, F, H, O, R, T in sorted(out, reverse=True):
    print('%8.1f  %-38s Fixed %4s Hermite %4s Octree %4s Raw %4s HeapSize %5s' % (need, n, F, H, O, R, T))
print()
print('HeapSize rows (deltas MB):')
for r in rows(h):
    n = r.get('__RowId', '?').split('/')[-1].split('.')[0]
    print('%-40s Scene %+7.1f ResMain %+7.1f ResEffect %+7.1f cap %5s actorRes %4s inst %4s en %s' % (n, r.get('SceneHeapSize', 0), r.get('SceneResourceMainHeapSize', 0), r.get('SceneResourceEffectHeapSize', 0), r.get('SceneResourceMainCapacityNum', '-'), r.get('HeapSizeActorResource', '-'), r.get('ResourceInstanceHeapSizeMain', '-'), r.get('IsEnableActorResourceHeap', '-')))
