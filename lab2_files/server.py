"""
Lab 2 - HTTP Server

DESCRIPTION: A simple HTTP server that can handle GET requests and send content
back to the browser.
"""

import argparse
import mimetypes
import os
import socket
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

BASE_DIR = Path(__file__).resolve().parent
CGI_PREFIX = "/cgi-bin/"
TIMEOUT = 5  # Seconds to wait for a request or a CGI script.


def create_socket(port):
    """
    This method creates a listening socket for the localhost and returns it.
    """
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # On Windows this option would allow two servers to share the same port.
    if sys.platform != "win32":
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("localhost", port))
    s.listen()
    return s


def create_response(status, body=None, content_type="text/html"):
    """
    Creates a response with the correct content length and status code. Without
    a body, the status itself is shown to the user.
    """
    if body is None:
        body = status.encode()
    header = (
        f"HTTP/1.1 {status}\r\n"
        "Connection: close\r\n"
        "Server: Julius Server\r\n"
        f"Content-Type: {content_type}\r\n"
        f"Content-Length: {len(body)}\r\n\r\n"
    )
    return header.encode() + body


def find_file(root, relative_path):
    """
    Returns the path of an existing file inside root, or None. Paths that point
    outside of root (for example with '..') are refused.
    """
    # On Windows these characters can point to another drive or computer, which
    # resolve() below would already contact before we can refuse the path.
    if "\\" in relative_path or ":" in relative_path:
        return None
    # Resolve removes every '..' and follows links, so that we can compare the
    # real location of the file with root.
    path = (root / relative_path.lstrip("/")).resolve()
    if path.is_relative_to(root) and path.is_file():
        return path
    return None


# Every argument becomes part of the script's environment.
def run_cgi(script, method, uri, query, public_html, address):
    """
    Runs a script from the cgi-bin and returns its output, which has to be a
    complete HTTP response. The request is described by environment variables.
    """
    env = {
        **os.environ,
        "DOCUMENT_ROOT": str(public_html),
        "REQUEST_METHOD": method,
        "REQUEST_URI": uri,
        "QUERY_STRING": query,
        "REMOTE_ADDR": address[0],
    }
    try:
        result = subprocess.run(
            [sys.executable, str(script)],
            env=env,
            stdout=subprocess.PIPE,
            timeout=TIMEOUT,
            check=True,
        )
    except subprocess.SubprocessError as error:
        print(f"CGI error: {error}")
        return create_response("500 Internal Server Error")
    return result.stdout


def handle_request(data, public_html, cgibin, address):
    """
    Returns the response, in bytes, to the given HTTP request.
    """
    # The first line looks like: GET /index.html?name=value HTTP/1.1
    try:
        method, target, _ = data.split("\r\n")[0].split(" ")
    except ValueError:
        return create_response("400 Bad Request")

    if method != "GET":
        return create_response("501 Not Implemented")

    uri, _, query = target.partition("?")
    path = unquote(uri)
    # File functions raise an error for a path with a null character.
    if "\0" in path:
        return create_response("400 Bad Request")

    if path.startswith(CGI_PREFIX):
        script = find_file(cgibin, path[len(CGI_PREFIX) :])
        if script:
            return run_cgi(script, method, uri, query, public_html, address)
    else:
        file = find_file(public_html, "index.html" if path == "/" else path)
        if file:
            content_type = mimetypes.guess_type(file.name)[0]
            return create_response(
                "200 OK",
                file.read_bytes(),
                content_type or "application/octet-stream",
            )

    return create_response("404 Page Not Found")


def serve(port, public_html, cgibin):
    """
    The entry point of the HTTP server.
    port: The port to listen on.
    public_html: The directory where all static files are stored.
    cgibin: The directory where all CGI scripts are stored.
    """
    with create_socket(port) as server:
        print(f"Serving on http://localhost:{port} (press Ctrl+C to stop)")
        # Wake up regularly, because Windows ignores Ctrl+C during accept().
        server.settimeout(1)
        while True:
            try:
                connection, address = server.accept()
            except TimeoutError:
                continue
            with connection:
                try:
                    # Browsers may open connections without sending a request.
                    # We handle one connection at a time, so do not wait forever.
                    connection.settimeout(TIMEOUT)
                    # One read is enough for the first line of the request, which
                    # is the only part we use. Latin-1 can decode any byte.
                    data = connection.recv(2048).decode("latin-1")
                    if data:
                        print(data)
                        connection.sendall(handle_request(data, public_html, cgibin, address))
                except OSError as error:
                    print(f"Socket error: {error}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", help="port to bind to", default=8080, type=int)
    p.add_argument(
        "--public_html",
        help="home directory",
        default=BASE_DIR / "public_html",
        type=Path,
    )
    p.add_argument(
        "--cgibin",
        help="cgi-bin directory",
        default=BASE_DIR / "cgi-bin",
        type=Path,
    )
    args = p.parse_args()
    try:
        serve(args.port, args.public_html.resolve(), args.cgibin.resolve())
    except KeyboardInterrupt:
        print("Server stopped")
