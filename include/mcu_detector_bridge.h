#ifndef MCU_DETECTOR_BRIDGE_H
#define MCU_DETECTOR_BRIDGE_H

#include <Arduino.h>

class MCU_Detector_Bridge {
public:
    static void initBeacon();
    static void handleSerialCommand(const String& cmd);
    static void emitIdentificationPacket();
};

#endif // MCU_DETECTOR_BRIDGE_H
