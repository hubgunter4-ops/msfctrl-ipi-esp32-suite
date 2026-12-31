#include <Arduino.h>
#include "nrf24_esb_driver.h"
#include "mcu_detector_bridge.h"

// Fallbacks de pines por si no se especifican en platformio.ini
#ifndef CONFIG_NRF24_CE_PIN
#define CONFIG_NRF24_CE_PIN 14
#endif
#ifndef CONFIG_NRF24_CSN_PIN
#define CONFIG_NRF24_CSN_PIN 10
#endif
#ifndef CONFIG_NRF24_SPI_SCK
#define CONFIG_NRF24_SPI_SCK 12
#endif
#ifndef CONFIG_NRF24_SPI_MISO
#define CONFIG_NRF24_SPI_MISO 13
#endif
#ifndef CONFIG_NRF24_SPI_MOSI
#define CONFIG_NRF24_SPI_MOSI 11
#endif

NRF24_ESB_Driver nrfDriver(
    CONFIG_NRF24_CE_PIN,
    CONFIG_NRF24_CSN_PIN,
    CONFIG_NRF24_SPI_SCK,
    CONFIG_NRF24_SPI_MISO,
    CONFIG_NRF24_SPI_MOSI
);

bool autoBeacon = false;
unsigned long lastBeaconTime = 0;

void setup() {
    Serial.begin(115200);
    delay(1000);

    Serial.println("\n=== Firmware Red Team: Suite nRF24/BLE ESP32 ===");
    MCU_Detector_Bridge::initBeacon();

    // Inicializar transceptor nRF24 en Modo Pasivo (Escucha por defecto)
    if (nrfDriver.begin(76, true)) {
        Serial.println("[nRF24] Transceptor ESB iniciado exitosamente en MODO PASIVO.");
    } else {
        Serial.println("[nRF24 WARNING] No se detectó chip nRF24 en bus SPI. Operando en modo solo Serial.");
    }
}

void loop() {
    // 1. Atender comandos del host por Serial (Python CLI / TUI)
    if (Serial.available()) {
        String cmd = Serial.readStringUntil('\n');
        cmd.trim();
        if (cmd.equals("beacon on")) {
            autoBeacon = true;
            Serial.println("[CONFIG] Baliza automatica ACTIVADA.");
        } else if (cmd.equals("beacon off")) {
            autoBeacon = false;
            Serial.println("[CONFIG] Baliza automatica DESACTIVADA.");
        } else if (cmd.equals("status")) {
            Serial.printf("[STATUS] Chip nRF24 Conectado: %s | Modo Pasivo: %s | Baliza: %s\n",
                          nrfDriver.isConnected() ? "SI" : "NO",
                          nrfDriver.isPassive() ? "SI" : "NO",
                          autoBeacon ? "SI" : "NO");
        } else if (cmd.length() > 0) {
            MCU_Detector_Bridge::handleSerialCommand(cmd);
        }
    }

    // 2. Escuchar y procesar paquetes recibidos por nRF24
    if (nrfDriver.isAvailable()) {
        ESB_Packet rxPacket;
        if (nrfDriver.receivePacket(rxPacket)) {
            Serial.printf("[nRF24 RX] Seq:%d Cmd:0x%02X Len:%d Data:",
                          rxPacket.seq_num, rxPacket.command_id, rxPacket.payload_length);
            for (uint8_t i = 0; i < rxPacket.payload_length; i++) {
                Serial.printf("%02X ", rxPacket.data[i]);
            }
            Serial.println();
        }
    }

    // 3. Baliza opcional (solo si se activa explícitamente con 'beacon on')
    if (autoBeacon && (millis() - lastBeaconTime > 5000)) {
        lastBeaconTime = millis();
        MCU_Detector_Bridge::emitIdentificationPacket();

        uint8_t beacon_data[12] = {'N', 'R', 'F', '_', 'B', 'E', 'A', 'C', 'O', 'N', '0', '1'};
        bool tx_ok = nrfDriver.transmitPacket(0x01, beacon_data, 12);
        Serial.printf("[nRF24 TX] Baliza enviada -> Estado ACK: %s\n", tx_ok ? "OK" : "NO_ACK");
    }

    delay(10);
}
