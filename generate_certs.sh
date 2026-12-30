#!/usr/bin/env bash
set -e

CERTS_DIR="./certs"
mkdir -p "$CERTS_DIR"

echo "=== Generando Certificados SSL/TLS Auto-firmados para MSFCTRL/IPI-Hunter ==="

openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout "$CERTS_DIR/server.key" \
  -out "$CERTS_DIR/server.crt" \
  -subj "/C=ES/ST=Lab/L=RedTeam/O=MSFCTRL/OU=AI-Security/CN=localhost"

chmod 600 "$CERTS_DIR/server.key"
chmod 644 "$CERTS_DIR/server.crt"

echo "[+] Certificados SSL/TLS generados exitosamente en $CERTS_DIR/"
