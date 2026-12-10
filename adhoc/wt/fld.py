import sys,re,subprocess
binp=sys.argv[1]; want=set(int(x) for x in sys.argv[2].split(',')); sites=[int(x.split('(')[0],16) for x in sys.argv[3:]]
for s in sites:
    out=subprocess.run(['/tmp/claude-1000/s/225278410674/scratchpad/oot/dz.sh',binp,'%x'%s,'%x'%(s+4*60),'120'],capture_output=True,text=True).stdout.strip().split('\n')
    # first line: ldr xN,[xN,#..] (GOT load) -> reg holds &ptr ; then ldr xM,[xN] -> M holds obj
    m=re.match(r'[0-9a-f]+: (ldr|add)\t(x\d+),',out[0])
    if not m: continue
    got={m.group(2)}; obj=set(); hits=[]
    if m.group(1)=='add': pass
    for l in out[1:]:
        mm=re.match(r'([0-9a-f]+): (\S+)\t(.*)',l)
        if not mm: continue
        a,op,args=mm.groups(); args=args.split('//')[0].strip()
        if op in ('ret','retab','b','br'): break
        m2=re.match(r'(x\d+), \[(x\d+)\]$',args)
        if op=='ldr' and m2 and m2.group(2) in got:
            obj.add(m2.group(1)); 
            if m2.group(1) in got and m2.group(1)!=m2.group(2): got.discard(m2.group(1))
            if m2.group(1)==m2.group(2): got.discard(m2.group(1))
            continue
        m3=re.match(r'(x\d+), (x\d+)$',args)
        if op=='mov' and m3 and m3.group(2) in obj: obj.add(m3.group(1)); continue
        m4=re.search(r'\[(x\d+), #(\d+)\]',args)
        if op in ('ldr','ldp','ldur','ldrsw') and m4 and m4.group(1) in obj and int(m4.group(2)) in want and re.match(r'[wsx]\d+',args):
            hits.append('%s:%s %s'%(a,op,args))
        # kill
        d=args.split(',')[0].strip()
        if op not in ('str','stp','stur','strb','strh','cmp','cbz','cbnz','tbz','tbnz','bl','blr') and d in obj and not (op in('ldr','ldp') and m4 and m4.group(1)==d and False):
            if not (op=='mov' and m3): obj.discard(d)
        if op not in ('str','stp','stur','strb','strh','cmp','cbz','cbnz','tbz','tbnz','bl','blr') and d in got: got.discard(d)
        if op in('bl','blr'):
            for r in list(obj):
                if int(r[1:])<19: obj.discard(r)
            for r in list(got):
                if int(r[1:])<19: got.discard(r)
    if hits: print('%x'%s, ' ; '.join(hits))
