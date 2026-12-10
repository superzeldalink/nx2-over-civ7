import sys,subprocess,re
binp=sys.argv[1]; n=int(sys.argv[2])
for a in sys.argv[3:]:
    t=int(a,16)
    out=subprocess.run(['python3','-I','/tmp/claude-1000/s/225278410674/scratchpad/oot/st.py',binp,'%x'%(t-4*n),'%x'%(t+4),'all'],capture_output=True,text=True).stdout.split('\n')
    # cut at last function start before the call
    idx=0
    for i,l in enumerate(out):
        if 'pacibsp' in l: idx=i
    print('==',a)
    print('\n'.join(out[idx:]))
