// Keys (resistor ladder on one ADC) and the two knobs.
#include "hal.h"
#include "pins_presets.h"

// ---------------------------------------------------------------- keys
// Levels and rules are the simulator's (index.html, decode() and fwTick()):
// nearest level within 60 mV, above 2450 mV = no key, three equal reads 5 ms apart = stable.
// DOT and DASH held together have a level of their own; every other pair is rejected.
static const uint16_t TOL_MV = 60, NONE_MV = 2450, READ_MS = 5;
static const uint8_t LEVEL_COUNT = KEY_DOT_DASH + 1;
static uint16_t levelMv[LEVEL_COUNT];

static uint32_t lastRead = 0;
static uint16_t lastMv = 0;
static uint8_t raw = KEY_NONE, rawN = 0, stable = KEY_NONE;

static KeyEdge ring[16];
static uint8_t head = 0, tail = 0;
static void push(uint8_t key, bool down, uint32_t t) {
  uint8_t next = (head + 1) % 16;
  if (next == tail) tail = (tail + 1) % 16;            // full: drop the oldest
  ring[head] = {key, down, t};
  head = next;
}

static uint16_t heldMask(uint8_t k) {     // decoded level -> keys held, bit n = key n
  if (k < KEY_COUNT) return 1u << k;
  if (k == KEY_DOT_DASH) return (1u << KEY_DOT) | (1u << KEY_DASH);
  return 0;                                    // KEY_NONE, KEY_BAD
}

static uint8_t decode(uint16_t mv) {
  if (mv > NONE_MV) return KEY_NONE;
  uint8_t best = 0;
  for (uint8_t i = 1; i < LEVEL_COUNT; i++)
    if (abs((int)levelMv[i] - (int)mv) < abs((int)levelMv[best] - (int)mv)) best = i;
  return abs((int)levelMv[best] - (int)mv) <= TOL_MV ? best : KEY_BAD;
}

void keys::begin() {
  for (uint8_t i = 0; i < 8; i++) levelMv[i] = PRESET_MV[i];
  levelMv[KEY_DOT] = DOT_MV;
  levelMv[KEY_DASH] = DASH_MV;
  levelMv[KEY_DOT_DASH] = DOT_DASH_MV;
  analogReadResolution(12);
  analogSetPinAttenuation(PIN_KEYS_ADC, ADC_11db);     // 0..~2.5 V on the C3
}

void keys::poll(uint32_t now) {
  if (now - lastRead < READ_MS) return;
  lastRead = now;
  lastMv = analogReadMilliVolts(PIN_KEYS_ADC);
  uint8_t k = decode(lastMv);
  if (k == raw) { if (rawN < 255) rawN++; } else { raw = k; rawN = 0; }
  if (rawN >= 2 && k != stable) {
    // compare the sets of keys held: releases first, then presses
    uint16_t was = heldMask(stable), is = heldMask(k);
    for (uint8_t i = 0; i < KEY_COUNT; i++)
      if ((was & ~is) >> i & 1) push(i, false, now);
    for (uint8_t i = 0; i < KEY_COUNT; i++)
      if ((is & ~was) >> i & 1) push(i, true, now);
    stable = k;
  }
}

uint8_t keys::current() { return stable; }
bool keys::held(uint8_t key) { return key < KEY_COUNT && (heldMask(stable) >> key & 1); }
uint16_t keys::millivolts() { return lastMv; }

bool keys::nextEdge(KeyEdge &e) {
  if (tail == head) return false;
  e = ring[tail];
  tail = (tail + 1) % 16;
  return true;
}

const char *keys::name(uint8_t key) {
  if (key < 8) return PRESETS[key];
  if (key == KEY_DOT) return "DOT";
  if (key == KEY_DASH) return "DASH";
  if (key == KEY_DOT_DASH) return "DOT+DASH";
  return key == KEY_NONE ? "-" : "?";
}

// ---------------------------------------------------------------- knobs
// 10k pot under a 3.3k resistor: the wiper tops out at 3300 * 10k / 13.3k = 2481 mV.
static const float KNOB_MAX_MV = 3300.0f * 10000.0f / 13300.0f;
static const uint16_t KNOB_MS = 20;
static uint32_t knobRead = 0;
static float pot[2] = {0, 0};                          // [0] VALUE (GPIO3), [1] MENU (GPIO4)
static bool primed = false;

void knobs::begin() {
  analogSetPinAttenuation(PIN_POT1, ADC_11db);
  analogSetPinAttenuation(PIN_POT2, ADC_11db);
}

void knobs::poll(uint32_t now) {
  if (primed && now - knobRead < KNOB_MS) return;
  knobRead = now;
  const uint8_t pins[2] = {PIN_POT1, PIN_POT2};
  for (uint8_t i = 0; i < 2; i++) {
    float v = constrain(analogReadMilliVolts(pins[i]) / KNOB_MAX_MV, 0.0f, 1.0f);
    pot[i] = primed ? pot[i] + 0.3f * (v - pot[i]) : v;   // light smoothing
  }
  primed = true;
}

float knobs::menu() { return pot[1]; }
float knobs::value() { return pot[0]; }
