import re
TOP = ''
for label, p in (('A 12-09 08:25', 'oot-heapdef/run-0825.log'), ('B 12-09 19:00', 'logs/nx2-flow/0400486024dec000/crash.txt'), ('C 12-10 08:16', 'logs/nx2-flow/0400486024dec000/log.prev.txt'), ('D 12-10 08:18', 'logs/nx2-flow/0400486024dec000/log.txt')):
    n = 0; sizes = []; mapped = []; free = []; told = None
    for line in open(TOP + p, encoding='utf-8', errors='replace'):
        m = re.search(r'MapPhysicalMemory of ([0-9a-f]+) bytes.*REFUSED.*?(\d+) KB mapped so; the process has (\d+) KB free', line)
        if m: n += 1; sizes.append(int(m.group(1), 16) >> 10); mapped.append(int(m.group(2)) >> 10); free.append(int(m.group(3)) >> 10)
        m = re.search(r'SetHeapSize [0-9a-f]+ \((\d+) MB\)', line)
        if m and told is None: told = int(m.group(1))
    print('%s: heap %s MB; %d refusals; asked KB %s; MB mapped then %s; MB free then %s' % (label, told, n, sizes[:8], mapped[:8], free[:8]))
