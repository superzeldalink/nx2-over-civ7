import sys,re
# print the function containing an address: back to the previous 'ret'/prologue
lines=open(sys.argv[1]).read().split('\n')
idx={}
for i,l in enumerate(lines):
    m=re.match(r'\s*([0-9a-f]+):\t',l)
    if m: idx[int(m.group(1),16)]=i
for a in sys.argv[2:]:
    a=int(a,16); i=idx[a]; s=i
    while s>0 and not re.search(r'\t(ret|b\t0x|br\t)',lines[s-1].split('\t',2)[-1] if lines[s-1].count('\t')>=2 else '') : s-=1
    e=i
    while e<len(lines)-1 and not re.search(r'\tret',lines[e]): e+=1
    print(f'== function around {a:x}: {lines[s].split(":")[0].strip()} .. {lines[e].split(":")[0].strip()} ({e-s+1} insns)')
