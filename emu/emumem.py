"""emumem.py: the helper that lets memtest read the memory of a game running in the emulator Lichii / Eglantine.

  memtest ... python3 -I emumem.py [--server 127.0.0.1:6545 | unix:<socket file>] [--log <the emulator's log file>] [--module name:at:size ...]

The other side is the emulator's own debug server (started with EDEN_NX2_DEBUG_SERVER=127.0.0.1:6545 in its environment; it
listens on this machine only): one line of JSON a request, one a reply. Used here:
  read_memory {address, size, as: "hex"}       at most 64 KiB; refused whole if one page of it isn't mapped
  search_memory {pattern, max_hits, budget_ms}  its reply names the start and end of the region kept for the game's heap
  log_tail {contains, limit}                    the emulator's log: "Module <name> loaded at 0x... (size 0x...)"
What it gives memtest:
  the game's heap: from the start of the region kept for it, as far as it is mapped (found by halving);
  the game's code: one region a module, from the log (the file with --log, else the emulator's own memory of its log);
  a piece of memory: asked for whole, and page by page if that is refused (a page that isn't there is zeros).
It can't stop the game for a look ("pause" and "go" are answered "no"): a reading may be torn, which the reader throws away.
"""
import json, re, socket, sys

PAGE = 0x1000
MODULE = re.compile(r'Module (\S+) loaded at (0x[0-9a-fA-F]+) \(size (0x[0-9a-fA-F]+)\)')

class Emulator:
    def __init__(self, address):
        if address.startswith('unix:'):               # (a socket file: sockrelay.py, for an emulator shut in a sandbox)
            self.sock = socket.socket(socket.AF_UNIX)
            self.sock.settimeout(60)
            self.sock.connect(address[5:])
        else:
            host, _, port = address.rpartition(':')
            self.sock = socket.create_connection((host or '127.0.0.1', int(port)), timeout=60)
        self.file = self.sock.makefile('rwb')
        self.n = 0

    def call(self, method, params):
        self.n += 1
        self.file.write(json.dumps({'id': self.n, 'method': method, 'params': params}).encode() + b'\n')
        self.file.flush()
        while True:
            line = self.file.readline()
            if not line:
                raise EOFError('the emulator closed the connection')
            reply = json.loads(line)
            if reply.get('id') == self.n:
                break
        if 'error' in reply:
            raise RuntimeError(str(reply['error']))
        return reply.get('result') or {}

    def read(self, at, size):
        """The bytes, or None if nothing of it is there."""
        try:
            return bytes.fromhex(self.call('read_memory', {'address': '0x%x' % at, 'size': size, 'as': 'hex'})['hex'])
        except RuntimeError:
            if size <= PAGE:
                return None
        out, some = bytearray(), False
        for p in range(at, at + size, PAGE):
            n = min(PAGE, at + size - p)
            try:
                out += bytes.fromhex(self.call('read_memory', {'address': '0x%x' % p, 'size': n, 'as': 'hex'})['hex'])
                some = True
            except RuntimeError:
                out += bytes(n)
        return bytes(out) if some else None

    def there(self, at):
        try:
            self.call('read_memory', {'address': '0x%x' % at, 'size': 8, 'as': 'hex'})
            return True
        except RuntimeError:
            return False

    def heap(self):
        """(start, bytes mapped from it on), (0, 0) if the game has no heap yet."""
        r = self.call('search_memory', {'pattern': '00', 'max_hits': 1, 'budget_ms': 50})
        start, end = int(r['start'], 16), int(r['end'], 16)
        if end <= start or not self.there(start):
            return start, 0
        lo, hi = 1, (end - start) // PAGE          # (pages: `lo` are there, `hi + 1` aren't)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if self.there(start + (mid - 1) * PAGE):
                lo = mid
            else:
                hi = mid - 1
        return start, lo * PAGE

    def log_modules(self):
        try:
            lines = self.call('log_tail', {'contains': 'loaded at', 'limit': 5000}).get('lines') or []
        except RuntimeError:
            return []
        return modules_in(str(l) for l in lines)

def modules_in(lines):
    out, seen = [], set()
    for l in lines:
        m = MODULE.search(l)
        if m and m.group(1) not in seen:
            seen.add(m.group(1))
            out.append((m.group(1), int(m.group(2), 16), int(m.group(3), 16)))
    return out

def main():
    server, log, modules = '127.0.0.1:6545', None, []
    a = sys.argv[1:]
    while a:
        w = a.pop(0)
        if w == '--server': server = a.pop(0)
        elif w == '--log': log = a.pop(0)
        elif w == '--module':
            name, at, size = a.pop(0).split(':')
            modules.append((name, int(at, 16), int(size, 16)))
        else:
            sys.exit('not known: ' + w)
    emu = Emulator(server)
    i, o = sys.stdin.buffer, sys.stdout.buffer
    while True:
        line = i.readline()
        if not line:
            return
        w = line.decode('ascii', 'replace').split()
        if w[:1] == ['regions']:
            start, size = emu.heap()
            print('emumem: the game\'s heap: %d MB mapped from 0x%x on' % (size >> 20, start), file=sys.stderr)
            if size:
                o.write(b'heap %x %x\n' % (start, size))
            found = list(modules)
            if not found and log:
                with open(log, errors='replace') as f:
                    found = modules_in(f)
            if not found:
                found = emu.log_modules()
            for name, at, n in found:
                print('emumem: the module %s: 0x%x, 0x%x bytes' % (name, at, n), file=sys.stderr)
                o.write(b'image %s %x %x %x\n' % (re.sub(r'[^A-Za-z0-9_.-]', '_', name)[:31].encode(), at, (n + PAGE - 1) & ~(PAGE - 1), at))
            o.write(b'end\n')
        elif w[:1] == ['read'] and len(w) == 3:
            at, n = int(w[1], 16), int(w[2], 16)
            data = emu.read(at, n) if 0 < n <= 0x10000 else None
            if data is None or len(data) != n:
                o.write(b'no\n')
            else:
                o.write(b'ok\n' + data)
        else:
            o.write(b'no\n')
        o.flush()

if __name__ == '__main__':
    main()
