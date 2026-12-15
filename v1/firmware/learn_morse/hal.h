// Hardware layer: the board's parts, with no Morse logic.
// Same split as the simulator (HW = this file, FW = the Morse engine, later).
#pragma once
#include <Arduino.h>
#include <U8g2lib.h>

// ---------------------------------------------------------------- keys (one ADC, resistor ladder)
// ids match the simulator's TAP order and the BLE protocol: P1..P8 = 0..7, DOT = 8, DASH = 9
enum : uint8_t { KEY_P1 = 0, KEY_P8 = 7, KEY_DOT = 8, KEY_DASH = 9, KEY_COUNT = 10,
                 KEY_DOT_DASH = 10, // DOT and DASH held together (squeeze); edges report it as two keys
                 KEY_BAD = 0xFE,    // voltage between two levels (other key pairs, bad contact)
                 KEY_NONE = 0xFF };

struct KeyEdge {
  uint8_t key;        // 0..9
  bool down;
  uint32_t t;         // millis() of the read that confirmed it
};

namespace keys {
  void begin();
  void poll(uint32_t now);         // call often; reads the ADC every 5 ms
  uint8_t current();               // debounced key, KEY_DOT_DASH, KEY_NONE or KEY_BAD
  bool held(uint8_t key);          // key 0..9 down now (DOT and DASH both true while squeezed)
  uint16_t millivolts();           // last raw reading
  bool nextEdge(KeyEdge &e);       // press / release events, oldest first
  const char *name(uint8_t key);   // "GO" .. "SOS", "DOT", "DASH", "DOT+DASH", "-", "?"
}

// ---------------------------------------------------------------- knobs
namespace knobs {
  void begin();
  void poll(uint32_t now);
  float menu();                    // left knob RV2 (GPIO4), 0..1
  float value();                   // right knob RV1 (GPIO3), 0..1
}

// ---------------------------------------------------------------- 27-LED tree (charlieplexed on 6 lines)
// LED index: 0..25 = A..Z, 26 = START (same order as LED_PAIR in pins_presets.h)
namespace leds {
  void begin();
  void set(uint32_t mask);         // bit n = LED n lit
  uint32_t get();
  void brightness(uint8_t level);  // 1..4, as the LUMIERE setting
}

// ---------------------------------------------------------------- buzzer (passive, through Q1)
namespace buzzer {
  void begin();
  void tone(uint16_t hz);          // 0 = silence
  uint16_t current();
}

// ---------------------------------------------------------------- NeoPixels (6 x WS2812, GRB)
namespace neo {
  void begin();
  void set(uint8_t i, uint8_t r, uint8_t g, uint8_t b);   // 0..2 top ring, 3..5 bottom side
  void all(uint8_t r, uint8_t g, uint8_t b);
  void show();                     // sends only if something changed
}

// ---------------------------------------------------------------- OLED 128x64 SSD1306 (I2C)
namespace oled {
  bool begin();                    // false if the screen does not answer
  U8G2 &gfx();                     // draw into the buffer, then oled::send()
  void send();
}
