#!/usr/bin/env python3
"""
ESP32-S3 Test Builder
----------------------
Generador de payloads y binarios de prueba para auditar la resistencia de
firmware en microcontroladores ESP32-S3 (Xtensa LX7 dual-core).
"""

import os
import struct
import zlib

OUTPUT_DIR = "esp32s3_test_artifacts"


class ESP32S3TestBuilder:

    def __init__(self, output_dir=OUTPUT_DIR):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    def _guardar_bin(self, nombre: str, data: bytes):
        ruta = os.path.join(self.output_dir, nombre)
        with open(ruta, "wb") as f:
            f.write(data)
        print(f"[+] Generado: {ruta:<45} | Tamaño: {len(data)} bytes")

    def generar_payloads_protocolo(self):
        """Genera tramas binarias adaptadas a la arquitectura Xtensa LX7 (Little-Endian)."""
        payloads = {}

        # 1. Trama estándar alineada a 32 bits (4 bytes) para DMA / PSRAM (12 bytes)
        cuerpo_ok = struct.pack("<2sBBf", b"S3", 0x01, 4, 36.6)
        crc_ok = zlib.crc32(cuerpo_ok) & 0xFFFFFFFF
        payloads["01_qa_dma_aligned.bin"] = cuerpo_ok + struct.pack("<I", crc_ok)

        # 2. Trama desalineada (13 bytes) para probar acceso a memoria / punteros
        cuerpo_unaligned = struct.pack("<2sBB5s", b"S3", 0x02, 5, b"\x11\x22\x33\x44\x55")
        crc_unaligned = zlib.crc32(cuerpo_unaligned) & 0xFFFFFFFF
        payloads["02_fuzz_unaligned_mem.bin"] = cuerpo_unaligned + struct.pack("<I", crc_unaligned)

        # 3. Payload BLE 5 MTU Máximo (509 bytes)
        payloads["03_stress_ble5_mtu_max.bin"] = b"S3\x03\xfd" + os.urandom(505)

        # 4. Payload de desbordamiento de enteros (Length = 0xFFFF con payload vacío)
        payloads["04_fuzz_integer_overflow.bin"] = struct.pack("<2sBH", b"S3", 0x04, 0xFFFF)

        # 5. Inyección de cadenas sin terminador nulo (36 bytes)
        payloads["05_fuzz_no_null_terminator.bin"] = b"S3\x05\x20" + (b"A" * 32)

        for nombre, data in payloads.items():
            self._guardar_bin(nombre, data)

    def generar_binarios_flash_ota(self):
        """Genera binarios para auditar particiones SPIFFS/LittleFS, NVS y actualizaciones OTA."""
        # 1. Imagen OTA corrupta (Magic byte inválido, distinto de 0xE9)
        ota_bad_magic = b"\x00\x01\x02\x03" + os.urandom(4092)
        self._guardar_bin("ota_01_bad_magic_header.bin", ota_bad_magic)

        # 2. Imagen OTA con cabecera válida (0xE9) pero cuerpo corrupto
        ota_valid_magic_corrupt = b"\xe9\x04\x02\x20" + os.urandom(8188)
        self._guardar_bin("ota_02_corrupt_body.bin", ota_valid_magic_corrupt)

        # 3. Archivo de estrés para Flash SPI (64 KB patrón alterno 0xAA55)
        patron_flash = b"\xaa\x55" * 32768
        self._guardar_bin("flash_stress_64kb.bin", patron_flash)

        # 4. Archivo de configuración JSON corrupto (simula corte de energía)
        config_truncada = b'{"wifi_ssid":"Red_Lab","mqtt_host":"192.168.1.10","token":'
        self._guardar_bin("fs_corrupt_config.bin", config_truncada)


if __name__ == "__main__":
    builder = ESP32S3TestBuilder()
    print("=== Generando Payloads de Protocolo (RAM / UART / BLE / MQTT) ===")
    builder.generar_payloads_protocolo()
    print("\n=== Generando Binarios de Partición / OTA / Flash ===")
    builder.generar_binarios_flash_ota()
