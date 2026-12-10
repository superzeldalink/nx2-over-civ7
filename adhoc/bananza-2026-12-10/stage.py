import json, sys, collections
t = json.load(open('rom/romfs_RSDB_Stage.Product.200.rstbl.byml.zs.json'))
rows = t if isinstance(t, list) else t.get('rows', t)
print(len(rows), 'rows; keys of the first:')
keys = collections.Counter()
for r in rows: keys.update(r.keys())
print(dict(keys))
for r in rows:
    n = str(r.get('__RowId', '?'))
    if any(p in n for p in sys.argv[1:]):
        print(json.dumps(r, ensure_ascii=False))
