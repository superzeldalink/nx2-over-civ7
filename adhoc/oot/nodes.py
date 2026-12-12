# the readable part of a sequence script: everything from its own name on
import sys, re
for path in sys.argv[1:]:
    d = open(path, 'rb').read()
    out = []
    for m in re.finditer(rb'[\x20-\x7e]{3,}', d):
        out.append(m.group().decode('ascii'))
    name = path.split('__')[-1].replace('.ainb', '')
    k = max([i for i, s in enumerate(out) if s == name] or [0])
    skip = {'Sequence', 'Root', 'Input', 'True', 'False', 'BusyPolicy', 'NumLoop', 'PlayPolicy', 'ResultPolicy', 'EndPolicy', 'CalculateTiming', 'IsDelayJudge', 'IsLoop', 'IsUpdateNextInFrame', 'ExecuteEveryFrame', 'ChildFrameSync', 'InputValue', 'IsNoSelectWhenChildBusy', 'OutputOnlyOnEnter', 'NoChangeWhenChildIsBusy', 'SelectChildOnEnterOnly', 'const void', 'const u32', 'Bool', 'Value', 'Name', 'Frame'}
    print('== %s: %s' % (name, ' | '.join(s for s in out[k + 1:] if s not in skip)))
