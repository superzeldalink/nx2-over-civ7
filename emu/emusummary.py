"""emusummary.py <folder of one run (emudrive.sh)>: a line a round: when, frames shown, how much of the screenshot is not black,
how many heaps the game has; then what the emulator's log says of the mod and of the game's end."""
import glob, os, re, struct, sys, zlib

def lit(path):
    """the part of a PNG's bytes brighter than 24, in thousandths (-1: not readable)"""
    try:
        d = open(path, 'rb').read(); pos, idat = 8, b''
        while pos < len(d):
            n, t = struct.unpack('>I4s', d[pos:pos + 8])
            if t == b'IDAT': idat += d[pos + 8:pos + 8 + n]
            pos += 12 + n
        raw = zlib.decompress(idat)
        return sum(1 for b in raw if b > 24) * 1000 // max(1, len(raw))
    except Exception:
        return -1

def main():
    top = sys.argv[1]
    for line in open(os.path.join(top, 'progress.txt'), errors='replace'):
        m = re.match(r'round (\d+): (.*)', line.strip())
        if not m:
            continue
        n = m.group(1)
        shot = os.path.join(top, 'shot-%s.png' % n)
        b = lit(shot) if os.path.exists(shot) else -1
        heaps = '-'
        look = os.path.join(top, 'look-%s' % n, 'heaps.txt')
        if os.path.exists(look):
            rows = [l for l in open(look, errors='replace').read().split('\n') if l and l[0] != '#' and l.count('\t') > 10]
            heaps = '%d there' % sum(1 for l in rows if l.split('\t')[8] == '0')
        print('round %s: %s | picture %s | heaps %s' % (n, m.group(2).split(';')[0], 'none' if b < 0 else 'black' if b < 5 else '%d/1000 lit' % b, heaps))
    log = os.path.join(top, 'eden_log.txt')
    if os.path.exists(log):
        text = open(log, errors='replace').read()
        for l in text.split('\n'):
            if 'IPS patch from mod' in l or 'LayeredFS' in l and 'RomFS' in l or 'LLVM ERROR' in l:
                print('log:', l[l.find('>') + 2:][:160])
        last = [l for l in text.split('\n') if l.startswith('[')][-1:]
        heap = [l for l in text.split('\n') if 'mem trace: SetHeapSize' in l]
        if heap: print('heap:', heap[0][heap[0].find('SetHeapSize'):][:80])
        refused = [l for l in text.split('\n') if 'mem trace: MapPhysicalMemory' in l and '-> 0x0 ' not in l]
        if refused: print('REFUSED MAPPINGS: %d, the first %s, the last %s: %s' % (len(refused), refused[0][:14], refused[-1][:14], refused[-1][refused[-1].find('MapPhysical'):][:100]))
        elif heap: print('refused mappings: none')
        tic = [l for l in text.split('\n') if '3D TIC' in l]
        print('log ends at', last[0][:14] if last else '?', '; lines about 3D textures (a scene being drawn):', len(tic))
        print('PAST THE LOADING SCREEN: yes, 3D textures from %s' % tic[0][:14] if tic else 'past the loading screen: no (no 3D textures in the log)')

main()
