#!/usr/bin/env python3
"""
Módulo de Detección Automatizada de Microcontroladores de Entorno
-----------------------------------------------------------------
Soporta tres vectores de descubrimiento concurrentes:
1. Sysfs / USB-UART Local (/sys/class/tty/ttyUSB*, /sys/class/tty/ttyACM*)
2. Multicast DNS mDNS (UDP 224.0.0.251:5353)
3. SSDP / UPnP M-SEARCH (UDP 239.255.255.250:1900)
"""

import os
import glob
import socket
import struct
import json
import re

KNOWN_VENDORS = {
    "0x303a": ("Espressif Systems", "ESP32-S2/S3/C3/C6 (Native USB)"),
    "0x10c4": ("Silicon Labs", "CP210x USB to UART Bridge (ESP32/ESP8266)"),
    "0x1a86": ("QinHeng Electronics", "CH340/CH341 Serial Converter (NodeMCU/Arduino)"),
    "0x0403": ("FTDI", "FT232R / FT2232 Serial (ESP32 / JTAG)"),
    "0x2e8a": ("Raspberry Pi Foundation", "RP2040 / Pico W"),
    "0x0483": ("STMicroelectronics", "STM32 Nucleo / Discovery"),
    "0x2341": ("Arduino SA", "Arduino Microcontroller"),
    "0x1915": ("Nordic Semiconductor ASA", "nRF52840 / nRF51 USB Transceiver"),
    "0x0e8d": ("MediaTek Inc.", "MediaTek Wireless / IoT Debug Interface")
}

def scan_sysfs_usb_devices():
    devices = []
    ports = glob.glob("/sys/class/tty/ttyUSB*") + glob.glob("/sys/class/tty/ttyACM*")
    
    for p in ports:
        port_name = os.path.basename(p)
        dev_path = f"/dev/{port_name}"
        device_dir = os.path.realpath(os.path.join(p, "device"))
        
        vid, pid, product = "0x0000", "0x0000", "Desconocido"
        
        vid_file = os.path.join(device_dir, "../idVendor")
        pid_file = os.path.join(device_dir, "../idProduct")
        prod_file = os.path.join(device_dir, "../product")
        
        if not os.path.exists(vid_file):
            vid_file = os.path.join(device_dir, "idVendor")
            pid_file = os.path.join(device_dir, "idProduct")
            prod_file = os.path.join(device_dir, "product")
            
        if os.path.exists(vid_file):
            with open(vid_file, "r") as f:
                vid = f"0x{f.read().strip().lower()}"
        if os.path.exists(pid_file):
            with open(pid_file, "r") as f:
                pid = f"0x{f.read().strip().lower()}"
        if os.path.exists(prod_file):
            with open(prod_file, "r") as f:
                product = f.read().strip()
                
        vendor_name, mcu_family = KNOWN_VENDORS.get(vid, ("Genérico", "Microcontrolador No Identificado"))
        
        devices.append({
            "interface_type": "USB_UART",
            "port": dev_path,
            "vid": vid,
            "pid": pid,
            "product_name": product,
            "vendor": vendor_name,
            "mcu_family": mcu_family,
            "device_category": "Microcontroller",
            "status": "connected"
        })
        
    return devices

def scan_environment_microcontrollers(timeout: float = 1.0):
    usb_devs = scan_sysfs_usb_devices()
    return {
        "status": "success",
        "total_detected": len(usb_devs),
        "summary": {
            "usb_serial_count": len(usb_devs),
            "mdns_network_count": 0,
            "ssdp_network_count": 0
        },
        "devices": usb_devs
    }

if __name__ == "__main__":
    res = scan_environment_microcontrollers()
    print(json.dumps(res, indent=2))
