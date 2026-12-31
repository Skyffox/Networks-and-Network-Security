"""
Lab 3 - Chat Room (Client)

DESCRIPTION: The client side creates a socket to communicate with the server.
It uses the GUI interface for receiving and displaying messages in the chat
room. Before connecting to the server we require a certificate from the server,
here a self-signed certificate is used.
"""

import argparse
import select
import socket
import ssl
import sys
from pathlib import Path

from gui import MainWindow

DEFAULT_CERT = Path(__file__).resolve().parent / "server.crt"
BUFFER_SIZE = 16384  # The maximum size of a TLS record.


def connect(port, cert):
    """
    Returns an encrypted connection to the server, after checking that the
    server owns the given certificate.
    """
    context = ssl.create_default_context(cafile=cert)
    sock = socket.create_connection(("localhost", port))
    return context.wrap_socket(sock, server_hostname="localhost")


def loop(port, cert):
    """
    GUI loop.
    port: port to connect to.
    cert: file with the public certificate of the server (bonus task).
    """
    with connect(port, cert) as sock:
        window = MainWindow()

        while window.update():
            readable, _, _ = select.select([sock], [], [], 0.02)
            if readable:
                # TLS also sends data of its own over the socket. In that case
                # there is no message for us, and recv() would block the window.
                sock.setblocking(False)
                try:
                    message = sock.recv(BUFFER_SIZE)
                except ssl.SSLWantReadError:
                    pass
                else:
                    # Receiving nothing means that the connection was closed.
                    if not message:
                        print("The server closed the connection")
                        return
                    window.writeln(message.decode(errors="replace"))
                sock.setblocking(True)

            line = window.getline()
            if line:
                sock.sendall(line.encode())


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", help="port to connect to", default=12345, type=int)
    p.add_argument("--cert", help="server public cert", default=DEFAULT_CERT)
    args = p.parse_args()
    try:
        loop(args.port, args.cert)
    except OSError as error:
        sys.exit(f"Connection error: {error}")
