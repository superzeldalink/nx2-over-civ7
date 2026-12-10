import sys
rows=[]
for i,l in enumerate(open('logs/nx2-flow/040074a01bf12000/heaps.txt',encoding='utf-8',errors='replace')):
    if i<8: continue
    f=l.rstrip('\n').split('\t')
    if len(f)<20: continue
    w=f[18].split()
    rows.append(dict(at=int(f[0],16),depth=int(f[1]),parent=int(f[2],16),start=int(f[3],16),size=int(f[4]),vt=f[5],gone=int(f[8]),seen=int(f[14]),w=[int(x,16) for x in w],name=f[19]))
live=[r for r in rows if not r['gone']]
def kids(r): return [k for k in live if k['parent']==r['at']]
def show(r,ind=0,maxd=3):
    ks=kids(r); ksum=sum(k['size'] for k in ks)
    kind={'main+23bd270':'exp','main+23c2ce8':'frame'}.get(r['vt'],r['vt'])
    extra=''
    if kind=='frame' and len(r['w'])==6:
        head,tail=r['w'][4],r['w'][5]
        extra=' frame: used front %.1f MB, free %.1f MB'%((head-r['start'])/2**20,(tail-head)/2**20)
    if kind=='exp' and len(r['w'])==6:
        extra=' exp: free list %s'%('EMPTY (full)' if r['w'][4]==r['at']+0xd0 and r['w'][5]==r['at']+0xd0 else 'has blocks (first at +%x)'%(r['w'][4]-r['at']))
    if r['size']>=4<<20 or ind<2:
        print('%s%-36s %8.1f MB  kids %3d = %8.1f MB (%2d%%) %s%s'%('  '*ind,r['name'][:36],r['size']/2**20,len(ks),ksum/2**20,100*ksum//max(1,r['size']),kind,extra))
    if ind<maxd:
        for k in sorted(ks,key=lambda k:k['at']):
            if k['size']>=(4<<20): show(k,ind+1,maxd)
root=[r for r in live if r['depth']==0][0]
show(root)
