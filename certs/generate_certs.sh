#!/bin/bash

echo "Generating TLS certificates for Federated Learning Platform..."

CERT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$CERT_DIR"

echo -e "\n1. Generating CA key and certificate..."
openssl genrsa -out ca.key 2048
openssl req -new -x509 -days 3650 -key ca.key -out ca.crt -subj "/CN=Federated Learning CA"

echo -e "\n2. Generating server key and certificate..."
openssl genrsa -out server.key 2048
openssl req -new -key server.key -out server.csr -subj "/CN=localhost"
openssl x509 -req -days 3650 -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out server.crt \
    -extfile <(echo "subjectAltName=DNS:localhost,IP:127.0.0.1")

echo -e "\n3. Generating client A key and certificate..."
openssl genrsa -out client-a.key 2048
openssl req -new -key client-a.key -out client-a.csr -subj "/CN=center-a"
openssl x509 -req -days 3650 -in client-a.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out client-a.crt

echo -e "\n4. Generating client B key and certificate..."
openssl genrsa -out client-b.key 2048
openssl req -new -key client-b.key -out client-b.csr -subj "/CN=center-b"
openssl x509 -req -days 3650 -in client-b.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out client-b.crt

echo -e "\n5. Generating client C key and certificate..."
openssl genrsa -out client-c.key 2048
openssl req -new -key client-c.key -out client-c.csr -subj "/CN=center-c"
openssl x509 -req -days 3650 -in client-c.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out client-c.crt

echo -e "\n6. Cleaning up CSR files..."
rm -f *.csr *.srl

echo -e "\nCertificate generation completed!"
echo "Files created in: $CERT_DIR"
echo "  - ca.crt, ca.key"
echo "  - server.crt, server.key"
echo "  - client-a.crt, client-a.key"
echo "  - client-b.crt, client-b.key"
echo "  - client-c.crt, client-c.key"
