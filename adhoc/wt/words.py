import struct,sys
d=open(sys.argv[1],'rb').read()
def w(a): return struct.unpack('<I',d[a:a+4])[0]
def dec(x):
    # decode MOVZ/MOVK/MOVN only
    sf=x>>31; opc=(x>>29)&3; fixed=(x>>23)&0x3f
    if fixed!=0x25: return '?'
    hw=(x>>21)&3; imm=(x>>5)&0xffff; rd=x&31
    n={0:'movn',2:'movz',3:'movk'}.get(opc,'?')
    return '%s %s%d,#0x%x,lsl #%d'%(n,'x' if sf else 'w',rd,imm,hw*16)
for a in sys.argv[2:]:
    a=int(a,16); x=w(a)
    print('%x: %08x  %s'%(a,x,dec(x)))
