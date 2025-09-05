import ssl
from typing import Optional


def create_server_ssl_context(
    certfile: str,
    keyfile: str,
    cafile: Optional[str] = None,
    require_client_cert: bool = False,
    min_tls_version: str = "TLSv1_2",
) -> ssl.SSLContext:
    context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)

    if min_tls_version == "TLSv1_3":
        context.minimum_version = ssl.TLSVersion.TLSv1_3
    else:
        context.minimum_version = ssl.TLSVersion.TLSv1_2

    context.load_cert_chain(certfile=certfile, keyfile=keyfile)

    if cafile:
        context.load_verify_locations(cafile=cafile)

    if require_client_cert:
        context.verify_mode = ssl.CERT_REQUIRED
    else:
        context.verify_mode = ssl.CERT_NONE

    # Prefer strong ciphers; let system defaults choose sane ones
    context.set_ciphers("ECDHE+AESGCM:ECDHE+CHACHA20:@STRENGTH")
    context.options |= ssl.OP_NO_COMPRESSION

    return context


def create_client_ssl_context(
    cafile: str,
    check_hostname: bool = False,
    min_tls_version: str = "TLSv1_2",
) -> ssl.SSLContext:
    context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH, cafile=cafile)

    if min_tls_version == "TLSv1_3":
        context.minimum_version = ssl.TLSVersion.TLSv1_3
    else:
        context.minimum_version = ssl.TLSVersion.TLSv1_2

    context.check_hostname = check_hostname
    context.options |= ssl.OP_NO_COMPRESSION
    context.set_ciphers("ECDHE+AESGCM:ECDHE+CHACHA20:@STRENGTH")

    return context



