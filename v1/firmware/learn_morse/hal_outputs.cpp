// Buzzer, NeoPixels and OLED.
#include "hal.h"
#include "pins_presets.h"
#include <Wire.h>
#include <Adafruit_NeoPixel.h>

// ---------------------------------------------------------------- buzzer: square wave from the LEDC
static uint16_t toneHz = 0;

void buzzer::begin() {
  ledcAttach(PIN_BUZZER, 1000, 10);
  ledcWriteTone(PIN_BUZZER, 0);
}

void buzzer::tone(uint16_t hz) {
  if (hz == toneHz) return;
  toneHz = hz;
  ledcWriteTone(PIN_BUZZER, hz);                       // 0 = output held low, Q1 off
}

uint16_t buzzer::current() { return toneHz; }

// ---------------------------------------------------------------- NeoPixels
static Adafruit_NeoPixel strip(NEOPIXEL_COUNT, PIN_NEOPIXEL, NEO_GRB + NEO_KHZ800);
static bool dirty = true;

void neo::begin() {
  strip.begin();
  strip.clear();
  strip.show();
}

void neo::set(uint8_t i, uint8_t r, uint8_t g, uint8_t b) {
  if (i >= NEOPIXEL_COUNT) return;
  uint32_t c = strip.Color(r, g, b);
  if (strip.getPixelColor(i) != c) { strip.setPixelColor(i, c); dirty = true; }
}

void neo::all(uint8_t r, uint8_t g, uint8_t b) {
  for (uint8_t i = 0; i < NEOPIXEL_COUNT; i++) set(i, r, g, b);
}

void neo::show() {
  if (!dirty) return;
  strip.show();
  dirty = false;
}

// ---------------------------------------------------------------- OLED
static const uint8_t OLED_ADDR = 0x3C;
static U8G2_SSD1306_128X64_NONAME_F_HW_I2C u8g2(U8G2_R0, U8X8_PIN_NONE, PIN_SCL, PIN_SDA);
static bool present = false;

bool oled::begin() {
  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.beginTransmission(OLED_ADDR);
  present = Wire.endTransmission() == 0;
  if (!present) return false;
  u8g2.setI2CAddress(OLED_ADDR << 1);
  u8g2.setBusClock(400000);
  u8g2.begin();
  return true;
}

U8G2 &oled::gfx() { return u8g2; }

void oled::send() {
  if (present) u8g2.sendBuffer();
}
