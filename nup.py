import struct, sys, hashlib
def parse(f):
    sb=f.read(0x80); assert sb[:4]==b'NUP\x01'
    toc_off,toc_size=struct.unpack_from('<QQ',sb,8); npk=struct.unpack_from('<I',sb,0x48)[0]
    f.seek(toc_off); toc=f.read(toc_size); assert toc[:4]==b'TOC\x01'
    ndirs,nfiles,pool_at,pool_size=struct.unpack_from('<QQQQ',toc,8)
    po=0x30; do=po+npk*0x40; fo=do+ndirs*0x18; co=fo+nfiles*0x50
    pool=toc[pool_at:pool_at+pool_size]
    pk=[]
    for k in range(npk):
        p=toc[po+k*0x40:po+(k+1)*0x40]
        pk.append(dict(title=struct.unpack_from('<Q',p,0)[0], **dict(zip(('root','exefs','romfs','version'),struct.unpack_from('<IIII',p,8))), kind=p[0x18]))
    dirs=[]
    for d in range(ndirs):
        n,l,first,count=struct.unpack_from('<IIII',toc,do+d*0x18)
        dirs.append((pool[n:n+l].decode('utf-8','replace'),first,count))
    files=[]
    for k in range(nfiles):
        e=toc[fo+k*0x50:fo+(k+1)*0x50]
        n,l=struct.unpack_from('<II',e,0); size,at,kept=struct.unpack_from('<QQQ',e,8)
        files.append(dict(name=pool[n:n+l].decode('utf-8','replace'),size=size,at=at,kept=kept,codec=e[0x40]))
    ch=[struct.unpack_from('<I',toc,co+i*4)[0] for i in range((pool_at-co)//4)]
    return sb,pk,dirs,files,ch
def walk(dirs,files,ch,d,path,out):
    name,first,count=dirs[d]
    for i in range(count):
        n=ch[first+i]
        if n<len(dirs): walk(dirs,files,ch,n,path+dirs[n][0]+'/',out)
        else: out.append((path+files[n-len(dirs)]['name'],n-len(dirs)))
if __name__=='__main__':
    f=open(sys.argv[1],'rb'); sb,pk,dirs,files,ch=parse(f)
    print(sb[0x38:0x50].hex())
    for p in pk: print({k:(hex(v) if k=='title' else v) for k,v in p.items()})
    for p in pk:
        out=[]; walk(dirs,files,ch,p['root'],'',out)
        print('package',hex(p['title']),len(out),'files')
        for path,i in out:
            fl=files[i]
            if not path.startswith(dirs[p['romfs']][0]+'/') or len(sys.argv)>2: print(' ',path,fl['size'],fl['kept'],fl['codec'],hex(fl['at']))
