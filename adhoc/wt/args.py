import sys,subprocess,re
binp=sys.argv[1]; regs=sys.argv[2].split(','); 
for a in sys.argv[3:]:
    t=int(a,16)
    out=subprocess.run(['/tmp/claude-1000/s/225278410674/scratchpad/oot/dz.sh',binp,'%x'%(t-4*40),'%x'%(t),'120'],capture_output=True,text=True).stdout.strip().split('\n')
    res={}
    for l in reversed(out):
        m=re.match(r'([0-9a-f]+): (\S+)\t(.*)',l)
        if not m: continue
        op,args=m.group(2),m.group(3).split('//')[0].strip()
        if op in('bl','blr','ret','retab','b') : break
        d=args.split(',')[0].strip()
        for r in regs:
            n=r[1:]
            if d in ('x'+n,'w'+n) and r not in res and op not in ('str','stp','cmp','strb','strh','stur','tbz','tbnz','cbz','cbnz'):
                res[r]=op+' '+args
            if op=='movk' and d in ('x'+n,'w'+n) and r in res and res[r].startswith('movk'):
                pass
    print(a, ' | '.join('%s: %s'%(r,res.get(r,'?')) for r in regs))
