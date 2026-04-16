#!/usr/bin/env python3
"""CDP reverse proxy: rewrites Host header and WebSocket URLs in responses."""
import re
import socket
import threading

LISTEN_PORT = 9222
TARGET_HOST = "127.0.0.1"
TARGET_PORT = 9221
BUFSIZE = 65536

# Hostname that external clients use to reach this proxy
EXTERNAL_HOST = "chrome-vnc:9222"


def rewrite_request(data: bytes) -> bytes:
    return re.sub(rb"(?im)^Host:.*$", b"Host: localhost", data, count=1)


def rewrite_response(data: bytes) -> bytes:
    # Replace ws://localhost/... and ws://localhost:9221/... with ws://chrome-vnc:9222/...
    data = re.sub(
        rb'ws://localhost(?::\d+)?/',
        b"ws://" + EXTERNAL_HOST.encode() + b"/",
        data,
    )
    # Replace http://localhost/... in Location headers
    data = re.sub(
        rb'http://localhost(?::\d+)?/',
        b"http://" + EXTERNAL_HOST.encode() + b"/",
        data,
    )
    return data


def pipe(src: socket.socket, dst: socket.socket):
    try:
        while True:
            d = src.recv(BUFSIZE)
            if not d:
                break
            dst.sendall(d)
    except Exception:
        pass
    finally:
        try:
            src.close()
        except Exception:
            pass
        try:
            dst.close()
        except Exception:
            pass


def read_headers(sock: socket.socket) -> bytes:
    data = b""
    while b"\r\n\r\n" not in data:
        chunk = sock.recv(BUFSIZE)
        if not chunk:
            break
        data += chunk
    return data


def is_websocket_upgrade(data: bytes) -> bool:
    return b"Upgrade: websocket" in data or b"upgrade: websocket" in data.lower()


def handle(client: socket.socket):
    request = read_headers(client)
    if not request:
        client.close()
        return

    request = rewrite_request(request)
    upstream = socket.create_connection((TARGET_HOST, TARGET_PORT))
    upstream.sendall(request)

    if is_websocket_upgrade(request):
        # For WebSocket: pipe both ways without rewriting
        t = threading.Thread(target=pipe, args=(upstream, client), daemon=True)
        t.start()
        pipe(client, upstream)
        return

    # For regular HTTP: read response, rewrite URLs, send to client
    response = read_headers(upstream)
    response = rewrite_response(response)

    # Check if there's a body (Content-Length)
    body = b""
    m = re.search(rb"Content-Length:\s*(\d+)", response, re.IGNORECASE)
    if m:
        content_length = int(m.group(1))
        # response may already contain part of the body (after \r\n\r\n)
        header_end = response.index(b"\r\n\r\n") + 4
        body = response[header_end:]
        response = response[:header_end]
        while len(body) < content_length:
            chunk = upstream.recv(BUFSIZE)
            if not chunk:
                break
            body += chunk
        body = rewrite_response(body)
        # Update Content-Length after rewrite
        new_length = len(body)
        response = re.sub(
            rb"Content-Length:\s*\d+",
            b"Content-Length: " + str(new_length).encode(),
            response,
            flags=re.IGNORECASE,
        )

    client.sendall(response + body)
    upstream.close()
    client.close()


def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", LISTEN_PORT))
    srv.listen(50)
    print(f"CDP proxy 0.0.0.0:{LISTEN_PORT} -> {TARGET_HOST}:{TARGET_PORT}")
    while True:
        client, _ = srv.accept()
        threading.Thread(target=handle, args=(client,), daemon=True).start()


if __name__ == "__main__":
    main()
