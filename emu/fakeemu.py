"""fakeemu.py: stands in for the emulator's debug server, for testing emumem.py without an emulator.

  python3 -I fakeemu.py <port> <heap's start, hex> <the heap region's size, hex> <file with the heap's memory> [name:at:file:offset ...]

One line of JSON a request, one a reply, as the emulator's server speaks it (read_memory, search_memory, log_tail). The heap is
mapped as far as its file goes; a module's memory comes out of its file from the offset on. A read with a page outside is refused
whole, as the emulator refuses it.
"""
import json, os, socketserver, sys

PAGE = 0x1000
port, heap_at, region = int(sys.argv[1]), int(sys.argv[2], 16), int(sys.argv[3], 16)
maps = [(heap_at, (os.path.getsize(sys.argv[4]) + PAGE - 1) & ~(PAGE - 1), open(sys.argv[4], 'rb'), 0)]
lines = []
for a in sys.argv[5:]:
    name, at, path, off = a.split(':')
    at, off = int(at, 16), int(off, 16)
    size = (os.path.getsize(path) - off + PAGE - 1) & ~(PAGE - 1)
    maps.append((at, size, open(path, 'rb'), off))
    lines.append('[   0.100000] Loader <Info> core/loader/nso.cpp:LoadModule:525: Module %s loaded at %#x (size %#x)' % (name, at, size))

def read(at, n):
    for m_at, size, f, off in maps:
        if m_at <= at and at + n <= m_at + size:
            f.seek(off + at - m_at)
            data = f.read(n)
            return data + bytes(n - len(data))
    return None

class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        for line in self.rfile:
            q = json.loads(line)
            p, method = q.get('params') or {}, q.get('method')
            if method == 'read_memory':
                at, n = int(p['address'], 16), int(p['size'])
                data = read(at, n) if 1 <= n <= 0x10000 else None
                r = {'result': {'address': '0x%x' % at, 'size': n, 'hex': data.hex()}} if data is not None else {'error': 'guest address %#x is not mapped' % at}
            elif method == 'search_memory':
                r = {'result': {'hits': [], 'complete': False, 'start': '0x%x' % heap_at, 'end': '0x%x' % (heap_at + region)}}
            elif method == 'log_tail':
                r = {'result': {'lines': [l for l in lines if p.get('contains', '') in l], 'next': 1, 'more': False}}
            else:
                r = {'error': 'unknown method'}
            r['id'] = q.get('id')
            self.wfile.write(json.dumps(r).encode() + b'\n')

socketserver.TCPServer.allow_reuse_address = True
with socketserver.TCPServer(('127.0.0.1', port), Handler) as s:
    s.serve_forever()
