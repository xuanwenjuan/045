#!/usr/bin/env python3
import os
import sys
import ipaddress
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from cryptography.hazmat.primitives import serialization, hashes
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives.serialization import Encoding, PrivateFormat, NoEncryption
except ImportError:
    print("Installing cryptography package...")
    os.system(f"{sys.executable} -m pip install cryptography")
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from cryptography.hazmat.primitives import serialization, hashes
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives.serialization import Encoding, PrivateFormat, NoEncryption

CERT_DIR = Path(__file__).parent

def generate_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)

def save_key(key, filename):
    with open(CERT_DIR / filename, "wb") as f:
        f.write(key.private_bytes(
            encoding=Encoding.PEM,
            format=PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=NoEncryption(),
        ))

def save_cert(cert, filename):
    with open(CERT_DIR / filename, "wb") as f:
        f.write(cert.public_bytes(Encoding.PEM))

def generate_ca():
    print("\n1. Generating CA key and certificate...")
    ca_key = generate_key()
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, "Federated Learning CA"),
    ])
    ca_cert = x509.CertificateBuilder().subject_name(
        subject
    ).issuer_name(
        issuer
    ).public_key(
        ca_key.public_key()
    ).serial_number(
        x509.random_serial_number()
    ).not_valid_before(
        datetime.now(timezone.utc)
    ).not_valid_after(
        datetime.now(timezone.utc) + timedelta(days=3650)
    ).add_extension(
        x509.BasicConstraints(ca=True, path_length=None),
        critical=True,
    ).sign(ca_key, hashes.SHA256())
    
    save_key(ca_key, "ca.key")
    save_cert(ca_cert, "ca.crt")
    return ca_key, ca_cert

def generate_server_cert(ca_key, ca_cert):
    print("\n2. Generating server key and certificate...")
    server_key = generate_key()
    subject = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, "localhost"),
    ])
    server_cert = x509.CertificateBuilder().subject_name(
        subject
    ).issuer_name(
        ca_cert.subject
    ).public_key(
        server_key.public_key()
    ).serial_number(
        x509.random_serial_number()
    ).not_valid_before(
        datetime.now(timezone.utc)
    ).not_valid_after(
        datetime.now(timezone.utc) + timedelta(days=3650)
    ).add_extension(
        x509.SubjectAlternativeName([
            x509.DNSName("localhost"),
            x509.IPAddress(ipaddress.IPv4Address("127.0.0.1")),
        ]),
        critical=False,
    ).sign(ca_key, hashes.SHA256())
    
    save_key(server_key, "server.key")
    save_cert(server_cert, "server.crt")

def generate_client_cert(ca_key, ca_cert, client_id, common_name):
    print(f"\nGenerating {client_id} key and certificate...")
    client_key = generate_key()
    subject = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, common_name),
    ])
    client_cert = x509.CertificateBuilder().subject_name(
        subject
    ).issuer_name(
        ca_cert.subject
    ).public_key(
        client_key.public_key()
    ).serial_number(
        x509.random_serial_number()
    ).not_valid_before(
        datetime.now(timezone.utc)
    ).not_valid_after(
        datetime.now(timezone.utc) + timedelta(days=3650)
    ).sign(ca_key, hashes.SHA256())
    
    save_key(client_key, f"{client_id}.key")
    save_cert(client_cert, f"{client_id}.crt")

def main():
    print("Generating TLS certificates for Federated Learning Platform...")
    print(f"Output directory: {CERT_DIR}")
    
    ca_key, ca_cert = generate_ca()
    generate_server_cert(ca_key, ca_cert)
    generate_client_cert(ca_key, ca_cert, "client-a", "center-a")
    generate_client_cert(ca_key, ca_cert, "client-b", "center-b")
    generate_client_cert(ca_key, ca_cert, "client-c", "center-c")
    
    print("\nCertificate generation completed!")
    print(f"Files created in: {CERT_DIR}")
    print("  - ca.crt, ca.key")
    print("  - server.crt, server.key")
    print("  - client-a.crt, client-a.key")
    print("  - client-b.crt, client-b.key")
    print("  - client-c.crt, client-c.key")

if __name__ == "__main__":
    main()
