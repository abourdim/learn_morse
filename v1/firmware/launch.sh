#!/usr/bin/env bash
# launch.sh - a friendly helper to build, flash and test the Learn Morse board.
#
#   ./launch.sh                    show the menu
#   ./launch.sh <step> [firmware]  run one step directly, for example: ./launch.sh compile selftest
#
# Steps: check install firmware builder compile usb monitor test export
#        sim flashpage docs clean all help
#
# Every command is printed (after a ▶) before it runs, so you can see
# exactly what the computer is doing.
# Overrides: FIRMWARE=selftest  BUILDER=pio|arduino  PORT=/dev/ttyACM0
#            PIO=/path/to/pio  ARDUINO_CLI=/path/to/arduino-cli

set -u
cd "$(dirname "$0")" || exit 1

# ---------------------------------------------------------------- Settings
# The firmwares: id|label. An id is "ready" when platformio.ini has an [env:<id>] for it.
FIRMWARES=(
  "selftest|🧰 Self-test (check a fresh board)"
  "learn_morse|📡 Learn Morse (the trainer)"
  "ble|📶 BLE link with the simulator"
)
PORT="${PORT:-}"
PIO_MIN="6.2.0"                                  # the pioarduino platform refuses older cores
PENV="$HOME/.platformio/penv"
PIO_NEED_GB=8                                    # first PlatformIO compile unpacks about 6 GB
ARDUINO_NEED_GB=5                                # first Arduino core install unpacks about 3.5 GB
ARDUINO_CORE_URL="https://espressif.github.io/arduino-esp32/package_esp32_index.json"
FQBN="esp32:esp32:esp32c3:CDCOnBoot=cdc,FlashMode=dio,DebugLevel=none"
ARDUINO_LIBS=("U8g2" "Adafruit NeoPixel" "NimBLE-Arduino")
SITE="https://abourdim.github.io/learn_morse/v1"
SIM_URL="$SITE/simulator/"
FLASH_URL="$SITE/flash/"
RELEASE_DIR="release"

# ---------------------------------------------------------------- Colours
if [ -t 1 ]; then
  OFF=$'\e[0m'; BOLD=$'\e[1m'; DIM=$'\e[2m'
  RED=$'\e[31m'; GREEN=$'\e[32m'; YELLOW=$'\e[33m'; BLUE=$'\e[34m'
  MAGENTA=$'\e[35m'; CYAN=$'\e[36m'; WHITE=$'\e[97m'
else
  OFF=""; BOLD=""; DIM=""; RED=""; GREEN=""; YELLOW=""; BLUE=""
  MAGENTA=""; CYAN=""; WHITE=""
fi

ok()    { printf '%s  ✅ %s%s\n' "$GREEN$BOLD" "$*" "$OFF"; }
bad()   { printf '%s  ❌ %s%s\n' "$RED$BOLD" "$*" "$OFF"; }
warn()  { printf '%s  ⚠️  %s%s\n' "$YELLOW$BOLD" "$*" "$OFF"; }
info()  { printf '%s  👉 %s%s\n' "$CYAN" "$*" "$OFF"; }
title() { printf '\n%s%s %s %s\n\n' "$MAGENTA$BOLD" "━━━" "$*" "━━━$OFF"; }

# Print a command in bright colours, then run it.
show_cmd() {
  local s="" a
  for a in "$@"; do
    case "$a" in *" "*) s+=" \"$a\"" ;; *) s+=" $a" ;; esac
  done
  s="${s//$HOME/\~}"
  printf '%s  ▶%s%s\n' "$BOLD$YELLOW" "$WHITE$s" "$OFF"
}
run() {
  show_cmd "$@"
  "$@"
  local rc=$?
  if [ $rc -ne 0 ]; then bad "That command failed (code $rc)"; fi
  return $rc
}

ask_yes() {   # ask_yes "question" -> 0 for yes
  local a
  read -r -p "${BOLD}${BLUE}  ❓ $1 [y/N] ${OFF}" a
  [[ "$a" =~ ^[yYoO] ]]
}
pause() { read -r -p "${DIM}  Press Enter to go back to the menu...${OFF}" _; }

# ---------------------------------------------------------------- Helpers
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) WINDOWS=1; PENV_BIN="$PENV/Scripts"; EXE=".exe" ;;
  *) WINDOWS=0; PENV_BIN="$PENV/bin"; EXE="" ;;
esac

version_ge() {   # version_ge 6.2.0 6.1.16 -> 0 when $1 >= $2
  [ "$(printf '%s\n%s\n' "$1" "$2" | sort -V | head -n1)" = "$2" ]
}
pio_version() { "$1" --version 2>/dev/null | sed 's/.*version //' | tr -d '\r'; }

# The PlatformIO to use: $PIO, then PlatformIO's own folder, then the one on the PATH.
# An old pio on the PATH (pip install --user) is skipped: with the pioarduino
# platform it does not just fail, it first removes the installed platform.
find_pio() {
  local c v
  for c in "${PIO:-}" "$PENV_BIN/pio$EXE" "$(command -v pio 2>/dev/null)"; do
    [ -n "$c" ] && [ -x "$c" ] || continue
    v="$(pio_version "$c")"
    [ -n "$v" ] && version_ge "$v" "$PIO_MIN" && { echo "$c"; return 0; }
  done
  return 1
}
PIO_BIN="$(find_pio || true)"

find_acli() {
  local c
  for c in "${ARDUINO_CLI:-}" "$(command -v arduino-cli 2>/dev/null)" "$HOME/.local/bin/arduino-cli$EXE"; do
    [ -n "$c" ] && [ -x "$c" ] && { echo "$c"; return 0; }
  done
  return 1
}
ACLI="$(find_acli || true)"

free_gb() { df -Pk "$HOME" | awk 'NR==2 {print int($4 / 1048576)}'; }

open_url() {
  if [ "$WINDOWS" = 1 ]; then start "" "$1"
  elif [ "$(uname -s)" = Darwin ]; then open "$1"
  else xdg-open "$1" >/dev/null 2>&1 &
  fi
}

# ---------------------------------------------------------------- Firmware and builder
fw_label() {   # fw_label <id>
  local f
  for f in "${FIRMWARES[@]}"; do [ "${f%%|*}" = "$1" ] && { echo "${f#*|}"; return 0; }; done
  echo "$1"
}
fw_known() { local f; for f in "${FIRMWARES[@]}"; do [ "${f%%|*}" = "$1" ] && return 0; done; return 1; }
fw_ready() { grep -q "^\[env:$1\]" platformio.ini; }

FIRMWARE="${FIRMWARE:-$(cat .last_firmware 2>/dev/null || echo selftest)}"
BUILDER="${BUILDER:-$(cat .last_builder 2>/dev/null || echo pio)}"
case "$BUILDER" in pio|arduino) ;; *) BUILDER=pio ;; esac
builder_name() { [ "$BUILDER" = arduino ] && echo "Arduino CLI" || echo "PlatformIO"; }

use_firmware() {   # use_firmware <id>: checks it, remembers it
  if ! fw_known "$1"; then bad "Unknown firmware: $1"; return 1; fi
  if ! fw_ready "$1"; then bad "$(fw_label "$1") is not written yet"; return 1; fi
  FIRMWARE="$1"; echo "$1" > .last_firmware
}

do_firmware() {
  title "🧩 Choose the firmware"
  local i=1 f id
  for f in "${FIRMWARES[@]}"; do
    id="${f%%|*}"
    if fw_ready "$id"; then
      printf '  %s%2d%s  %s%s\n' "$CYAN$BOLD" "$i" "$OFF" "${f#*|}" "$([ "$id" = "$FIRMWARE" ] && echo "  ${GREEN}← now$OFF")"
    else
      printf '  %s%2d  %s  (coming soon)%s\n' "$DIM" "$i" "${f#*|}" "$OFF"
    fi
    i=$((i + 1))
  done
  local c; read -r -p "${BOLD}  Pick a number: ${OFF}" c
  [[ "$c" =~ ^[0-9]+$ ]] && [ "$c" -ge 1 ] && [ "$c" -le ${#FIRMWARES[@]} ] || { bad "Pick a number from the list"; return 1; }
  use_firmware "${FIRMWARES[c - 1]%%|*}" && ok "Firmware: $(fw_label "$FIRMWARE")"
}

do_builder() {
  title "🏗️  Choose the builder"
  printf '  %s 1%s  PlatformIO   the main one; first build downloads about 6 GB\n' "$CYAN$BOLD" "$OFF"
  printf '  %s 2%s  Arduino CLI  lighter (about 3.5 GB, shared with the Arduino IDE)\n' "$CYAN$BOLD" "$OFF"
  info "Now: $(builder_name)"
  local c; read -r -p "${BOLD}  Pick a number: ${OFF}" c
  case "$c" in
    1) BUILDER=pio ;;
    2) BUILDER=arduino ;;
    *) bad "Pick 1 or 2"; return 1 ;;
  esac
  echo "$BUILDER" > .last_builder
  ok "Builder: $(builder_name)"
}

need_builder() {
  if [ "$BUILDER" = pio ]; then
    [ -n "$PIO_BIN" ] && return 0
    bad "PlatformIO $PIO_MIN or newer is not installed (Install, or switch the builder)"
  else
    [ -n "$ACLI" ] && return 0
    bad "arduino-cli is not installed (Install, or switch the builder)"
  fi
  return 1
}

build_dir() { [ "$BUILDER" = pio ] && echo ".pio/build/$FIRMWARE" || echo "build/arduino/$FIRMWARE"; }
app_file() {   # the compiled program, when there is one
  local f
  if [ "$BUILDER" = pio ]; then f="$(build_dir)/firmware.bin"; else f="$(build_dir)/learn_morse.ino.bin"; fi
  [ -f "$f" ] && echo "$f"
}
app_define() { echo "-DAPP_$(echo "$FIRMWARE" | tr '[:lower:]' '[:upper:]')"; }

# ---------------------------------------------------------------- USB ports
usb_ports() {   # one "port<TAB>description" line per USB serial port
  if [ -n "$PIO_BIN" ]; then
    "$PIO_BIN" device list --serial --json-output 2>/dev/null | python3 -c '
import json, sys
try:
    for p in json.load(sys.stdin):
        if p.get("hwid", "n/a") != "n/a":
            print(p["port"] + "\t" + p.get("description", ""))
except Exception:
    pass' 2>/dev/null
  elif [ -n "$ACLI" ]; then
    "$ACLI" board list --format json 2>/dev/null | python3 -c '
import json, sys
try:
    for d in json.load(sys.stdin).get("detected_ports", []):
        p = d.get("port", {})
        if p.get("protocol") == "serial" and p.get("properties", {}).get("vid"):
            print(p["address"] + "\t" + p.get("label", ""))
except Exception:
    pass' 2>/dev/null
  fi
}

pick_port() {   # sets PORT, asks when there are several boards
  [ -n "$PORT" ] && return 0
  local lines
  mapfile -t lines < <(usb_ports)
  if [ ${#lines[@]} -eq 0 ]; then
    bad "No USB board found"
    info "Check the cable (some cables only charge). Still nothing? Hold BOOT on the SuperMini,"
    info "plug the USB-C in, then release BOOT: it starts in download mode."
    return 1
  elif [ ${#lines[@]} -eq 1 ]; then
    PORT="${lines[0]}"
  else
    info "Several USB boards found:"
    select PORT in "${lines[@]}"; do [ -n "$PORT" ] && break; done
  fi
  PORT="${PORT%%$'\t'*}"
  ok "Using $PORT"
}

# ---------------------------------------------------------------- Steps
do_check() {
  title "🔍 Check install"
  local problems=0 v old core

  printf '%s  OS: %s · firmware: %s · builder: %s%s\n' "$DIM" "$(uname -sr)" "$FIRMWARE" "$(builder_name)" "$OFF"
  if [ -n "$PIO_BIN" ]; then
    ok "PlatformIO $(pio_version "$PIO_BIN") (${PIO_BIN/$HOME/\~})"
  elif [ "$BUILDER" = pio ]; then
    bad "No PlatformIO $PIO_MIN or newer (choose Install)"; problems=$((problems + 1))
  else
    info "No PlatformIO (not needed with the Arduino CLI builder)"
  fi
  old="$(command -v pio 2>/dev/null || true)"
  if [ -n "$old" ] && [ "$old" != "$PIO_BIN" ]; then
    v="$(pio_version "$old")"
    if [ -n "$v" ] && ! version_ge "$v" "$PIO_MIN"; then
      warn "An old PlatformIO $v is first on your PATH (${old/$HOME/\~}). This script skips it;"
      info "remove it with: python3 -m pip uninstall platformio"
    fi
  fi

  if [ -n "$ACLI" ]; then
    ok "arduino-cli $("$ACLI" version 2>/dev/null | awk '{print $3}') (${ACLI/$HOME/\~})"
    core="$("$ACLI" core list 2>/dev/null | awk '$1 == "esp32:esp32" {print $2}')"
    if [ -n "$core" ]; then ok "Arduino ESP32 core $core"
    elif [ "$BUILDER" = arduino ]; then bad "No Arduino ESP32 core (choose Install)"; problems=$((problems + 1)); fi
  elif [ "$BUILDER" = arduino ]; then
    bad "No arduino-cli (choose Install)"; problems=$((problems + 1))
  fi

  if command -v python3 >/dev/null 2>&1; then ok "Python: $(python3 --version 2>&1)"
  else bad "No python3"; problems=$((problems + 1)); fi

  if [ "$WINDOWS" = 1 ] || [ "$(uname -s)" = Darwin ] || id -nG | grep -qw dialout; then ok "You may use USB ports"
  else bad "You are not in the dialout group yet (Install can fix it)"; problems=$((problems + 1)); fi

  local gb; gb="$(free_gb)"
  if [ "$BUILDER" = pio ] && [ ! -d "$HOME/.platformio/packages/framework-arduinoespressif32-libs" ] && [ "$gb" -lt "$PIO_NEED_GB" ]; then
    bad "Only $gb GB free: the first PlatformIO compile needs about $PIO_NEED_GB GB"; problems=$((problems + 1))
  else ok "Free disk space: $gb GB"; fi

  local ports; ports="$(usb_ports)"
  if [ -n "$ports" ]; then ok "USB board found:"; printf '%s\n' "$ports" | sed 's/^/        /'
  else warn "No USB board plugged in (only needed to flash and watch)"; fi

  local bin; bin="$(app_file)"
  if [ -n "$bin" ]; then ok "Firmware built: $bin ($(( $(wc -c < "$bin") / 1024 )) kB)"
  else info "$(fw_label "$FIRMWARE") not built yet with $(builder_name) (choose Compile)"; fi

  echo
  if [ $problems -eq 0 ]; then ok "Everything is ready! 🎉"
  else warn "$problems thing(s) to fix"; fi
}

install_pio() {
  if [ -n "$PIO_BIN" ]; then ok "PlatformIO $(pio_version "$PIO_BIN") is already there"; return 0; fi
  command -v python3 >/dev/null 2>&1 || { bad "Install Python 3 first (python.org)"; return 1; }
  info "PlatformIO goes in its own folder: ${PENV/$HOME/\~}"
  [ -x "$PENV_BIN/python$EXE" ] || run python3 -m venv "$PENV" || return 1
  run "$PENV_BIN/python$EXE" -m pip install -U platformio || return 1
  PIO_BIN="$(find_pio || true)"
  [ -n "$PIO_BIN" ] && ok "PlatformIO $(pio_version "$PIO_BIN") installed"
}

install_arduino() {
  if [ -z "$ACLI" ]; then
    local os arch url tmp
    case "$(uname -s)" in
      Linux) os=Linux ;; Darwin) os=macOS ;;
      *) bad "Get arduino-cli from https://arduino.github.io/arduino-cli/latest/installation/"; return 1 ;;
    esac
    case "$(uname -m)" in x86_64|amd64) arch=64bit ;; aarch64|arm64) arch=ARM64 ;; *) arch=32bit ;; esac
    url="https://downloads.arduino.cc/arduino-cli/arduino-cli_latest_${os}_${arch}.tar.gz"
    info "arduino-cli (about 30 MB) goes in ~/.local/bin"
    tmp="$(mktemp -d)"
    run curl -fL -o "$tmp/acli.tar.gz" "$url" || { rm -rf "$tmp"; return 1; }
    mkdir -p "$HOME/.local/bin"
    run tar -xzf "$tmp/acli.tar.gz" -C "$HOME/.local/bin" arduino-cli || { rm -rf "$tmp"; return 1; }
    rm -rf "$tmp"
    ACLI="$HOME/.local/bin/arduino-cli"
  fi
  ok "arduino-cli $("$ACLI" version 2>/dev/null | awk '{print $3}')"
  if ! "$ACLI" core list 2>/dev/null | grep -q '^esp32:esp32 '; then
    if [ "$(free_gb)" -lt "$ARDUINO_NEED_GB" ]; then
      bad "Only $(free_gb) GB free: the ESP32 core needs about $ARDUINO_NEED_GB GB"; return 1
    fi
    run "$ACLI" core update-index --additional-urls "$ARDUINO_CORE_URL" || return 1
    run "$ACLI" core install esp32:esp32 --additional-urls "$ARDUINO_CORE_URL" || return 1
  fi
  local lib
  for lib in "${ARDUINO_LIBS[@]}"; do
    if "$ACLI" lib list 2>/dev/null | grep -qi "^${lib// /.}  *[0-9]"; then ok "Library $lib"
    else run "$ACLI" lib install "$lib" || return 1; fi
  done
}

do_install() {
  title "📦 Install ($(builder_name))"
  if [ "$BUILDER" = pio ]; then install_pio || return 1; else install_arduino || return 1; fi
  if [ "$WINDOWS" = 0 ] && [ "$(uname -s)" != Darwin ] && ! id -nG | grep -qw dialout; then
    if ask_yes "Add you to the dialout group (needed for USB, asks your password)?"; then
      run sudo usermod -aG dialout "$USER" && warn "Log out and back in for it to count"
    fi
  fi
}

do_compile() {
  title "🛠️  Compile: $(fw_label "$FIRMWARE") with $(builder_name)"
  use_firmware "$FIRMWARE" || return 1
  need_builder || return 1
  if [ "$BUILDER" = pio ]; then
    if [ ! -d "$HOME/.platformio/packages/framework-arduinoespressif32-libs" ] && [ "$(free_gb)" -lt "$PIO_NEED_GB" ]; then
      bad "Only $(free_gb) GB free: the first compile downloads and unpacks about 6 GB of tools"
      return 1
    fi
    info "The first time takes 5-20 minutes (PlatformIO downloads its tools). Time for a snack 🍪"
    run "$PIO_BIN" run -e "$FIRMWARE" || return 1
  else
    run python3 stamp_version.py >/dev/null || return 1
    run "$ACLI" compile --fqbn "$FQBN" \
      --build-property "compiler.cpp.extra_flags=$(app_define)" \
      --build-path "$(build_dir)/tmp" --output-dir "$(build_dir)" learn_morse || return 1
  fi
  local bin; bin="$(app_file)"
  if [ -n "$bin" ]; then ok "Firmware ready: $bin ($(( $(wc -c < "$bin") / 1024 )) kB), version $(cat VERSION)"
  else bad "The build said OK but made no firmware file"; return 1; fi
}

ensure_compiled() {
  [ -n "$(app_file)" ] && return 0
  info "$(fw_label "$FIRMWARE") is not built yet, compiling first."
  do_compile
}

do_usb() {
  title "🔌 Flash over USB: $(fw_label "$FIRMWARE")"
  use_firmware "$FIRMWARE" || return 1
  need_builder || return 1
  ensure_compiled || return 1
  echo
  printf '%s  Get the board ready:%s\n' "$BOLD$WHITE" "$OFF"
  printf '%s   1. 🔌 USB-C cable into the SuperMini (a data cable, not a charge-only one)%s\n' "$YELLOW" "$OFF"
  printf '%s   2. 🔋 Batteries may stay in: the switch can be on or off%s\n' "$YELLOW" "$OFF"
  printf '%s   3. 🔘 Not found or upload fails? Hold BOOT, plug the cable in, release BOOT%s\n' "$YELLOW" "$OFF"
  read -r -p "${DIM}  Press Enter when ready...${OFF}" _
  pick_port || return 1
  if [ "$BUILDER" = pio ]; then
    run "$PIO_BIN" run -e "$FIRMWARE" -t upload --upload-port "$PORT"
  else
    run "$ACLI" upload --fqbn "$FQBN" -p "$PORT" --input-dir "$(build_dir)" learn_morse
  fi || { info "Retry in download mode: hold BOOT while you plug the USB-C in."; return 1; }
  ok "Flashed! 🎉"
  info "If the board waited in download mode, unplug and plug it back in to start."
}

do_monitor() {
  title "📜 Watch the board (serial monitor)"
  [ -n "$PIO_BIN" ] || [ -n "$ACLI" ] || { bad "Install a builder first"; return 1; }
  pick_port || return 1
  info "Every key press and release is printed here. Ctrl+C to stop."
  if [ -n "$PIO_BIN" ]; then
    run "$PIO_BIN" device monitor --port "$PORT" --baud 115200 --filter time
  else
    run "$ACLI" monitor -p "$PORT" --config baudrate=115200
  fi
}

do_test() {
  title "🧰 Test a fresh board (self-test firmware)"
  printf '%s  With the self-test firmware flashed, check each part:%s\n\n' "$BOLD$WHITE" "$OFF"
  printf '   %s📺 OLED%s       splash "LEARN MORSE / SELF TEST", the board code (e.g. 1A2B) and the version\n' "$CYAN$BOLD" "$OFF"
  printf '   %s🌳 LED tree%s   the 27 LEDs light one after the other: A, B, C ... Z, START\n' "$CYAN$BOLD" "$OFF"
  printf '   %s🎛️  MENU%s       left knob: tree brightness 1 to 4\n' "$CYAN$BOLD" "$OFF"
  printf '   %s🎛️  VALUE%s      right knob: tone 400-1200 Hz, and picks an LED by hand for 3 s\n' "$CYAN$BOLD" "$OFF"
  printf '   %s⌨️  Keys%s       each key shows its name and voltage; DOT / DASH beep at the VALUE tone\n' "$CYAN$BOLD" "$OFF"
  printf '   %s🌈 NeoPixels%s  slow rainbow; each word key flashes its own colour\n' "$CYAN$BOLD" "$OFF"
  printf '   %s🔊 Buzzer%s     beeps while a key is held\n\n' "$CYAN$BOLD" "$OFF"
  info "\"rejected\" on the KEY line = voltage between two levels: two keys at once, or a bad joint."
  if ask_yes "Open the serial monitor to see the key log?"; then do_monitor; fi
}

# One file for web flashing: bootloader + partitions + boot_app0 + program, written at offset 0.
merge_arduino() {   # merge_arduino <out>
  local d core; d="$(build_dir)"
  core="$(ls -d "$HOME"/.arduino15/packages/esp32/hardware/esp32/* 2>/dev/null | sort -V | tail -n1)"
  python3 - "$1" 0x0 "$d/learn_morse.ino.bootloader.bin" 0x8000 "$d/learn_morse.ino.partitions.bin" \
    0xe000 "$core/tools/partitions/boot_app0.bin" 0x10000 "$d/learn_morse.ino.bin" <<'EOF'
import sys
out, parts = sys.argv[1], sys.argv[2:]
img = bytearray()
for off, path in zip(parts[0::2], parts[1::2]):
    off, data = int(off, 16), open(path, "rb").read()
    img += b"\xff" * (off - len(img))
    img[off:off + len(data)] = data
open(out, "wb").write(img)
EOF
}

do_export() {
  title "📦 Export for web flashing: $(fw_label "$FIRMWARE")"
  use_firmware "$FIRMWARE" || return 1
  need_builder || return 1
  do_compile || return 1        # always rebuild, so the stamped version and commit are current
  local ver name old
  ver="$(cat VERSION)"
  name="learn_morse-$FIRMWARE-v$ver.bin"
  mkdir -p "$RELEASE_DIR"
  for old in "$RELEASE_DIR"/learn_morse-"$FIRMWARE"-v*.bin; do
    [ -f "$old" ] && [ "$(basename "$old")" != "$name" ] && { info "Replacing $(basename "$old")"; rm -f "$old"; }
  done
  if [ "$BUILDER" = pio ]; then
    run cp "$(build_dir)/firmware.factory.bin" "$RELEASE_DIR/$name" || return 1
  else
    show_cmd merge bootloader partitions boot_app0 program "→ $RELEASE_DIR/$name"
    merge_arduino "$RELEASE_DIR/$name" || { bad "Merging failed"; return 1; }
  fi
  python3 - "$RELEASE_DIR" "$FIRMWARE" "$(fw_label "$FIRMWARE" | sed 's/^[^ ]* //')" "$ver" "$name" \
    "$(git describe --always --dirty --abbrev=7 2>/dev/null || echo nogit)" "$(builder_name)" <<'EOF'
import json, os, sys, datetime
rel, fw, label, ver, name, commit, builder = sys.argv[1:]
manifest = {"name": "Learn Morse - " + label, "version": ver, "new_install_prompt_erase": True,
            "builds": [{"chipFamily": "ESP32-C3", "parts": [{"path": name, "offset": 0}]}]}
json.dump(manifest, open(os.path.join(rel, fw + ".json"), "w"), indent=2)
idx_path = os.path.join(rel, "index.json")
idx = json.load(open(idx_path)) if os.path.exists(idx_path) else []
idx = [e for e in idx if e["id"] != fw] + [{
    "id": fw, "name": label, "version": ver, "commit": commit, "builder": builder,
    "date": datetime.date.today().isoformat(), "manifest": fw + ".json", "file": name,
    "size": os.path.getsize(os.path.join(rel, name))}]
json.dump(sorted(idx, key=lambda e: e["id"]), open(idx_path, "w"), indent=2)
EOF
  ok "Exported: $RELEASE_DIR/$name ($(( $(wc -c < "$RELEASE_DIR/$name") / 1024 )) kB) + $RELEASE_DIR/$FIRMWARE.json"
  info "Commit and push it: the flash page then offers it at $FLASH_URL"
}

do_sim() {
  title "🌐 Open the simulator"
  if [ -f ../simulator/index.html ] && ask_yes "Open the local copy (no internet needed)? No = the online one"; then
    open_url "../simulator/index.html"
  else
    open_url "$SIM_URL"
  fi
  ok "Opening the simulator"
}

do_flashpage() {
  title "⚡ Open the web flash page"
  info "Chrome or Edge on a computer: plug the board in, pick the firmware, click Install."
  open_url "$FLASH_URL"
  ok "Opening $FLASH_URL"
}

do_docs() {
  title "📚 Open the BLE protocol spec"
  open_url "../docs/ble_protocol.html"
  ok "Opening docs/ble_protocol.html"
}

do_clean() {
  title "🧹 Clean: $(fw_label "$FIRMWARE") ($(builder_name))"
  ask_yes "Delete the build files? (the next compile will be slower)" || return 0
  if [ "$BUILDER" = pio ]; then
    need_builder || return 1
    run "$PIO_BIN" run -e "$FIRMWARE" -t clean && ok "All clean ✨"
  else
    run rm -rf "$(build_dir)" && ok "All clean ✨"
  fi
}

do_all() {
  title "🚀 All: compile, flash, watch"
  need_builder || do_install || return 1
  do_compile && do_usb && do_monitor
}

do_help() {
  printf 'Usage: %s [step] [firmware]\n\n' "$0"
  printf 'Steps: check install firmware builder compile usb monitor test export sim flashpage docs clean all help\n'
  printf 'Firmwares: %s\n' "$(for f in "${FIRMWARES[@]}"; do id="${f%%|*}"; fw_ready "$id" && printf '%s ' "$id" || printf '%s(soon) ' "$id"; done)"
  printf 'Without a step, a menu is shown.\n'
  printf 'Overrides: FIRMWARE=<id> BUILDER=pio|arduino PORT=<port> PIO=<pio> ARDUINO_CLI=<arduino-cli>\n'
}

# ---------------------------------------------------------------- Menu
banner() {
  local text="LEARN MORSE" cols=("$RED" "$YELLOW" "$GREEN" "$CYAN" "$BLUE" "$MAGENTA") i out=""
  for (( i = 0; i < ${#text}; i++ )); do
    out+="${cols[i % 6]}${text:i:1}"
  done
  printf '\n  📡  %s%s%s  %s·−·· · ·− ·−· −·%s\n' "$BOLD" "$out" "$OFF" "$DIM" "$OFF"
  printf '%s  ESP32-C3 SuperMini · firmware v%s%s\n' "$DIM" "$(cat VERSION 2>/dev/null)" "$OFF"
  printf '  Firmware: %s%s%s   Builder: %s%s%s\n' "$GREEN$BOLD" "$(fw_label "$FIRMWARE")" "$OFF" "$GREEN$BOLD" "$(builder_name)" "$OFF"
}

menu() {
  while true; do
    banner
    printf '\n'
    printf '  %s 1%s  🔍 Check install\n'                 "$CYAN$BOLD"    "$OFF"
    printf '  %s 2%s  📦 Install\n'                       "$GREEN$BOLD"   "$OFF"
    printf '  %s 3%s  🧩 Choose the firmware\n'           "$YELLOW$BOLD"  "$OFF"
    printf '  %s 4%s  🏗️  Choose the builder\n'           "$YELLOW$BOLD"  "$OFF"
    printf '  %s 5%s  🛠️  Compile\n'                      "$MAGENTA$BOLD" "$OFF"
    printf '  %s 6%s  🔌 Flash over USB\n'                "$RED$BOLD"     "$OFF"
    printf '  %s 7%s  📜 Watch the board\n'               "$GREEN$BOLD"   "$OFF"
    printf '  %s 8%s  🧰 Test a fresh board\n'            "$BLUE$BOLD"    "$OFF"
    printf '  %s 9%s  📦 Export for web flashing\n'       "$MAGENTA$BOLD" "$OFF"
    printf '  %s10%s  ⚡ Open the web flash page\n'        "$RED$BOLD"     "$OFF"
    printf '  %s11%s  🌐 Open the simulator\n'            "$YELLOW$BOLD"  "$OFF"
    printf '  %s12%s  📚 Open the BLE spec\n'             "$CYAN$BOLD"    "$OFF"
    printf '  %s13%s  🧹 Clean\n'                         "$MAGENTA$BOLD" "$OFF"
    printf '  %s14%s  🚀 All (compile > flash > watch)\n' "$RED$BOLD"     "$OFF"
    printf '  %s 0%s  👋 Quit\n\n'                        "$WHITE$BOLD"   "$OFF"
    local c
    read -r -p "${BOLD}  Pick a number: ${OFF}" c
    case "$c" in
      1) do_check ;;    2) do_install ;;   3) do_firmware ;;  4) do_builder ;;
      5) do_compile ;;  6) do_usb ;;       7) do_monitor ;;   8) do_test ;;
      9) do_export ;;  10) do_flashpage ;; 11) do_sim ;;     12) do_docs ;;
     13) do_clean ;;   14) do_all ;;
      0|q|Q) printf '\n  👋 Bye! ·−−· ·−· ·− −·−· − ·· −·−· ·\n\n'; exit 0 ;;
      *) bad "Pick a number from the list" ;;
    esac
    pause
  done
}

# A firmware named after the step: ./launch.sh compile selftest
if [ $# -ge 2 ]; then use_firmware "$2" || exit 1; fi

case "${1:-}" in
  "")       menu ;;
  check)    do_check ;;
  install)  do_install ;;
  firmware) do_firmware ;;
  builder)  do_builder ;;
  compile)  do_compile ;;
  usb|flash) do_usb ;;
  monitor|logs) do_monitor ;;
  test)     do_test ;;
  export)   do_export ;;
  sim)      do_sim ;;
  flashpage) do_flashpage ;;
  docs)     do_docs ;;
  clean)    do_clean ;;
  all)      do_all ;;
  help|-h|--help) do_help ;;
  *) bad "Unknown step: $1"; do_help; exit 1 ;;
esac
