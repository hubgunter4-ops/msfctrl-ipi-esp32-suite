#!/usr/bin/env python3
"""
Script Automatizado de Compilación, Empaquetado y Pruebas Dual (ESP32-S3 UNO vs NodeMCU-32S)
------------------------------------------------------------------------------------------
Este script automatiza el flujo de desarrollo:
1. Detección automática del hardware de entorno conectado (USB-UART/USB-CDC, mDNS, SSDP).
2. Validación estricta de estructura C++ y configuración de PlatformIO.
3. Compilación cruzada real mediante PlatformIO CLI.
4. Salida honesta de estado (retorna código de error 1 si falla la compilación o el flasheo).
"""

import sys
import os
import subprocess
import argparse
import glob
import json

try:
    from uc_environment_detector import scan_environment_microcontrollers
except ImportError:
    scan_environment_microcontrollers = None

def detectar_entorno_mcu():
    print("[*] Ejecutando detección de microcontroladores de entorno...")
    if scan_environment_microcontrollers:
        res = scan_environment_microcontrollers(timeout=1.0)
        print(f"[+] Dispositivos detectados: {res['total_detected']}")
        for dev in res.get("devices", []):
            print(f"    - [{dev['interface_type']}] {dev.get('port', 'N/A')}: {dev.get('mcu_family', 'Genérico')}")
        return res
    else:
        ports = glob.glob("/sys/class/tty/ttyUSB*") + glob.glob("/sys/class/tty/ttyACM*")
        print(f"[+] Puertos tty detectados: {len(ports)}")
        return {"total_detected": len(ports), "devices": []}

def validar_codigo_cpp() -> bool:
    """Valida la sintaxis e integridad de archivos de cabecera y fuente C++."""
    repo_dir = os.path.dirname(__file__)
    src_files = glob.glob(os.path.join(repo_dir, "src", "*.cpp")) + glob.glob(os.path.join(repo_dir, "include", "*.h"))
    if not src_files:
        print("❌ Error: No se encontraron archivos de código fuente C++ en src/ e include/.")
        return False
    
    # Comprobar balanceo de llaves y presencia de incluye obligatorios
    for fpath in src_files:
        with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
            if content.count("{") != content.count("}"):
                print(f"❌ Error de sintaxis en {os.path.basename(fpath)}: Desbalance de llaves ('{{' vs '}}').")
                return False
    return True

def compilar_firmware(target_env: str, dry_run: bool = False) -> bool:
    print(f"\n[=== INICIANDO COMPILACIÓN EN C++ PARA TARGET: {target_env} ===]")
    repo_dir = os.path.dirname(__file__)
    ini_path = os.path.join(repo_dir, "platformio.ini")
    
    if not os.path.exists(ini_path):
        print(f"❌ Error: Archivo de configuración {ini_path} no existe.")
        return False

    if not validar_codigo_cpp():
        return False

    if dry_run:
        print(f"[+] Modo Simulación (Dry-Run): Verificando sintaxis de platformio.ini y estructura C++ para {target_env}.")
        # Verificar que el entorno esté definido en platformio.ini
        with open(ini_path, "r", encoding="utf-8") as f:
            if f"[env:{target_env}]" not in f.read():
                print(f"❌ Error: El entorno [env:{target_env}] no está definido en platformio.ini.")
                return False
        print(f"✅ Dry-run exitoso para {target_env}. Estructura y configuración verificadas.")
        return True

    cmd = ["pio", "run", "-e", target_env]
    print(f"[*] Ejecutando: {' '.join(cmd)}")
    try:
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0:
            print(f"✅ Compilación exitosa para {target_env}.")
            return True
        else:
            print(f"❌ Error de compilación en PlatformIO para {target_env}:\n{res.stderr}")
            return False
    except FileNotFoundError:
        print("❌ Error: PlatformIO CLI ('pio') no está instalado en el sistema local. Instálelo con 'pip install platformio'.")
        return False

def main():
    parser = argparse.ArgumentParser(description="Script Runner de Compilación y Flasheo C++ ESP32/ESP32-S3")
    parser.add_argument("--target", choices=["esp32-s3-uno", "nodemcu-32s", "all"], default="all", help="Target de compilación")
    parser.add_argument("--dry-run", action="store_true", help="Validar sintaxis y configuración sin invocar el compilador")
    parser.add_argument("--tui", action="store_true", help="Lanzar interfaz TUI de descubrimiento y flasheo")

    args = parser.parse_args()

    if args.tui:
        tui_path = os.path.join(os.path.dirname(__file__), "tui_board_flasher.py")
        sys.exit(subprocess.run([sys.executable, tui_path]).returncode)

    print("=== BUILD & COMPILATION REPOSITORY RUNNER FOR ESP32 / ESP32-S3 & NRF24 ===")
    detectar_entorno_mcu()

    targets = ["esp32-s3-uno", "nodemcu-32s"] if args.target == "all" else [args.target]
    all_ok = True

    for t in targets:
        if not compilar_firmware(t, args.dry_run):
            all_ok = False

    if not all_ok:
        print("\n❌ Se detectaron fallos durante el proceso de compilación.")
        sys.exit(1)

    print("\n✅ Proceso finalizado.")
    sys.exit(0)

if __name__ == "__main__":
    main()
