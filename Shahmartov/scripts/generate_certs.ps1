Param()
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

New-Item -ItemType Directory -Force -Path certs | Out-Null

$CA_KEY = "certs/ca.key"
$CA_CRT = "certs/ca.crt"
$SRV_KEY = "certs/server.key"
$SRV_CSR = "certs/server.csr"
$SRV_CRT = "certs/server.crt"

# Resolve OpenSSL
$opensslCmd = $null
try {
  $cmd = Get-Command openssl -ErrorAction Stop
  $opensslCmd = $cmd.Source
} catch {
  $gitOpenSsl = "C:\\Program Files\\Git\\usr\\bin\\openssl.exe"
  if (Test-Path $gitOpenSsl) {
    $opensslCmd = $gitOpenSsl
  }
}
if (-not $opensslCmd) {
  throw "OpenSSL not found. Install OpenSSL or Git for Windows."
}

& $opensslCmd genrsa -out $CA_KEY 4096
& $opensslCmd req -x509 -new -nodes -key $CA_KEY -sha256 -days 3650 -subj "/CN=Dev-CA" -out $CA_CRT

& $opensslCmd genrsa -out $SRV_KEY 4096
& $opensslCmd req -new -key $SRV_KEY -subj "/CN=localhost" -out $SRV_CSR

@"
basicConstraints = CA:FALSE
keyUsage = digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = @alt_names
[alt_names]
DNS.1 = localhost
IP.1 = 127.0.0.1
"@ | Set-Content -Path certs/server.ext -Encoding ascii

& $opensslCmd x509 -req -in $SRV_CSR -CA $CA_CRT -CAkey $CA_KEY -CAcreateserial -out $SRV_CRT -days 825 -sha256 -extfile certs/server.ext

Write-Host "Certificates generated in ./certs"


