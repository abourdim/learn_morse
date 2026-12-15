#include "selftest.h"
#include "hal.h"
#include "pins_presets.h"
#include "esp_mac.h"
#include "version.h"

static const char *LED_NAME[27] = {"A","B","C","D","E","F","G","H","I","J","K","L","M",
                                   "N","O","P","Q","R","S","T","U","V","W","X","Y","Z","START"};
// one colour per word key (GO, BACK, LEFT, RIGHT, STOP, FAST, SLOW, SOS)
static const uint8_t KEY_RGB[8][3] = {{0,255,40},{255,120,0},{0,120,255},{160,0,255},
                                      {255,20,10},{255,255,0},{0,255,255},{255,255,255}};

static bool haveOled = false;
static char boardId[5] = "????";
static uint32_t t0 = 0, stepAt = 0, manualUntil = 0, flashUntil = 0, drawAt = 0;
static uint8_t autoLed = 26, shownLed = 26, light = 4;
static uint16_t toneHz = 700;
static float lastValue = -1;
static uint8_t flashRgb[3] = {0, 0, 0};
static uint32_t presses = 0;

static void hsv(float h, float v, uint8_t &r, uint8_t &g, uint8_t &b) {   // same formula as the simulator
  auto f = [&](float n) { float k = fmodf(n + h / 60.0f, 6.0f); return (uint8_t)(255 * v * (1 - fmaxf(0, fminf(fminf(k, 4 - k), 1)))); };
  r = f(5); g = f(3); b = f(1);
}

void selftest::begin(bool oledOk) {
  haveOled = oledOk;
  uint8_t mac[6];
  esp_read_mac(mac, ESP_MAC_BT);                       // the BLE code shown later as LearnMorse-XXXX
  snprintf(boardId, sizeof boardId, "%02X%02X", mac[4], mac[5]);
  t0 = millis();
  Serial.printf("Learn Morse self-test v%s (%s), board %s, OLED %s\n", FW_VERSION, FW_COMMIT, boardId, oledOk ? "ok" : "NOT FOUND (check SDA GPIO8 / SCL GPIO9)");
}

static void draw(uint32_t now) {
  U8G2 &g = oled::gfx();
  g.clearBuffer();
  if (now - t0 < 1300) {                               // splash
    g.setFont(u8g2_font_pressstart2p_8f);
    g.drawStr(20, 20, "LEARN MORSE");
    g.drawStr(28, 36, "SELF TEST");
    g.setFont(u8g2_font_6x10_tf);
    char s[24]; snprintf(s, sizeof s, "board %s", boardId);
    g.drawStr(64 - g.getStrWidth(s) / 2, 50, s);
    snprintf(s, sizeof s, "v%s %s", FW_VERSION, FW_COMMIT);
    g.drawStr(64 - g.getStrWidth(s) / 2, 62, s);
    oled::send();
    return;
  }
  char s[32];
  g.setFont(u8g2_font_pressstart2p_8f);
  g.drawStr(0, 8, "SELF TEST");
  g.setFont(u8g2_font_6x10_tf);
  g.drawStr(128 - g.getStrWidth(boardId), 8, boardId);
  g.drawHLine(0, 11, 128);
  uint8_t k = keys::current();
  snprintf(s, sizeof s, "KEY  %4umV %s", keys::millivolts(), k == KEY_BAD ? "rejected" : keys::name(k));
  g.drawStr(0, 23, s);
  snprintf(s, sizeof s, "MENU  %3d%%  light %u", (int)roundf(knobs::menu() * 100), light);
  g.drawStr(0, 34, s);
  snprintf(s, sizeof s, "VALUE %3d%%  %u Hz", (int)roundf(knobs::value() * 100), toneHz);
  g.drawStr(0, 45, s);
  snprintf(s, sizeof s, "LED  %-5s %s", LED_NAME[shownLed], now < manualUntil ? "by hand" : "auto");
  g.drawStr(0, 56, s);
  snprintf(s, sizeof s, "%lu", (unsigned long)presses);
  g.drawStr(128 - g.getStrWidth(s), 56, s);
  if (buzzer::current()) g.drawBox(122, 14, 6, 10);   // buzzer on
  oled::send();
}

void selftest::loop(uint32_t now) {
  // knobs: MENU = tree brightness, VALUE = tone, and picks an LED when it moves
  light = 1 + min(3, (int)(knobs::menu() * 4));
  leds::brightness(light);
  float v = knobs::value();
  toneHz = (uint16_t)(roundf((400 + v * 800) / 50) * 50);
  if (lastValue >= 0 && fabsf(v - lastValue) > 0.015f) manualUntil = now + 3000;
  if (lastValue < 0 || fabsf(v - lastValue) > 0.015f) lastValue = v;

  // keys
  KeyEdge e;
  while (keys::nextEdge(e)) {
    Serial.printf("%8lu ms  %-5s %s  %u mV\n", (unsigned long)e.t, keys::name(e.key), e.down ? "down" : "up", keys::millivolts());
    if (!e.down) continue;
    presses++;
    if (e.key < 8) {
      memcpy(flashRgb, KEY_RGB[e.key], 3);
      flashUntil = now + 600;
    }
  }
  uint8_t k = keys::current();
  buzzer::tone(keys::held(KEY_DOT) || keys::held(KEY_DASH) ? toneHz : k < 8 ? 880 : 0);

  // tree: one LED at a time
  if (now >= stepAt) { autoLed = (autoLed + 1) % 27; stepAt = now + 250; }
  shownLed = now < manualUntil ? (uint8_t)roundf(v * 26) : autoLed;
  leds::set(1UL << shownLed);

  // NeoPixels: key colour, else a slow dim rainbow
  if (now < flashUntil) neo::all(flashRgb[0], flashRgb[1], flashRgb[2]);
  else for (uint8_t i = 0; i < NEOPIXEL_COUNT; i++) {
    uint8_t r, g, b; hsv(fmodf(now / 20.0f + i * 60, 360), 0.15f, r, g, b);
    neo::set(i, r, g, b);
  }
  neo::show();

  if (haveOled && now >= drawAt) { drawAt = now + 50; draw(now); }
}
