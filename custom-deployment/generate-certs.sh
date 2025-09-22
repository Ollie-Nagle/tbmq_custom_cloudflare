#!/bin/bash

# Create certificates directory if it doesn't exist
mkdir -p certificates

# Generate a private key
openssl genrsa -out certificates/server_key.pem 2048

# Generate a certificate signing request (CSR)
openssl req -new -key certificates/server_key.pem -out certificates/server.csr -subj "/C=AU/ST=State/L=City/O=Aptium/OU=Scanner/CN=aptium-scanner.local"

# Generate a self-signed certificate
openssl x509 -req -days 365 -in certificates/server.csr -signkey certificates/server_key.pem -out certificates/server.pem

# Create a combined PEM file for HAProxy
cat certificates/server.pem certificates/server_key.pem > certificates/combined.pem

echo "Self-signed certificates generated successfully in the certificates directory."