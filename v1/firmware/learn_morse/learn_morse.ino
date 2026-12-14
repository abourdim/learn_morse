// Learn Morse - firmware for the ESP32-C3 SuperMini board.
// Milestone 1: hardware drivers (hal.h) and a self-test (selftest.h).
// Next: the Morse engine (port of the simulator) and the BLE link (docs/ble_protocol.md).
#include "hal.h"
#include "selftest.h"

void setup() {
  Serial.begin(115200);                // USB-C of the SuperMini
  leds::begin();
  buzzer::begin();
  neo::begin();
  keys::begin();
  knobs::begin();
  bool oledOk = oled::begin();
  selftest::begin(oledOk);
}

void loop() {
  uint32_t now = millis();
  keys::poll(now);
  knobs::poll(now);
  selftest::loop(now);
  delay(1);
}
