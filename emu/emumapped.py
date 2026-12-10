"""emumapped.py [--server 127.0.0.1:6545 | unix:<socket file>]: how much memory the game in the emulator has mapped, in all and in
its heap, by the emulator's own count (search_memory walks every mapped page; a pattern that isn't there is looked for).
One line: "mapped <MB in all> heap <MB> beside <MB in all less the heap>". "beside" holds the game's code too (about 100 MB)."""
import json, os, socket, sys

def main():
    server = '127.0.0.1:6545'
    a = sys.argv[1:]
    while a:
        w = a.pop(0)
        if w == '--server': server = a.pop(0)
    if server.startswith('unix:'):
        s = socket.socket(socket.AF_UNIX); s.settimeout(60); s.connect(server[5:])
    else:
        host, _, port = server.rpartition(':')
        s = socket.create_connection((host or '127.0.0.1', int(port)), timeout=60)
    f = s.makefile('rwb'); n = 0
    def call(method, params):
        nonlocal n
        n += 1
        f.write(json.dumps({'id': n, 'method': method, 'params': params}).encode() + b'\n'); f.flush()
        r = json.loads(f.readline())
        if 'error' in r: raise RuntimeError(r['error'])
        return r['result']
    pattern = os.urandom(24).hex()            # (not there, as good as surely)
    out = {}
    for regions in ('all', 'heap'):
        total, start = 0, None
        while True:
            p = {'pattern': pattern, 'regions': regions, 'max_hits': 1, 'budget_ms': 10000}
            if start: p['start'] = start
            r = call('search_memory', p)
            total += int(r.get('scanned_bytes', 0))
            if r.get('complete') or not r.get('next') or r.get('hits'): break
            start = r['next']
        out[regions] = total
    print('mapped %d heap %d beside %d' % (out['all'] >> 20, out['heap'] >> 20, (out['all'] - out['heap']) >> 20))

main()
