# Python TLS SOCKS5 Tunnel (Private VPN-like)

This project provides a minimal, closed, encrypted TCP tunnel: a SOCKS5 proxy over TLS. Clients run a local SOCKS5 proxy that forwards CONNECT requests through a TLS-encrypted connection to the server, which then connects to the requested destination and relays traffic.

It is not a full IP-layer VPN (no TUN/TAP), but it provides secure, authenticated TCP tunneling suitable for many private network use cases.

## Features

- TLS (TLS 1.2+) encryption using Python `ssl`
- Username/password authentication
- Threaded server with per-connection relays
- Client exposes local SOCKS5 (port 1080 by default)
- Logging with rotation
- Minimal dependencies (stdlib only)
- Cross-platform (Windows, Linux)

## Quick Start

1) Generate server certificates (self-signed dev example):

```bash
bash scripts/generate_certs.sh
```

On Windows PowerShell:

```powershell
./scripts/generate_certs.ps1
```

This creates `certs/server.crt`, `certs/server.key`, and `certs/ca.crt`.

2) Configure server and client in `config/server_config.json` and `config/client_config.json`.

3) Start the server:

```bash
python server.py --config config/server_config.json
```

4) Start the client (local SOCKS5 on 127.0.0.1:1080):

```bash
python client.py --config config/client_config.json
```

5) Configure your application to use the SOCKS5 proxy at `127.0.0.1:1080`.

## Configuration

`config/server_config.json` example:

```json
{
  "bind_host": "0.0.0.0",
  "bind_port": 1194,
  "certfile": "certs/server.crt",
  "keyfile": "certs/server.key",
  "cafile": "certs/ca.crt",
  "require_client_cert": false,
  "min_tls_version": "TLSv1_2",
  "log_file": "logs/server.log",
  "users": {
    "admin": "admin_password"
  }
}
```

`config/client_config.json` example:

```json
{
  "server_host": "127.0.0.1",
  "server_port": 1194,
  "socks_bind_host": "127.0.0.1",
  "socks_bind_port": 1080,
  "cafile": "certs/ca.crt",
  "check_hostname": false,
  "min_tls_version": "TLSv1_2",
  "username": "admin",
  "password": "admin_password",
  "log_file": "logs/client.log"
}
```

Notes:
- For production, use proper CA-signed certificates and set `check_hostname: true` on the client, and `require_client_cert: true` with client certificates if desired.
- Replace plaintext passwords with a stronger auth mechanism in production.

## Security

- Uses `ssl.SSLContext` with TLS 1.2+ only by default
- Certificate verification on client using provided CA
- Optional client certificate verification on server
- Authentication via username/password at tunnel start

## Certificates

The scripts in `scripts/` generate a simple self-signed CA and a server certificate signed by that CA for development. Adjust CN/SAN as needed.

## Logging

Logs are written to `logs/` with rotation. Check `--log-level` for verbosity.

## Limitations

- TCP only, via SOCKS5 CONNECT. No UDP associate support.
- Not a kernel-level VPN (no TUN/TAP). Application-layer proxying only.

## License

Private/internal use. Adapt as needed.


