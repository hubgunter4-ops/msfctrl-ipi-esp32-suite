#include "nrf24_esb_driver.h"

NRF24_ESB_Driver::NRF24_ESB_Driver(uint8_t ce, uint8_t csn, uint8_t sck, uint8_t miso, uint8_t mosi)
    : ce_pin(ce), csn_pin(csn), sck_pin(sck), miso_pin(miso), mosi_pin(mosi),
      current_channel(76), is_initialized(false), passive_mode(true), custom_spi(nullptr), radio(nullptr) {
    address[0] = 'E';
    address[1] = 'S';
    address[2] = 'B';
    address[3] = '0';
    address[4] = '1';
}

NRF24_ESB_Driver::~NRF24_ESB_Driver() {
    if (radio) {
        delete radio;
        radio = nullptr;
    }
    if (custom_spi) {
        delete custom_spi;
        custom_spi = nullptr;
    }
}

bool NRF24_ESB_Driver::begin(uint8_t channel, bool passive) {
    current_channel = channel;
    passive_mode = passive;

    if (custom_spi) delete custom_spi;
    custom_spi = new SPIClass(HSPI);
    custom_spi->begin(sck_pin, miso_pin, mosi_pin, csn_pin);

    if (radio) delete radio;
    radio = new RF24(ce_pin, csn_pin, 10000000); // 10MHz SPI

    if (!radio->begin(custom_spi)) {
        Serial.printf("[nRF24 ERROR] Comunicación SPI fallida con nRF24L01 (SCK:%d MISO:%d MOSI:%d CSN:%d CE:%d)\n",
                      sck_pin, miso_pin, mosi_pin, csn_pin, ce_pin);
        is_initialized = false;
        return false;
    }

    radio->setChannel(current_channel);
    radio->setPALevel(RF24_PA_LOW);
    radio->setDataRate(RF24_1MBPS);
    radio->setCRCLength(RF24_CRC_16);
    radio->setAutoAck(true);
    radio->enableDynamicPayloads();

    radio->openWritingPipe(address);
    radio->openReadingPipe(1, address);

    if (passive_mode) {
        radio->startListening();
        Serial.printf("[nRF24] Inicializado en Modo Pasivo (Escucha) | CE:%d CSN:%d SCK:%d MISO:%d MOSI:%d Canal:%d\n",
                      ce_pin, csn_pin, sck_pin, miso_pin, mosi_pin, current_channel);
    } else {
        radio->stopListening();
        Serial.printf("[nRF24] Inicializado en Modo Activo (TX) | CE:%d CSN:%d SCK:%d MISO:%d MOSI:%d Canal:%d\n",
                      ce_pin, csn_pin, sck_pin, miso_pin, mosi_pin, current_channel);
    }

    is_initialized = true;
    return true;
}

bool NRF24_ESB_Driver::isConnected() {
    if (!radio || !is_initialized) return false;
    return radio->isChipConnected();
}

void NRF24_ESB_Driver::setChannel(uint8_t channel) {
    current_channel = channel;
    if (radio && is_initialized) {
        radio->setChannel(current_channel);
    }
}

bool NRF24_ESB_Driver::transmitPacket(uint8_t cmd, const uint8_t* payload, uint8_t len) {
    if (!is_initialized || !radio) return false;

    ESB_Packet pkt;
    pkt.seq_num = (uint8_t)(millis() & 0xFF);
    pkt.command_id = cmd;
    pkt.payload_length = (len > 29) ? 29 : len;
    memset(pkt.data, 0, 29);
    if (payload && len > 0) {
        memcpy(pkt.data, payload, pkt.payload_length);
    }

    radio->stopListening();
    bool ok = radio->write(&pkt, sizeof(ESB_Packet));
    if (passive_mode) {
        radio->startListening();
    }
    return ok;
}

bool NRF24_ESB_Driver::isAvailable() {
    if (!is_initialized || !radio) return false;
    return radio->available();
}

bool NRF24_ESB_Driver::receivePacket(ESB_Packet& packet) {
    if (!is_initialized || !radio) return false;
    if (!radio->available()) return false;

    uint8_t len = radio->getDynamicPayloadSize();
    if (len < 1) return false;

    radio->read(&packet, sizeof(ESB_Packet));
    return true;
}

void NRF24_ESB_Driver::startListening() {
    if (radio && is_initialized) {
        radio->startListening();
    }
}

void NRF24_ESB_Driver::stopListening() {
    if (radio && is_initialized) {
        radio->stopListening();
    }
}
