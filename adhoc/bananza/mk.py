import sys
sys.path.insert(0, '.')
import heapdef
src = open('logs/nx2-flow/040074a01bf12000/heapdef.byml','rb').read()
new = heapdef.with_sizes(src, {'SubScene': 1500*1024})
open(sys.argv[1]+'/Product.Nin_Ounce_NVN2.HeapDef.byml','wb').write(new)
open(sys.argv[1]+'/Product.Nin_Ounce_NVN2.HeapDef.byml.zs','wb').write(heapdef.packed(new))
a, b = heapdef.table(src), heapdef.table(new)
print([(k, a[k][0], b[k][0]) for k in a if a[k] != b[k]], len(src), len(new))
