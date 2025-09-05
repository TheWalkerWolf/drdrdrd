#!/usr/bin/env bash
set -euo pipefail

mkdir -p certs

CA_KEY=certs/ca.key
CA_CRT=certs/ca.crt
SRV_KEY=certs/server.key
SRV_CSR=certs/server.csr
SRV_CRT=certs/server.crt

openssl genrsa -out "$CA_KEY" 4096
openssl req -x509 -new -nodes -key "$CA_KEY" -sha256 -days 3650 -subj "/CN=Dev-CA" -out "$CA_CRT"

openssl genrsa -out "$SRV_KEY" 4096
openssl req -new -key "$SRV_KEY" -subj "/CN=localhost" -out "$SRV_CSR"

cat > certs/server.ext << EOF
basicConstraints = CA:FALSE
keyUsage = digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = @alt_names
[alt_names]
DNS.1 = localhost
IP.1 = 127.0.0.11
EOF

openssl x509 -req -in "$SRV_CSR" -CA "$CA_CRT" -CAkey "$CA_KEY" -CAcreateserial -out "$SRV_CRT" -days 825 -sha256 -extfile certs/server.ext

echo "Certificates generated in ./certs"







