#include "mcu_detector_bridge.h"

void MCU_Detector_Bridge::initBeacon() {
#if defined(TARGET_ESP32_S3)
    Serial.println("[MCU-BRIDGE] Target Identificado: ESP32-S3 (Xtensa LX7 - Native USB)");
#elif defined(TARGET_ESP32_NODEMCU)
    Serial.println("[MCU-BRIDGE] Target Identificado: ESP32 NodeMCU-32S (Xtensa LX6 - CP2102 UART)");
#else
    Serial.println("[MCU-BRIDGE] Target Identificado: Genérico ESP32");
#endif
}

void MCU_Detector_Bridge::emitIdentificationPacket() {
    String mcu_type = "UNKNOWN";
#if defined(TARGET_ESP32_S3)
    mcu_type = "ESP32-S3-NativeUSB";
#elif defined(TARGET_ESP32_NODEMCU)
    mcu_type = "ESP32-NodeMCU-UART";
#endif

    uint64_t chip_id = ESP.getEfuseMac();
    Serial.printf("{\"status\":\"device_info\", \"mcu\":\"%s\", \"mac\":\"%04X%08X\", \"sdk\":\"%s\", \"freq_mhz\":%d}\n",
                  mcu_type.c_str(),
                  (uint16_t)(chip_id >> 32), (uint32_t)chip_id,
                  ESP.getSdkVersion(),
                  ESP.getCpuFreqMHz());
}

void MCU_Detector_Bridge::handleSerialCommand(const String& cmd) {
    if (cmd == "IDENTIFY") {
        emitIdentificationPacket();
    } else if (cmd == "SCAN_ENV") {
        Serial.println("{\"status\":\"scan_start\", \"msg\":\"Scanning 2.4GHz nRF24 and mDNS/SSDP Beacons\"}");
    }
}
