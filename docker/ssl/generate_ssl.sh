#!/bin/bash
# Generate self-signed SSL certificate for development

mkdir -p "$(dirname "$0")"

# Generate private key
openssl genrsa -out key.pem 2048

# Generate self-signed certificate
openssl req -new -x509 -key key.pem -out cert.pem -days 365 -subj "/C=FR/ST=Paris/L=Paris/O=Devoirs IA/CN=localhost" \
  -addext "subjectAltName=DNS:localhost,IP:127.0.0.1"

echo "SSL certificate generated:"
echo "  - key.pem"
echo "  - cert.pem"

# Set permissions
chmod 600 key.pem
chmod 644 cert.pem