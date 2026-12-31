# Auditoría estática v3 (2026-12-31)

ZIP auditado sin ejecutar su código; original intacto. Clasificación: **no apto para desplegar/flashear tal cual; apto solo como código en revisión en repo privado**.

## Corrigió vs v2
- S3 UNO por CH340 `/dev/ttyUSB0` en platformio/README/flasher; sin CDC forzado en el target (ttyACM solo se escanea).
- NodeMCU pinout VSPI propio (CE IO4/CSN IO5/SCK IO18/MISO IO19/MOSI IO23), ya no copia el S3.
- NRF pasivo por defecto: `startListening()` al iniciar; baliza solo con `beacon on` explícito.
- Build honesto: `build_and_flash.py` y flasher salen 1 si falla; flasheo completo bootloader+particiones+app o `pio upload`.
- API: nombres saneados con basename + contención en storage (traversal cerrado en rutas), bind local 127.0.0.1, re-escaneo tras limpiar con estado warning si quedan hallazgos.
- README, CI con tests + compilación PlatformIO, hardening con propietario/grupo y salida 1.

## Sigue mal
- Módulos ofensivos mezclados en el ZIP (emisión mDNS/SSDP, generador de artefactos malformados, runner de payloads, PoC de PDF envenenado, panel Red Team): **excluidos de esta subida**.
- API sin autenticación ni límite de tamaño; descarga pública por nombre; CORS importado pero no configurado. No exponerla.
- Redacción PDF incompleta: detector solo busca "override" e invisible, pero redacta solo bloques con "override"; fallback pypdf copia la página sin redactar y el PDF "limpio" de muestra conserva idéntico el texto inyectado (solo cambió metadato). Re-escaneo usa el mismo detector estrecho.
- Docker/compose/nginx sin corregir (API 0.0.0.0, healthcheck curl ausente, nginx sin servicio en compose): excluidos de esta subida.
- Sin evidencia de compilación ni prueba en hardware; no flashear sin compilar y probar en placa.

## IPI capas 3-5
Pre-escaneo: ZIP sin comentario, sin symlinks ni traversal; imperativos solo dentro de módulos ofensivos/PoC excluidos y patrones de detección; PDFs de muestra con texto inyectado de prueba, excluidos. Sin copia redactada apta: el contenido excluido sigue no apto.
