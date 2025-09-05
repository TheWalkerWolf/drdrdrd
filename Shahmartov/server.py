import argparse
import json
import logging
import select
import socket
import ssl
import threading
from typing import Dict, Tuple

from common.ssl_utils import create_server_ssl_context
from common.logging_setup import setup_logging


LOGGER = logging.getLogger("server")


def load_config(path: str) -> Dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def recv_all(sock: socket.socket, num_bytes: int) -> bytes:
    data = bytearray()
    while len(data) < num_bytes:
        chunk = sock.recv(num_bytes - len(data))
        if not chunk:
            raise ConnectionError("socket closed during recv_all")
        data.extend(chunk)
    return bytes(data)


def authenticate_client(tls_conn: ssl.SSLSocket, users: Dict[str, str]) -> bool:
    # Simple line-based auth: send "LOGIN\n" and expect "username\npassword\n"
    tls_conn.sendall(b"LOGIN\n")
    username = b""
    password = b""

    def recv_line() -> bytes:
        buf = bytearray()
        while True:
            ch = tls_conn.recv(1)
            if not ch:
                raise ConnectionError("socket closed during auth")
            if ch == b"\n":
                return bytes(buf)
            buf.extend(ch)

    username = recv_line().decode("utf-8", errors="replace")
    password = recv_line().decode("utf-8", errors="replace")

    ok = users.get(username) == password
    tls_conn.sendall(b"OK\n" if ok else b"ERR\n")
    return ok


def handle_socks5(tls_conn: ssl.SSLSocket, client_addr: Tuple[str, int]) -> None:
    # SOCKS5 handshake (no auth, since we already authenticated on TLS)
    ver_nmethods = recv_all(tls_conn, 2)
    if ver_nmethods[0] != 5:
        raise ConnectionError("Not SOCKS5")
    nmethods = ver_nmethods[1]
    _methods = recv_all(tls_conn, nmethods)
    # reply: no auth required (00)
    tls_conn.sendall(b"\x05\x00")

    # Request
    header = recv_all(tls_conn, 4)  # VER, CMD, RSV, ATYP
    if header[0] != 5 or header[1] != 1:
        # only CONNECT supported
        tls_conn.sendall(b"\x05\x07\x00\x01\x00\x00\x00\x00\x00\x00")
        return

    atyp = header[3]
    if atyp == 1:  # IPv4
        dst_addr = socket.inet_ntoa(recv_all(tls_conn, 4))
    elif atyp == 3:  # Domain
        name_len = recv_all(tls_conn, 1)[0]
        dst_addr = recv_all(tls_conn, name_len).decode("utf-8", errors="replace")
    elif atyp == 4:  # IPv6
        dst_addr = socket.inet_ntop(socket.AF_INET6, recv_all(tls_conn, 16))
    else:
        tls_conn.sendall(b"\x05\x08\x00\x01\x00\x00\x00\x00\x00\x00")
        return

    dst_port = int.from_bytes(recv_all(tls_conn, 2), "big")

    LOGGER.info("CONNECT %s:%s from %s:%s", dst_addr, dst_port, client_addr[0], client_addr[1])

    remote = socket.create_connection((dst_addr, dst_port), timeout=10)

    bind_host, bind_port = remote.getsockname()
    # success reply
    rep = b"\x05\x00\x00\x01" + socket.inet_aton("0.0.0.0") + (0).to_bytes(2, "big")
    try:
        rep = b"\x05\x00\x00\x01" + socket.inet_aton(bind_host) + int(bind_port).to_bytes(2, "big")
    except Exception:
        pass
    tls_conn.sendall(rep)

    relay_bidirectional(tls_conn, remote)


def relay_bidirectional(sock_a: socket.socket, sock_b: socket.socket) -> None:
    sockets = [sock_a, sock_b]
    try:
        while True:
            readable, _, _ = select.select(sockets, [], [], 60)
            if not readable:
                raise TimeoutError("idle timeout")
            for s in readable:
                other = sock_b if s is sock_a else sock_a
                data = s.recv(16384)
                if not data:
                    return
                other.sendall(data)
    finally:
        try:
            sock_a.shutdown(socket.SHUT_RDWR)
        except Exception:
            pass
        try:
            sock_b.shutdown(socket.SHUT_RDWR)
        except Exception:
            pass
        sock_a.close()
        sock_b.close()


def client_thread(conn: ssl.SSLSocket, addr: Tuple[str, int], users: Dict[str, str]) -> None:
    try:
        if not authenticate_client(conn, users):
            LOGGER.warning("Auth failed from %s:%s", addr[0], addr[1])
            return
        handle_socks5(conn, addr)
    except Exception as e:
        LOGGER.exception("Client %s:%s error: %s", addr[0], addr[1], e)
    finally:
        try:
            conn.shutdown(socket.SHUT_RDWR)
        except Exception:
            pass
        conn.close()


def run_server(config_path: str) -> None:
    cfg = load_config(config_path)
    setup_logging(cfg.get("log_file", "logs/server.log"), cfg.get("log_level", "INFO"))

    context = create_server_ssl_context(
        certfile=cfg["certfile"],
        keyfile=cfg["keyfile"],
        cafile=cfg.get("cafile"),
        require_client_cert=cfg.get("require_client_cert", False),
        min_tls_version=cfg.get("min_tls_version", "TLSv1_2"),
    )

    bind_host = cfg.get("bind_host", "0.0.0.0")
    bind_port = int(cfg.get("bind_port", 1194))
    users = cfg.get("users", {})

    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_sock.bind((bind_host, bind_port))
    server_sock.listen(5)
    
    try:
        LOGGER.info("Server listening on %s:%d", bind_host, bind_port)

        with context.wrap_socket(server_sock, server_side=True) as tls_server:
            while True:
                try:
                    conn, addr = tls_server.accept()
                except ssl.SSLError as e:
                    LOGGER.error("TLS accept failed: %s", e)
                    continue

                LOGGER.info("Connection from %s:%s", addr[0], addr[1])
                t = threading.Thread(target=client_thread, args=(conn, addr, users), daemon=True)
                t.start()
    finally:
        server_sock.close()


def main():
    parser = argparse.ArgumentParser(description="TLS SOCKS5 Tunnel Server")
    parser.add_argument("--config", required=True, help="Path to server_config.json")
    args = parser.parse_args()

    run_server(args.config)


if __name__ == "__main__":
    main()



