// Self-test: checks every part of a freshly soldered board, with no Morse logic.
//   keys    the screen shows the voltage and the key it decodes; DOT / DASH beep at the VALUE tone,
//           the 8 word keys beep at 880 Hz and flash the NeoPixels in their own colour
//   tree    the 27 LEDs light one after the other; turning VALUE picks one by hand for 3 s
//   knobs   MENU sets the tree brightness (1..4), VALUE the tone (400..1200 Hz, like the TON setting)
//   USB     every key press and release is printed on the serial monitor (115200)
#pragma once
#include <Arduino.h>

namespace selftest {
  void begin(bool oledOk);
  void loop(uint32_t now);
}
