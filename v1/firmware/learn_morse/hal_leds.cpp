// 27-LED Morse tree, charlieplexed on 6 lines (CP0..CP5).
// A timer interrupt lights one LED at a time: anode line HIGH, cathode line LOW, the 4 others floating.
// Slot = 4 ticks of 125 us; brightness 1..4 = how many of the 4 ticks the LED stays on.
#include "hal.h"
#include "pins_presets.h"
#include "soc/gpio_reg.h"

static const uint32_t TICK_US = 125;                   // 8 kHz -> 27 LEDs all lit still refresh at 74 Hz
static DRAM_ATTR uint32_t lineBit[6];
static DRAM_ATTR uint32_t allLines = 0;
static DRAM_ATTR uint8_t anode[27], cathode[27];
static volatile uint32_t litMask = 0;
static volatile uint8_t level = 4;
static uint8_t cur = 26, sub = 0;
static hw_timer_t *timer = nullptr;

static void IRAM_ATTR onTick() {
  if (sub == 0) {
    REG_WRITE(GPIO_ENABLE_W1TC_REG, allLines);         // every line floats
    uint32_t m = litMask;
    if (m) {
      for (uint8_t k = 0; k < 27; k++) {               // next lit LED after the current one
        cur = cur >= 26 ? 0 : cur + 1;
        if (m >> cur & 1) break;
      }
      uint32_t a = lineBit[anode[cur]], c = lineBit[cathode[cur]];
      REG_WRITE(GPIO_OUT_W1TS_REG, a);
      REG_WRITE(GPIO_OUT_W1TC_REG, c);
      REG_WRITE(GPIO_ENABLE_W1TS_REG, a | c);
    }
  } else if (sub == level) {
    REG_WRITE(GPIO_ENABLE_W1TC_REG, allLines);         // dimmed: off for the rest of the slot
  }
  sub = (sub + 1) & 3;
}

void leds::begin() {
  for (uint8_t i = 0; i < 6; i++) {
    pinMode(CP_PINS[i], OUTPUT);                       // also takes GPIO20/21 away from UART0
    digitalWrite(CP_PINS[i], LOW);
    lineBit[i] = 1UL << CP_PINS[i];
    allLines |= lineBit[i];
  }
  REG_WRITE(GPIO_ENABLE_W1TC_REG, allLines);
  for (uint8_t n = 0; n < 27; n++) { anode[n] = LED_PAIR[n][0]; cathode[n] = LED_PAIR[n][1]; }
  timer = timerBegin(1000000);                         // 1 MHz timer clock
  timerAttachInterrupt(timer, &onTick);
  timerAlarm(timer, TICK_US, true, 0);
}

void leds::set(uint32_t mask) { litMask = mask & ((1UL << 27) - 1); }
uint32_t leds::get() { return litMask; }
void leds::brightness(uint8_t l) { level = constrain(l, 1, 4); }
