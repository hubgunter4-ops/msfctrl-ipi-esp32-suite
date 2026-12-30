#!/usr/bin/env bash
set -e

echo "=== [1/4] Verificando / Generando Certificados SSL/TLS ==="
if [ ! -f "./certs/server.crt" ]; then
    chmod +x generate_certs.sh
    ./generate_certs.sh
fi

echo "=== [2/4] Ejecutando Suite de Pruebas Unitarias de IPI-Hunter ==="
python3 test_ipi_suite.py

echo "=== [3/4] Construyendo Imagen Docker y Desplegando Stack ==="
docker-compose up -d --build --remove-orphans

echo "=== [4/4] Verificando Estado del Stack Seguros (Nginx + API) ==="
sleep 3
docker-compose ps

echo "✅ Despliegue completado exitosamente."
echo "   - HTTPS Proxy Reverso: https://localhost"
echo "   - HTTP Redirección:    http://localhost (301 -> HTTPS)"
