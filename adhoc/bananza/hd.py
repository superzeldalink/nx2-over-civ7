import sys
sys.path.insert(0, '.')
import heapdef
b = open('logs/nx2-flow/040074a01bf12000/heapdef.byml','rb').read()
t = heapdef.table(b)
tot = 0
for name,(kb,parent) in t.items():
    print(f"{name:40s} {kb:>10} KB  {kb/1024:8.1f} MB  parent={parent}")
