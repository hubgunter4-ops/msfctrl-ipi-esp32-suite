# 📡 MSFCTRL: Repositorio de Compilación C++ ESP32/ESP32-S3 y Suite nRF24

Repositorio modular de desarrollo de firmware C++ Bare-Metal y servicios defensivos de seguridad para **ESP32-S3 UNO** (con puente serie CH340) y **ESP32 NodeMCU-32S** (Xtensa LX6).

---

## 🔌 1. Mapeo de Pines Hardware (Pinout nRF24L01+)

### Target 1: ESP32-S3 UNO (CH340 USB-UART / `/dev/ttyUSB0`)
| Transceptor nRF24L01+ | Pin ESP32-S3 UNO | Función SPI / GPIO |
| :--- | :--- | :--- |
| **CE** | `IO14` | Chip Enable (TX/RX Control) |
| **CSN** | `IO10` | Chip Select Not (SPI SS) |
| **SCK** | `IO12` | Serial Clock |
| **MOSI** | `IO11` | Master Out Slave In |
| **MISO** | `IO13` | Master In Slave Out |
| **VCC** | `3V3` | Alimentación 3.3V (Regulada) |
| **GND** | `GND` | Tierra Común |

### Target 2: ESP32 NodeMCU-32S (CP2102 / `/dev/ttyUSB0`)
| Transceptor nRF24L01+ | Pin NodeMCU-32S | Función VSPI / GPIO |
| :--- | :--- | :--- |
| **CE** | `IO4` | Chip Enable |
| **CSN** | `IO5` | Chip Select Not |
| **SCK** | `IO18` | VSPI CLK |
| **MISO** | `IO19` | VSPI MISO |
| **MOSI** | `IO23` | VSPI MOSI |

---

## 🛠️ 2. Compilación del Firmware C++

El proyecto utiliza **PlatformIO CLI**. Para compilar los binarios de firmware:

```bash
# Compilar para ESP32-S3 UNO (CH340)
pio run -e esp32-s3-uno

# Compilar para ESP32 NodeMCU-32S
pio run -e nodemcu-32s

# Ejecutar validación de sintaxis C++ sin compilar
python3 build_and_flash.py --dry-run
```

---

## ⚡ 3. Detección y Grabado (Flasheo de Placa)

Utilice la herramienta interactiva TUI o la línea de comandos para flashear la imagen completa (Bootloader + Particiones + App):

```bash
# Escanear puertos serie y verificar herramientas
python3 tui_board_flasher.py --check

# Flashear ESP32-S3 UNO en /dev/ttyUSB0
python3 tui_board_flasher.py --flash esp32-s3-uno --port /dev/ttyUSB0

# Flashear NodeMCU-32S en /dev/ttyUSB0
python3 tui_board_flasher.py --flash nodemcu-32s --port /dev/ttyUSB0
```

---

## 🛡️ 4. Servidor de Seguridad y Sanitización PDF (`doc_service.py`)

Microservicio FastAPI para escaneo y redacción física de metadatos y texto invisibilizado en documentos PDF:

```bash
# Iniciar servidor local
python3 ipi_msfctrl_api.py
```

### Endpoints Principales:
* **`POST /api/scan`**: Analiza un PDF y retorna bloques con patrones de texto e instrucciones invisibilizadas.
* **`POST /api/clean`**: Aplica redacción física sobre rectángulos de texto en el PDF, purga metadatos y re-escanea de forma automática.
* **`GET /api/download/{filename}`**: Descarga el archivo sanitizado desde el almacenamiento aislado (`storage/`).

---

## 🧪 5. Pruebas Automatizadas y Auditoría de Sistema

```bash
# Ejecutar suite de pruebas unitarias e integración de la API
python3 test_ipi_suite.py

# Auditar permisos de archivos críticos y binarios SUID/SGID
python3 sys_hardening_auditor.py --json
```
