import argparse
import json
import logging
import socket
import ssl
import threading
from typing import Dict

from common.ssl_utils import create_client_ssl_context
from common.logging_setup import setup_logging


LOGGER = logging.getLogger("client")


def load_config(path: str) -> Dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def authenticate_with_server(tls_conn: ssl.SSLSocket, username: str, password: str) -> bool:
    # Simple line-based auth: expect "LOGIN\n" and send "username\npassword\n"
    auth_prompt = b""
    while not auth_prompt.endswith(b"\n"):
        chunk = tls_conn.recv(1)
        if not chunk:
            return False
        auth_prompt += chunk
    
    if auth_prompt != b"LOGIN\n":
        LOGGER.error("Unexpected auth prompt: %s", auth_prompt)
        return False
    
    tls_conn.sendall(f"{username}\n".encode("utf-8"))
    tls_conn.sendall(f"{password}\n".encode("utf-8"))
    
    # Wait for auth response
    response = b""
    while not response.endswith(b"\n"):
        chunk = tls_conn.recv(1)
        if not chunk:
            return False
        response += chunk
    
    return response.strip() == b"OK"


def handle_socks5_connection(client_sock: socket.socket, server_host: str, server_port: int, 
                           ssl_context: ssl.SSLContext, username: str, password: str):
    """Handle a single SOCKS5 connection by tunneling through the TLS server"""
    try:
        # Connect to TLS server
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        tls_conn = ssl_context.wrap_socket(server_sock, server_hostname=server_host)
        tls_conn.connect((server_host, server_port))
        
        # Authenticate
        if not authenticate_with_server(tls_conn, username, password):
            LOGGER.error("Authentication failed")
            client_sock.close()
            tls_conn.close()
            return
        
        LOGGER.info("Authenticated successfully")
        
        # SOCKS5 handshake
        # Version
        version = client_sock.recv(1)
        if version != b"\x05":
            LOGGER.error("Invalid SOCKS version: %s", version)
            client_sock.close()
            tls_conn.close()
            return
        
        # Number of methods
        nmethods = client_sock.recv(1)
        if len(nmethods) != 1:
            LOGGER.error("Invalid nmethods")
            client_sock.close()
            tls_conn.close()
            return
        
        # Methods
        methods = client_sock.recv(ord(nmethods))
        if len(methods) != ord(nmethods):
            LOGGER.error("Invalid methods")
            client_sock.close()
            tls_conn.close()
            return
        
        # Send method selection (no auth required)
        client_sock.sendall(b"\x05\x00")
        
        # CONNECT request
        # Version
        version = client_sock.recv(1)
        if version != b"\x05":
            LOGGER.error("Invalid SOCKS version in request: %s", version)
            client_sock.close()
            tls_conn.close()
            return
        
        # Command
        cmd = client_sock.recv(1)
        if cmd != b"\x01":  # CONNECT
            LOGGER.error("Unsupported command: %s", cmd)
            client_sock.sendall(b"\x05\x07\x00\x01\x00\x00\x00\x00\x00\x00")  # Command not supported
            client_sock.close()
            tls_conn.close()
            return
        
        # Reserved
        rsv = client_sock.recv(1)
        if rsv != b"\x00":
            LOGGER.error("Invalid reserved byte: %s", rsv)
            client_sock.close()
            tls_conn.close()
            return
        
        # Address type
        atyp = client_sock.recv(1)
        if atyp == b"\x01":  # IPv4
            addr = client_sock.recv(4)
            port = client_sock.recv(2)
            target_host = socket.inet_ntoa(addr)
            target_port = int.from_bytes(port, "big")
        elif atyp == b"\x03":  # Domain name
            addr_len = client_sock.recv(1)
            addr = client_sock.recv(ord(addr_len))
            port = client_sock.recv(2)
            target_host = addr.decode("utf-8")
            target_port = int.from_bytes(port, "big")
        else:
            LOGGER.error("Unsupported address type: %s", atyp)
            client_sock.sendall(b"\x05\x08\x00\x01\x00\x00\x00\x00\x00\x00")  # Address type not supported
            client_sock.close()
            tls_conn.close()
            return
        
        LOGGER.info("SOCKS5 CONNECT request to %s:%d", target_host, target_port)
        
        # Send target to server
        tls_conn.sendall(f"CONNECT {target_host}:{target_port}\n".encode("utf-8"))
        
        # Wait for server response
        response = b""
        while not response.endswith(b"\n"):
            chunk = tls_conn.recv(1)
            if not chunk:
                LOGGER.error("Server closed connection during CONNECT")
                client_sock.sendall(b"\x05\x01\x00\x01\x00\x00\x00\x00\x00\x00")  # General failure
                client_sock.close()
                tls_conn.close()
                return
            response += chunk
        
        if response.strip() != b"OK":
            LOGGER.error("Server CONNECT failed: %s", response)
            client_sock.sendall(b"\x05\x01\x00\x01\x00\x00\x00\x00\x00\x00")  # General failure
            client_sock.close()
            tls_conn.close()
            return
        
        # Send SOCKS5 success response
        client_sock.sendall(b"\x05\x00\x00\x01\x00\x00\x00\x00\x00\x00")
        
        LOGGER.info("Tunnel established to %s:%d", target_host, target_port)
        
        # Start bidirectional relay
        def relay_data(src: socket.socket, dst: socket.socket, direction: str):
            try:
                while True:
                    data = src.recv(4096)
                    if not data:
                        break
                    dst.sendall(data)
            except Exception as e:
                LOGGER.debug("Relay %s error: %s", direction, e)
            finally:
                try:
                    src.close()
                    dst.close()
                except:
                    pass
        
        # Start relay threads
        client_to_server = threading.Thread(
            target=relay_data, 
            args=(client_sock, tls_conn, "client->server")
        )
        server_to_client = threading.Thread(
            target=relay_data, 
            args=(tls_conn, client_sock, "server->client")
        )
        
        client_to_server.daemon = True
        server_to_client.daemon = True
        
        client_to_server.start()
        server_to_client.start()
        
        # Wait for either thread to finish
        client_to_server.join()
        server_to_client.join()
        
        LOGGER.info("Tunnel to %s:%d closed", target_host, target_port)
        
    except Exception as e:
        LOGGER.error("Error in SOCKS5 connection: %s", e)
    finally:
        try:
            client_sock.close()
        except:
            pass
        try:
            tls_conn.close()
        except:
            pass


def main():
    parser = argparse.ArgumentParser(description="TLS SOCKS5 Tunnel Client")
    parser.add_argument("--config", required=True, help="Path to client config file")
    args = parser.parse_args()
    
    config = load_config(args.config)
    
    # Setup logging
    setup_logging(config.get("log_file", "logs/client.log"), 
                 config.get("log_level", "INFO"))
    
    # Create SSL context
    ssl_context = create_client_ssl_context(
        cafile=config["cafile"],
        check_hostname=config.get("check_hostname", True),
        min_tls_version=config.get("min_tls_version", "TLSv1_2")
    )
    
    # Start SOCKS5 server
    socks_host = config["socks_bind_host"]
    socks_port = config["socks_bind_port"]
    
    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_sock.bind((socks_host, socks_port))
    server_sock.listen(5)
    
    LOGGER.info("SOCKS5 proxy listening on %s:%d", socks_host, socks_port)
    LOGGER.info("Tunneling to server at %s:%d", 
               config["server_host"], config["server_port"])
    
    try:
        while True:
            client_sock, addr = server_sock.accept()
            LOGGER.info("New SOCKS5 connection from %s:%d", addr[0], addr[1])
            
            # Handle each connection in a separate thread
            thread = threading.Thread(
                target=handle_socks5_connection,
                args=(client_sock, config["server_host"], config["server_port"],
                     ssl_context, config["username"], config["password"])
            )
            thread.daemon = True
            thread.start()
            
    except KeyboardInterrupt:
        LOGGER.info("Shutting down...")
    finally:
        server_sock.close()


if __name__ == "__main__":
    main()
