Write-Host "Generating TLS certificates for Federated Learning Platform..." -ForegroundColor Green

$certDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $certDir

Write-Host "`n1. Generating CA key and certificate..." -ForegroundColor Cyan
openssl genrsa -out ca.key 2048
openssl req -new -x509 -days 3650 -key ca.key -out ca.crt -subj "/CN=Federated Learning CA"

Write-Host "`n2. Generating server key and certificate..." -ForegroundColor Cyan
openssl genrsa -out server.key 2048
openssl req -new -key server.key -out server.csr -subj "/CN=localhost"
"subjectAltName=DNS:localhost,IP:127.0.0.1" | Out-File -FilePath server_ext.cnf -Encoding ASCII
openssl x509 -req -days 3650 -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out server.crt `
    -extfile server_ext.cnf
Remove-Item server_ext.cnf

Write-Host "`n3. Generating client A key and certificate..." -ForegroundColor Cyan
openssl genrsa -out client-a.key 2048
openssl req -new -key client-a.key -out client-a.csr -subj "/CN=center-a"
openssl x509 -req -days 3650 -in client-a.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out client-a.crt

Write-Host "`n4. Generating client B key and certificate..." -ForegroundColor Cyan
openssl genrsa -out client-b.key 2048
openssl req -new -key client-b.key -out client-b.csr -subj "/CN=center-b"
openssl x509 -req -days 3650 -in client-b.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out client-b.crt

Write-Host "`n5. Generating client C key and certificate..." -ForegroundColor Cyan
openssl genrsa -out client-c.key 2048
openssl req -new -key client-c.key -out client-c.csr -subj "/CN=center-c"
openssl x509 -req -days 3650 -in client-c.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out client-c.crt

Write-Host "`n6. Cleaning up CSR files..." -ForegroundColor Cyan
Remove-Item *.csr
Remove-Item *.srl

Write-Host "`nCertificate generation completed!" -ForegroundColor Green
Write-Host "Files created in: $certDir" -ForegroundColor Yellow
Write-Host "  - ca.crt, ca.key"
Write-Host "  - server.crt, server.key"
Write-Host "  - client-a.crt, client-a.key"
Write-Host "  - client-b.crt, client-b.key"
Write-Host "  - client-c.crt, client-c.key"
