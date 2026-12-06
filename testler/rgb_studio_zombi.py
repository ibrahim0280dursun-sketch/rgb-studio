import socket, time
s=socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR,1); s.bind(("127.0.0.1",46769)); s.listen(2)
print("zombi hazır", flush=True)
while True:
    c,_=s.accept(); c.recv(32); c.sendall(b"replace")
    try: c.settimeout(2); c.recv(1)
    except OSError: pass
    c.close()
