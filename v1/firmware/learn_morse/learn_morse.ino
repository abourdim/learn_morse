// Learn Morse - firmware for the ESP32-C3 SuperMini board.
// One sketch, several firmwares: the build picks one with -DAPP_... (platformio.ini / launch.sh).
//   APP_SELFTEST     check a freshly soldered board (milestone 1)
//   APP_LEARN_MORSE  the Morse trainer, port of the simulator (next)
//   APP_BLE          the BLE link of docs/ble_protocol.md (after)
// The Arduino IDE passes none of these flags: it builds the self-test.
#include "hal.h"
#include "version.h"

#if !defined(APP_SELFTEST) && !defined(APP_LEARN_MORSE) && !defined(APP_BLE)
#define APP_SELFTEST
#endif

#if defined(APP_SELFTEST)
#include "selftest.h"
namespace app = selftest;
#else
#error "This firmware is not written yet: build APP_SELFTEST"
#endif

void setup() {
  Serial.begin(115200);                // USB-C of the SuperMini
  leds::begin();
  buzzer::begin();
  neo::begin();
  keys::begin();
  knobs::begin();
  bool oledOk = oled::begin();
  app::begin(oledOk);
}

void loop() {
  uint32_t now = millis();
  keys::poll(now);
  knobs::poll(now);
  app::loop(now);
  delay(1);
}
