"""
Lab 2 - HTTP Server

DESCRIPTION: This CGI script shows the environment variables that describe the
request. It prints a complete HTTP response, that the server passes on to the
browser.
"""

import os
import sys

VARIABLES = (
    "DOCUMENT_ROOT",
    "REQUEST_METHOD",
    "REQUEST_URI",
    "QUERY_STRING",
    "PATH",
    "REMOTE_ADDR",
)

BODY = "\r\n".join(os.environ.get(name, "") for name in VARIABLES).encode()
HEADER = (
    "HTTP/1.1 200 OK\r\n"
    "Server: Julius Server\r\n"
    "Content-Type: text/plain; charset=utf-8\r\n"
    f"Content-Length: {len(BODY)}\r\n"
    "Connection: close\r\n\r\n"
)

# Write bytes, so that Windows does not translate the line endings.
sys.stdout.buffer.write(HEADER.encode() + BODY)
