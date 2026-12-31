#ifndef NRF24_ESB_DRIVER_H
#define NRF24_ESB_DRIVER_H

#include <Arduino.h>
#include <SPI.h>
#include <RF24.h>

// Estrutura de paquete Enhanced ShockBurst (ESB)
struct __attribute__((packed)) ESB_Packet {
    uint8_t seq_num;
    uint8_t payload_length;
    uint8_t command_id;
    uint8_t data[29];
};

class NRF24_ESB_Driver {
private:
    uint8_t ce_pin;
    uint8_t csn_pin;
    uint8_t sck_pin;
    uint8_t miso_pin;
    uint8_t mosi_pin;
    uint8_t current_channel;
    bool is_initialized;
    bool passive_mode;
    SPIClass* custom_spi;
    RF24* radio;
    uint8_t address[5];

public:
    NRF24_ESB_Driver(uint8_t ce, uint8_t csn, uint8_t sck, uint8_t miso, uint8_t mosi);
    ~NRF24_ESB_Driver();
    bool begin(uint8_t channel = 76, bool passive = true);
    void setChannel(uint8_t channel);
    bool transmitPacket(uint8_t cmd, const uint8_t* payload, uint8_t len);
    bool receivePacket(ESB_Packet& packet);
    void startListening();
    void stopListening();
    bool isAvailable();
    bool isConnected();
    void setPassiveMode(bool enable) { passive_mode = enable; }
    bool isPassive() const { return passive_mode; }
};

#endif // NRF24_ESB_DRIVER_H
