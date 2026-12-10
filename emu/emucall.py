"""emucall.py: one request to the emulator's debug server, its reply printed.

  python3 -I emucall.py [--server 127.0.0.1:6545 | unix:<socket file>] [--timeout S] [--out <file>] <method> ['<params as JSON>']

(status, log_tail, input, input_sequence, screenshot, read_memory, search_memory, ...: the emulator's docs/nx2/debug-mcp.md.)
A reply's "png_base64" is written to --out and left out of what is printed.
"""
import base64, json, socket, sys

def main():
    server, timeout, out = '127.0.0.1:6545', 120.0, None
    a = sys.argv[1:]
    while a and a[0].startswith('--'):
        w = a.pop(0)
        if w == '--server': server = a.pop(0)
        elif w == '--timeout': timeout = float(a.pop(0))
        elif w == '--out': out = a.pop(0)
        else: sys.exit('not known: ' + w)
    method, params = a[0], json.loads(a[1]) if len(a) > 1 else {}
    if server.startswith('unix:'):
        s = socket.socket(socket.AF_UNIX); s.settimeout(timeout); s.connect(server[5:])
    else:
        host, _, port = server.rpartition(':')
        s = socket.create_connection((host or '127.0.0.1', int(port)), timeout=timeout)
    f = s.makefile('rwb')
    f.write(json.dumps({'id': 1, 'method': method, 'params': params}).encode() + b'\n'); f.flush()
    line = f.readline()
    if not line:
        sys.exit('no reply (is the game loaded yet? the server starts when it is)')
    r = json.loads(line)
    res = r.get('result')
    if isinstance(res, dict) and 'png_base64' in res:
        png = base64.b64decode(res.pop('png_base64'))
        if out:
            open(out, 'wb').write(png); res['written'] = out
        res['png_bytes'] = len(png)
    print(json.dumps(r, ensure_ascii=False, indent=1)[:6000])
    sys.exit(1 if 'error' in r else 0)

main()
