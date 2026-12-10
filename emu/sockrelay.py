"""sockrelay.py: a socket file that leads to a port of this machine's own (inside a sandbox with no network of its own).

  python3 -I sockrelay.py <socket file> <port>

For the emulator's debug server, which listens on 127.0.0.1 inside the sandbox it runs in: what connects to the socket file from
outside is passed on to that port, byte for byte, each connection on its own.
"""
import os, socket, sys, threading

def pump(a, b):
    try:
        while True:
            data = a.recv(1 << 16)
            if not data:
                break
            b.sendall(data)
    except OSError:
        pass
    for s in (a, b):
        try: s.shutdown(socket.SHUT_RDWR)
        except OSError: pass

def main():
    path, port = sys.argv[1], int(sys.argv[2])
    try: os.unlink(path)
    except OSError: pass
    srv = socket.socket(socket.AF_UNIX)
    srv.bind(path)
    os.chmod(path, 0o600)
    srv.listen(8)
    while True:
        c, _ = srv.accept()
        try:
            t = socket.create_connection(('127.0.0.1', port), timeout=10)
            t.settimeout(None)
        except OSError:
            c.close()
            continue
        threading.Thread(target=pump, args=(c, t), daemon=True).start()
        threading.Thread(target=pump, args=(t, c), daemon=True).start()

main()
