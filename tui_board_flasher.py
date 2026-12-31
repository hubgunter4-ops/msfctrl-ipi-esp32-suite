#!/usr/bin/env python3
"""
Terminal TUI Board Flasher & Discovery Tool for ESP32 / ESP32-S3
-----------------------------------------------------------------
Herramienta TUI interactiva y de consola para:
1. Escanear puertos serie (/dev/ttyUSB*, /dev/ttyACM*) e identificar bridges USB-UART (CH340, CP210x, FTDI).
2. Comprobar la presencia de esptool / platformio.
3. Ejecutar la secuencia de grabado completa (Bootloader + Tabla de Particiones + App) o invocar `pio run -t upload`.
"""

import sys
import os
import glob
import subprocess
import argparse
from typing import List, Dict, Any

def discover_serial_ports() -> List[Dict[str, str]]:
    """Identifica puertos serie disponibles y deduce el puente USB-Serial."""
    ports = glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*")
    devices = []
    
    for port in sorted(ports):
        dev_info = {
            "port": port,
            "type": "USB-CDC Nativo" if "ttyACM" in port else "USB-UART (CH340/CP210x)",
            "vendor": "Desconocido"
        }
        # Intentar leer metadatos de udev/sysfs si están disponibles
        sysfs_path = f"/sys/class/tty/{os.path.basename(port)}/device"
        if os.path.exists(sysfs_path):
            dev_info["vendor"] = "Detectado via sysfs"
        devices.append(dev_info)
        
    return devices

def check_flashing_tools() -> Dict[str, bool]:
    """Verifica disponibilidad de herramientas de flasheo en el sistema."""
    has_pio = subprocess.run(["which", "pio"], capture_output=True).returncode == 0
    has_esptool = subprocess.run(["which", "esptool.py"], capture_output=True).returncode == 0
    return {"pio": has_pio, "esptool": has_esptool}

def flash_device(target_env: str, port: str, baud: int = 921600) -> bool:
    """
    Ejecuta el flasheo real del dispositivo.
    Prioriza `pio run -t upload --upload-port <port>`, o flashea el conjunto completo de imágenes con esptool.py.
    """
    tools = check_flashing_tools()
    print(f"\n⚡ [FLASH] Iniciando secuencia de grabado para target [{target_env}] en puerto [{port}]...")

    if tools["pio"]:
        cmd = ["pio", "run", "-e", target_env, "-t", "upload", "--upload-port", port]
        print(f"[*] Ejecutando: {' '.join(cmd)}")
        res = subprocess.run(cmd)
        if res.returncode == 0:
            print("✅ Flasheo completado exitosamente con PlatformIO.")
            return True
        else:
            print(f"❌ Error durante el flasheo con PlatformIO (Código de salida: {res.returncode}).")
            return False

    elif tools["esptool"]:
        # Buscar imágenes binarias compiladas
        build_dir = os.path.join(os.path.dirname(__file__), ".pio", "build", target_env)
        bootloader = os.path.join(build_dir, "bootloader.bin")
        partitions = os.path.join(build_dir, "partitions.bin")
        firmware = os.path.join(build_dir, "firmware.bin")

        if not os.path.exists(firmware):
            print(f"❌ Error: No se encontró el binario compilado en {firmware}. Ejecute la compilación primero.")
            return False

        chip_type = "esp32s3" if "s3" in target_env.lower() else "esp32"
        boot_offset = "0x0" if chip_type == "esp32s3" else "0x1000"

        cmd = [
            "esptool.py", "--chip", chip_type, "--port", port, "--baud", str(baud),
            "write_flash", "-z",
            boot_offset, bootloader if os.path.exists(bootloader) else firmware,
            "0x8000", partitions if os.path.exists(partitions) else firmware,
            "0x10000", firmware
        ]
        print(f"[*] Ejecutando grabación completa esptool.py: {' '.join(cmd)}")
        res = subprocess.run(cmd)
        if res.returncode == 0:
            print("✅ Flasheo de imagen completa realizado exitosamente.")
            return True
        else:
            print(f"❌ Error en esptool.py (Código de salida: {res.returncode}).")
            return False
    else:
        print("❌ Error: Ni 'pio' ni 'esptool.py' están instalados en este entorno.")
        return False

def show_tui_interface():
    """Muestra la interfaz de consola formateada."""
    print("=" * 70)
    print(" 🛠️  TERMINAL TUI BOARD FLASHER & DISCOVERY TOOL ")
    print("=" * 70)
    
    ports = discover_serial_ports()
    print("\n[1] DISPOSITIVOS Y PUERTOS SERIE DETECTADOS:")
    if not ports:
        print("  [!] Ningún dispositivo USB-Serial / USB-CDC detectado en el sistema.")
        print("      Conecte la placa ESP32 / ESP32-S3 a un puerto USB y vuelva a ejecutar.")
    else:
        for p in ports:
            print(f"  - Puerto: {p['port']} | Tipo: {p['type']} | Info: {p['vendor']}")

    tools = check_flashing_tools()
    print("\n[2] HERRAMIENTAS DE FLASHEO:")
    print(f"  - PlatformIO CLI (pio): {'Disponible' if tools['pio'] else 'No encontrado'}")
    print(f"  - esptool.py:           {'Disponible' if tools['esptool'] else 'No encontrado (Instalar con: pip install esptool)'}")

    print("\n[3] COMANDOS RÁPIDOS:")
    print("  - Flashear ESP32-S3 UNO: python3 tui_board_flasher.py --flash esp32-s3-uno --port /dev/ttyUSB0")
    print("  - Flashear NodeMCU-32S:  python3 tui_board_flasher.py --flash nodemcu-32s --port /dev/ttyUSB0")
    print("=" * 70)

def main():
    parser = argparse.ArgumentParser(description="Terminal TUI Flasher & Hardware Discovery")
    parser.add_argument("--check", action="store_true", help="Escanear y mostrar puertos serie y herramientas")
    parser.add_argument("--flash", choices=["esp32-s3-uno", "nodemcu-32s", "esp32-s3-devkitc-1"], help="Target a flashear")
    parser.add_argument("--port", default="/dev/ttyUSB0", help="Puerto serie (default: /dev/ttyUSB0)")
    parser.add_argument("--baud", type=int, default=921600, help="Velocidad de grabado (default: 921600)")

    args = parser.parse_args()

    if args.flash:
        success = flash_device(args.flash, args.port, args.baud)
        sys.exit(0 if success else 1)
    else:
        show_tui_interface()

if __name__ == "__main__":
    main()
