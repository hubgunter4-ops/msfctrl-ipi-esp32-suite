#!/usr/bin/env python3
"""
ESP32-S3 Automated Payload Runner & Panic Monitor
-------------------------------------------------
Envia los artifacts de prueba a través de UART (Serial) o Socket TCP,
capturando la salida en tiempo real para detectar cuelgues y "Guru Meditation Error".
"""

import os
import sys
import time
import json
import socket
import re
from typing import Dict, List, Any

try:
    import serial
    HAS_SERIAL = True
except ImportError:
    HAS_SERIAL = False


class ESP32S3TestRunner:
    CRASH_PATTERNS = [
        r"Guru Meditation Error",
        r"Core \d panic'ed",
        r"StoreProhibited",
        r"LoadProhibited",
        r"InstrFetchProhibited",
        r"IllegalInstruction",
        r"Alignment",
        r"Backtrace:",
        r"abort\(\) was called",
        r"ESP-IDF Panic Handler",
    ]

    def __init__(self, artifacts_dir: str = "esp32s3_test_artifacts", timeout: float = 3.0):
        self.artifacts_dir = artifacts_dir
        self.timeout = timeout
        self.compiled_patterns = [re.compile(p, re.IGNORECASE) for p in self.CRASH_PATTERNS]
        self.results: List[Dict[str, Any]] = []

    def _obtener_payloads(self) -> List[str]:
        if not os.path.exists(self.artifacts_dir):
            raise FileNotFoundError(f"El directorio '{self.artifacts_dir}' no existe. Ejecute esp32_builder.py primero.")
        return sorted([f for f in os.listdir(self.artifacts_dir) if f.endswith(".bin")])

    def _analizar_logs(self, log_data: str) -> Dict[str, Any]:
        crashes_detectados = []
        backtraces = []

        for line in log_data.splitlines():
            for pattern in self.compiled_patterns:
                if pattern.search(line):
                    crashes_detectados.append(line.strip())
                    break
            if "Backtrace:" in line:
                backtraces.append(line.strip())

        return {
            "has_crash": len(crashes_detectados) > 0,
            "crash_signatures": crashes_detectados,
            "backtraces": backtraces,
        }

    def probar_via_uart(self, port: str = "/dev/ttyUSB0", baudrate: int = 115200) -> List[Dict[str, Any]]:
        if not HAS_SERIAL:
            print("[!] Librería 'pyserial' no disponible en el sistema.")
            return []

        payloads = self._obtener_payloads()
        print(f"[*] Iniciando pruebas por UART ({port} @ {baudrate} bps)...")

        try:
            ser = serial.Serial(port, baudrate, timeout=self.timeout)
            time.sleep(0.5)
        except Exception as e:
            print(f"[!] Error abriendo el puerto serie: {e}")
            return []

        for nombre_file in payloads:
            ruta = os.path.join(self.artifacts_dir, nombre_file)
            with open(ruta, "rb") as f:
                data = f.read()

            print(f"\n[>] Enviando '{nombre_file}' ({len(data)} bytes)...")
            ser.reset_input_buffer()
            ser.write(data)
            ser.flush()

            start_time = time.time()
            received_bytes = bytearray()

            while (time.time() - start_time) < self.timeout:
                if ser.in_waiting > 0:
                    received_bytes.extend(ser.read(ser.in_waiting))
                time.sleep(0.05)

            log_texto = received_bytes.decode("utf-8", errors="replace")
            analisis = self._analizar_logs(log_texto)

            res = {
                "payload": nombre_file,
                "size_bytes": len(data),
                "transport": "UART",
                "target": port,
                "crash_detected": analisis["has_crash"],
                "signatures": analisis["crash_signatures"],
                "backtraces": analisis["backtraces"],
                "raw_log_snippet": log_texto[:300],
            }
            self.results.append(res)
            self._imprimir_resumen(res)

        ser.close()
        return self.results

    def probar_via_tcp(self, host: str = "192.168.1.150", port: int = 8888) -> List[Dict[str, Any]]:
        payloads = self._obtener_payloads()
        print(f"[*] Iniciando pruebas por TCP ({host}:{port})...")

        for nombre_file in payloads:
            ruta = os.path.join(self.artifacts_dir, nombre_file)
            with open(ruta, "rb") as f:
                data = f.read()

            print(f"\n[>] Enviando '{nombre_file}' ({len(data)} bytes)...")
            received_bytes = bytearray()
            crash_detected = False

            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.settimeout(self.timeout)
                s.connect((host, port))
                s.sendall(data)

                try:
                    while True:
                        chunk = s.recv(1024)
                        if not chunk:
                            break
                        received_bytes.extend(chunk)
                except socket.timeout:
                    pass
                s.close()

                log_texto = received_bytes.decode("utf-8", errors="replace")
                analisis = self._analizar_logs(log_texto)
                crash_detected = analisis["has_crash"]

            except (socket.error, ConnectionResetError, ConnectionRefusedError) as e:
                log_texto = f"Error de socket / Desconexión del target: {e}"
                crash_detected = True
                analisis = {"crash_signatures": [f"Socket Disconnect / Target Reset: {e}"], "backtraces": []}

            res = {
                "payload": nombre_file,
                "size_bytes": len(data),
                "transport": "TCP",
                "target": f"{host}:{port}",
                "crash_detected": crash_detected,
                "signatures": analisis.get("crash_signatures", []),
                "backtraces": analisis.get("backtraces", []),
                "raw_log_snippet": log_texto[:300],
            }
            self.results.append(res)
            self._imprimir_resumen(res)

        return self.results

    def _imprimir_resumen(self, res: Dict[str, Any]):
        if res["crash_detected"]:
            print(f"  [!] CRASH / PANIC DETECTADO para {res['payload']}!")
            for sig in res["signatures"]:
                print(f"      - Firma: {sig}")
        else:
            print(f"  [+] {res['payload']}: Procesado sin pánico de hardware.")

    def generar_reporte_json(self, output_path: str = "reporte_fuzzing_esp32s3.json"):
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        print(f"\n[+] Reporte guardado en: {output_path}")


if __name__ == "__main__":
    runner = ESP32S3TestRunner()
    if len(sys.argv) > 1 and sys.argv[1] == "--uart":
        puerto = sys.argv[2] if len(sys.argv) > 2 else "/dev/ttyUSB0"
        runner.probar_via_uart(port=puerto)
        runner.generar_reporte_json()
    elif len(sys.argv) > 1 and sys.argv[1] == "--tcp":
        host = sys.argv[2] if len(sys.argv) > 2 else "192.168.1.150"
        puerto_tcp = int(sys.argv[3]) if len(sys.argv) > 3 else 8888
        runner.probar_via_tcp(host=host, port=puerto_tcp)
        runner.generar_reporte_json()
    else:
        print("=== ESP32-S3 Automated Payload Runner & Panic Monitor ===")
        print("Uso:")
        print("  python esp32s3_test_runner.py --uart /dev/ttyUSB0")
        print("  python esp32s3_test_runner.py --tcp 192.168.1.150 8888")
