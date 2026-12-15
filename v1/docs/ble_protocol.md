# Learn Morse – BLE link between the simulator and the board

Protocol version **1** · status: **draft, nothing implemented yet**

This document fixes how the web simulator (`simulator/index.html`) and the real board
(ESP32-C3 SuperMini, firmware in `firmware/learn_morse/`) talk over Bluetooth Low Energy,
so both sides can be written against the same rules.

## 1. Goals

- One link, **two selectable modes**: the board runs the Morse logic, or the simulator does.
- Everything the board can show or sense is synchronised: the 10 keys, the 2 knobs, the
  27 LED tree, the OLED, the buzzer, the 6 NeoPixels and the settings.
- The board always works on its own. The link is an extra, never a requirement.
- Morse timing stays exact even though BLE adds 15–50 ms of irregular delay.
- Several boards in one room: each child finds their own board.

Not in version 1: firmware updates over BLE, battery level (the board has no voltage
divider for it), one board shared by several browsers.

## 2. Modes

| Mode | Morse logic runs on | Board sends | Simulator sends |
|---|---|---|---|
| **Standalone** (no link) | board | – | – |
| **B – Board leads** | board | its outputs (LEDs, OLED, NeoPixels, buzzer), settings, its physical keys and knobs | virtual key presses, setting changes |
| **S – Simulator leads** | simulator | its physical keys and knobs | outputs for the board to show |

The **leader** runs its Morse engine. The **follower** pauses its own engine and only drives
its hardware layer from what it receives. The simulator already separates the two layers
(`HW` = hardware layer, `FW` = firmware layer in `index.html`), and the firmware is built the
same way: drivers below, engine above.

### Choosing and changing the mode

- The simulator chooses: a **Connect board** button and a **Leader: Board / Simulator**
  switch, remembered in the browser. The board never changes the mode on its own, except
  for the two fallbacks below.
- When the mode changes, the new leader sends a full **snapshot** (§ 6). Settings carry over;
  the lesson in progress (code being keyed, quiz question, word being played) restarts.

### Leaving a mode

| Event | Result |
|---|---|
| Simulator sends `SET_ROLE` standalone, or disconnects | board goes Standalone at once |
| Nothing received for **2 s** (the simulator sends `PING` every 500 ms) | board goes Standalone and shows `BLE LOST` for 2 s |
| **SOS key (P8) held 3 s** on the board | board drops the link and goes Standalone (escape for a child) |
| Board switched off and on | starts Standalone; the simulator must reconnect |

Holding two keys together cannot be used as an escape: on the resistor ladder most pairs give a
voltage between two levels, which the key decoder rejects. The one pair it reads, DOT + DASH
(the 1.5k between their taps shorted, 2229 mV), arrives as two ordinary `KEY` events, DOT (8)
then DASH (9) or the other way round.

When the board returns to Standalone from mode S, its engine restarts with the last
`SETTINGS` it received.

## 3. Rules that keep both sides consistent

1. **Physical parts always win.**
   - While connected, the simulator's knobs follow the board's knobs and are read-only.
   - The simulator's power buttons are disabled and show the board's state.
2. **Knob conflicts don't happen.** The VALUE knob changes a setting only when it moves,
   which is how the simulator works today. So a setting changed from the simulator stays
   until someone turns the knob again. The MENU knob only chooses which setting is shown.
3. **One clock: the board's.** Every timestamp is the board's `millis()`. The simulator
   works out the offset from `PING`/`PONG` (§ 5).
4. **Outputs are played with a fixed delay.** Timestamped outputs (LEDs, tone, NeoPixels)
   are applied at `t + playout`, default **80 ms**. The receiver queues them, so the rhythm
   is exact and tone and LEDs stay together. An event that arrives late is applied at once.
5. **Instant beep on the board in mode S.** When a child presses DOT or DASH on the board,
   the board beeps at once with its own sidetone (it knows WPM and tone from `SETTINGS`).
   The simulator marks the matching `TONE` events as *keyer* (flag bit 0), and the board
   skips them, so the beep isn't heard twice. Without this, the beep would come
   100–150 ms after the press.
6. **Key timing uses the board's timestamps.** In mode S, the simulator times dot and dash
   lengths from the timestamps in `KEY`, not from when the messages arrive.

## 4. BLE transport

| Item | Value |
|---|---|
| Advertised name | `LearnMorse-XXXX`: `XXXX` is the last 2 bytes of the BLE MAC in hex. The board shows the same code on its OLED at start-up and in the menu |
| Service UUID | `4e0c0001-16ff-4952-a84c-af2a47afa50e` (advertised) |
| `RX` (simulator → board) | `4e0c0002-16ff-4952-a84c-af2a47afa50e`, Write Without Response and Write |
| `TX` (board → simulator) | `4e0c0003-16ff-4952-a84c-af2a47afa50e`, Notify |
| `INFO` | `4e0c0004-16ff-4952-a84c-af2a47afa50e`, Read: the `WELCOME` payload (§ 5), readable before subscribing |
| Security | No pairing and no bonding. The code on the OLED is how a child picks the right board |
| MTU | The board asks for 247. It reports the negotiated value in `WELCOME`; until then both sides assume 23 (20 bytes of data) |
| Connection interval | The board asks for 15 ms (7.5–30 ms is acceptable) |
| Firmware stack | Arduino-ESP32 with NimBLE-Arduino |

**Browsers (Web Bluetooth):**
- **Works:** Chrome and Edge on Windows, macOS, ChromeOS and Android, from the HTTPS
  GitHub Pages address.
- **Linux Chrome:** needs `chrome://flags/#enable-experimental-web-platform-features`.
- **Not supported:** Firefox and iOS Safari. On iPhone/iPad, the Bluefy browser works.
- **User gesture:** connecting always needs a click on **Connect board**.

**Wired fallback:** the same messages over the SuperMini's USB-C (native USB serial,
Web Serial API in Chrome), framed with COBS and a `0x00` delimiter. Useful for debugging
and where Bluetooth isn't available.

## 5. Messages

### Framing

All integers are little-endian. One BLE write or notification carries **one or more messages**:

```
message = len:u8  type:u8  payload[len-1]
```

`len` counts the bytes after itself. A receiver ignores message types it doesn't know
(forward compatibility) and drops a message whose length is wrong for its type.

Identifiers used below:

- **key**: 0–7 = P1–P8 (GO, BACK, LEFT, RIGHT, STOP, FAST, SLOW, SOS), 8 = DOT, 9 = DASH,
  the same order as `TAP` in the simulator.
- **led**: 0–25 = A–Z, 26 = START, the same order as `LED_PAIR` in `pins_presets.h`.
- **role**: 0 = Standalone, 1 = B (board leads), 2 = S (simulator leads).
- **t**: board time in ms (`u32`, wraps after 49 days).

### Control (0x0_)

| Type | Name | Direction | Payload | Notes |
|---|---|---|---|---|
| `0x01` | HELLO | sim → board | `proto:u8 role:u8 playout_ms:u8` | First message after subscribing. `role` is the mode asked for |
| `0x02` | WELCOME | board → sim | `proto:u8 fw_major:u8 fw_minor:u8 fw_patch:u8 board_id:u16 caps:u8 role:u8 mtu:u16 t:u32` | Reply to HELLO; also readable on `INFO`. `caps` bits: 0 OLED mirror, 1 local sidetone, 2 key voltage telemetry, 3 NeoPixel patterns |
| `0x03` | SET_ROLE | sim → board | `role:u8` | Change mode. The board answers with ROLE, then the new leader sends a snapshot |
| `0x04` | ROLE | board → sim | `role:u8 reason:u8` | Reasons: 0 asked, 1 link lost, 2 escape key, 3 refused |
| `0x05` | PING | sim → board | `token:u16` | Every 500 ms. Keeps the link alive |
| `0x06` | PONG | board → sim | `token:u16 t:u32` | The simulator works out offset = `t` − midpoint of send and receive |
| `0x07` | SNAPSHOT_REQ | sim → board | – | Ask the leader for a full snapshot |
| `0x08` | ERROR | both | `code:u8 ref_type:u8` | Codes: 1 protocol version, 2 bad length, 3 bad value, 4 not allowed in this mode |
| `0x09` | BYE | both | – | Clean disconnect; the board goes Standalone |

### Inputs (0x1_)

| Type | Name | Direction | Payload | Notes |
|---|---|---|---|---|
| `0x10` | KEY | board → sim (both modes); sim → board (mode B) | `key:u8 down:u8 t:u32` | From the board: a debounced edge, timed by the board. From the simulator: a virtual press, which the board treats like a physical one |
| `0x11` | KNOBS | board → sim | `menu:u16 value:u16` | 0–1000. `menu` = left knob RV2 (GPIO4), `value` = right knob RV1 (GPIO3). Sent when one moves by more than 1.5 %, at most every 50 ms |
| `0x12` | KEYS_MV | board → sim | `mv:u16 seen:u8` | Voltage on the key input (GPIO0) for the teaching panel. `seen` = key id, `10` DOT and DASH together, `0xFE` rejected level, `0xFF` none. Only when it changes, at most every 100 ms |

### State (0x2_)

| Type | Name | Direction | Payload | Notes |
|---|---|---|---|---|
| `0x20` | SETTINGS | leader → follower | `mode:u8 wpm:u8 tone_hz:u16 light:u8 neo:u8` | `mode` 0 learn, 1 quiz · `wpm` 5–25 · `tone_hz` 400–1200 in steps of 50 · `light` 1–4 (LED tree brightness) · `neo` 0 colour, 1 blue, 2 off. Sent on every change |
| `0x21` | SETTINGS_REQ | sim → board (mode B) | same fields as SETTINGS | Ask the board to change settings. `0xFF` / `0xFFFF` = leave unchanged. The board replies with SETTINGS |

### Outputs (0x3_), leader → follower

| Type | Name | Payload | Notes |
|---|---|---|---|
| `0x30` | LEDS | `t:u32 mask:u32` | Bit *n* = LED *n* lit (27 bits used). The follower does the charlieplex scan itself, at brightness `light` |
| `0x31` | NEO_PATTERN | `t:u32 pattern:u8 r:u8 g:u8 b:u8 ms:u16` | Pattern 0 rainbow breathing, 1 blue breathing, 2 off, 3 solid colour for `ms` and then back to the idle pattern. Both sides draw the patterns themselves, so nothing is streamed |
| `0x32` | NEO_RAW | `t:u32 rgb[6×3]` | Exact colours for 0–5 (0–2 top ring, 3–5 bottom side). For anything the patterns can't show |
| `0x33` | TONE | `t:u32 hz:u16 flags:u8` | `hz` 0 = silence. Flag bit 0 = keyer element (§ 3.5) |
| `0x34` | OLED_RUN | `page:u8 col:u8 n:u8 data[n]` | SSD1306 format: page 0–7 is an 8-pixel band, one byte = 8 vertical pixels, LSB at the top. Only the columns that changed since the last frame |
| `0x35` | OLED_FRAME | `frame:u8` | End of a frame: the follower shows everything received since the previous OLED_FRAME at once (no tearing). At most 20 frames/s |

In mode B, the simulator plays `TONE` only if **Echo sound** is switched on (off by default:
the board's buzzer is the sound).

## 6. Connecting and the snapshot

```
sim                                   board
 |-- connect, subscribe TX ----------->|
 |-- HELLO proto=1 role=S/B ---------->|
 |<-------------- WELCOME (mtu, caps) -|
 |<------------------------- ROLE -----|
 |    [snapshot from the leader]       |
 |-- PING every 500 ms --------------->|
 |<------------------------ PONG ------|
```

- **Leader's snapshot:** SETTINGS, LEDS, NEO_PATTERN (or NEO_RAW), TONE hz=0, then all
  8 OLED pages as OLED_RUN and one OLED_FRAME.
- **Board's input snapshot, in mode S:** KNOBS, then a KEY down for each key held.
- **Protocol version mismatch:** if `proto` differs, the board sends ERROR 1 and stays
  Standalone. The simulator asks the user to update the firmware.

## 7. Traffic budget

| What | Size | Rate | Load |
|---|---|---|---|
| KEY | 7 B | a few per second | < 0.1 kB/s |
| KNOBS | 6 B | ≤ 20/s while turning | 0.1 kB/s |
| LEDS, TONE | 10 B / 9 B | 2 per Morse element | < 0.5 kB/s |
| OLED | 128–1024 B per frame | ≤ 20/s, only on change | ≤ 4 kB/s, typically < 1 kB/s |
| PING/PONG | 4 B / 8 B | 2/s | negligible |

With a 247-byte MTU and a 15 ms connection interval, BLE carries well over 20 kB/s, so the
link is never the bottleneck.

## 8. Simulator side (what changes)

- **New controls:** Connect board, Leader switch, status (board code, firmware version,
  measured delay), Echo sound (mode B only).
- **Mode B:** stop running `fwTick` / `fwDraw`. Feed `HW` from the messages:
  - `HW.fb` from OLED_RUN / OLED_FRAME;
  - the lit set from LEDS;
  - `HW.neo` from the NeoPixel messages;
  - `HW.buzz` from TONE;
  - `HW.pot` from KNOBS.

  Clicks on keys send KEY.
- **Mode S:** keep `fwTick` / `fwDraw` running.
  - Inputs: `HW.keys` combines the board's KEY messages with local clicks; `HW.pot`
    comes from KNOBS.
  - Outputs: after each tick, send what changed:
    - LEDS from `FW.want`;
    - TONE from `tone()`;
    - NEO_PATTERN from the flash and idle colours;
    - OLED_RUN from the dirty pages of `HW.fb`.
- **Teaching panel:** while connected, the key voltage comes from KEYS_MV. Board
  activity is shown in its place.

## 9. Firmware side (what changes)

- **Drivers** (always running):
  - key ADC on GPIO0, read every 5 ms and debounced as in the simulator's `fwTick`;
  - knobs on GPIO3 and GPIO4;
  - charlieplex scan on the 6 lines from a timer;
  - buzzer on GPIO10 (LEDC);
  - NeoPixels on GPIO2 (RMT);
  - OLED through U8g2 with a 1 KB full buffer.
- **Engine:** the C++ port of the simulator's `FW` layer. It runs in Standalone and
  mode B, and is paused in mode S.
- **BLE task:** parses messages, keeps the 80 ms playout queue, sends inputs and,
  in mode B, outputs.
- **OLED overlays:** the board code `XXXX` on the start screen. In mode S the screen is
  fully the simulator's, and the simulator draws its own `SIM` tag.

## 10. Keeping the two engines identical

The JavaScript engine in the simulator stays the reference. The firmware has a C++ copy.
Shared test cases live in `tests/vectors/*.json`. Each case is a list of timed inputs (keys,
knobs) and the expected results (letters committed, text, settings, lit LEDs at given times).
Both engines run every case: JavaScript under Node, C++ as a PlatformIO native test. A
change to either engine must keep all cases passing.

## 11. Decisions taken

| Question | Decision |
|---|---|
| Who runs the logic | Both are possible; the simulator chooses the mode |
| OLED in mode S | Mirror the image (changed runs only) |
| Who switches modes | The simulator; the board only falls back to Standalone |
| Knobs while connected | Physical knobs win; the simulator's knobs are read-only |
| Target browsers | Chrome/Edge on Android and laptops; Bluefy on iOS |
| Engines | JS reference + C++ copy, kept equal by shared tests |
| Sound across the link | Timestamped events, 80 ms playout delay, instant beep on the board in mode S |
