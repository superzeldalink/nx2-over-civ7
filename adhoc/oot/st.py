import sys,re,subprocess
# st.py <bin> <start> <end>: disassembly with string references resolved, only "interesting" lines unless 'all'
binp,lo,hi=sys.argv[1],sys.argv[2],sys.argv[3]; allp=len(sys.argv)>4 and sys.argv[4]=='all'; keyp=len(sys.argv)>4 and sys.argv[4]=='k'
d=open(binp,'rb').read()
out=subprocess.run(['/tmp/claude-1000/s/225278410674/scratchpad/oot/dz.sh',binp,lo,hi,'140'],capture_output=True,text=True).stdout
last={}
for l in out.split('\n'):
    m=re.match(r'([0-9a-f]+): (\S+)\t?(.*)',l)
    if not m: continue
    a,op,args=m.groups(); note=''
    if op=='adrp':
        mm=re.match(r'(x\d+), 0x([0-9a-f]+)',args)
        if mm: last[mm.group(1)]=int(mm.group(2),16)
        if not allp: continue
    elif op=='add':
        mm=re.match(r'(x\d+), (x\d+), #0x([0-9a-f]+)$',args)
        if mm and mm.group(2) in last:
            t=last[mm.group(2)]+int(mm.group(3),16)
            if t<len(d):
                s=d[t:t+70].split(b'\0')[0]
                if len(s)>=1 and all(32<=c<127 or c>=0x80 or c in (10,) for c in s): note='   ; "'+s.decode('utf-8','replace').replace('\n','\\n')+'"'
                else: note='   ; data %x'%t
    elif op=='ldr':
        mm=re.match(r'(x\d+), \[(x\d+), #(\d+)\]$',args)
        if mm and mm.group(2) in last and mm.group(1)==mm.group(2):
            t=last[mm.group(2)]+int(mm.group(3)); note='   ; [%x]'%t
    if keyp and not (note or op in ('bl','blr','ret','retab','pacibsp','svc','br','braaz','blraaz') or op.startswith('b.') or op in ('cbz','cbnz','tbz','tbnz','b','cmp','cmn','mov','movk','lsl','lsr','sub','add','mul','csel','str','stp','ldr','ldp','ldrb','ldrsw','strb')): continue
    print(a+':',op,args.split('//')[0].strip()+note)
