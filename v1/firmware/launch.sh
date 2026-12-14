#!/usr/bin/env bash
# launch.sh - a friendly helper to build, flash and test the Learn Morse board.
#
#   ./launch.sh            show the menu
#   ./launch.sh <step>     run one step directly, for example: ./launch.sh compile
#
# Steps: check install compile usb monitor test sim docs clean all help
#
# Every command is printed (after a ▶) before it runs, so you can see
# exactly what the computer is doing.
# Overrides: PORT=/dev/ttyACM0  PIO=/path/to/pio

set -u
cd "$(dirname "$0")" || exit 1

ENV_NAME="supermini"
PORT="${PORT:-}"
PIO_MIN="6.2.0"                                  # the pioarduino platform refuses older cores
PENV="$HOME/.platformio/penv"
SIM_URL="https://abourdim.github.io/learn_morse/v1/simulator/"
NEED_GB=8                                        # first compile downloads and unpacks about 6 GB (all chips' libraries)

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

need_pio() {
  if [ -n "$PIO_BIN" ]; then return 0; fi
  bad "PlatformIO $PIO_MIN or newer is not installed (choose 2)"
  return 1
}
pio_run() { run "$PIO_BIN" "$@"; }

free_gb() { df -Pk "$HOME" | awk 'NR==2 {print int($4 / 1048576)}'; }

firmware_file() {
  local f=".pio/build/$ENV_NAME/firmware.bin"
  [ -f "$f" ] && echo "$f"
}

usb_ports() {   # one "port<TAB>description" line per USB serial port
  [ -n "$PIO_BIN" ] || return 0
  "$PIO_BIN" device list --serial --json-output 2>/dev/null | python3 -c '
import json, sys
try:
    for p in json.load(sys.stdin):
        if p.get("hwid", "n/a") != "n/a":
            print(p["port"] + "\t" + p.get("description", ""))
except Exception:
    pass' 2>/dev/null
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

open_url() {
  if [ "$WINDOWS" = 1 ]; then start "" "$1"
  elif [ "$(uname -s)" = Darwin ]; then open "$1"
  else xdg-open "$1" >/dev/null 2>&1 &
  fi
}

# ---------------------------------------------------------------- Steps
do_check() {
  title "🔍 Check install"
  local problems=0 v old gb

  printf '%s  OS: %s%s\n' "$DIM" "$(uname -sr)" "$OFF"
  if [ -n "$PIO_BIN" ]; then
    ok "PlatformIO $(pio_version "$PIO_BIN") (${PIO_BIN/$HOME/\~})"
  else
    bad "No PlatformIO $PIO_MIN or newer (choose 2)"; problems=$((problems + 1))
  fi
  old="$(command -v pio 2>/dev/null || true)"
  if [ -n "$old" ] && [ "$old" != "$PIO_BIN" ]; then
    v="$(pio_version "$old")"
    if [ -n "$v" ] && ! version_ge "$v" "$PIO_MIN"; then
      warn "An old PlatformIO $v is first on your PATH (${old/$HOME/\~}). This script skips it;"
      info "remove it with: python3 -m pip uninstall platformio"
    fi
  fi
  if command -v python3 >/dev/null 2>&1; then ok "Python: $(python3 --version 2>&1)"
  else bad "No python3"; problems=$((problems + 1)); fi

  if [ "$WINDOWS" = 1 ] || [ "$(uname -s)" = Darwin ] || id -nG | grep -qw dialout; then ok "You may use USB ports"
  else bad "You are not in the dialout group yet (Install can fix it)"; problems=$((problems + 1)); fi

  gb="$(free_gb)"
  if [ -n "$(firmware_file)" ] || [ "$gb" -ge "$NEED_GB" ]; then ok "Free disk space: $gb GB"
  else bad "Only $gb GB free: the first compile needs about $NEED_GB GB"; problems=$((problems + 1)); fi

  local ports; ports="$(usb_ports)"
  if [ -n "$ports" ]; then ok "USB board found:"; printf '%s\n' "$ports" | sed 's/^/        /'
  else warn "No USB board plugged in (only needed to flash and watch)"; fi

  local bin; bin="$(firmware_file)"
  if [ -n "$bin" ]; then ok "Firmware built: $bin ($(( $(wc -c < "$bin") / 1024 )) kB)"
  else info "No firmware built yet (choose 3)"; fi

  echo
  if [ $problems -eq 0 ]; then ok "Everything is ready! 🎉"
  else warn "$problems thing(s) to fix"; fi
}

do_install() {
  title "📦 Install"
  if [ -n "$PIO_BIN" ]; then
    ok "PlatformIO $(pio_version "$PIO_BIN") is already there"
  else
    command -v python3 >/dev/null 2>&1 || { bad "Install Python 3 first (python.org)"; return 1; }
    info "PlatformIO goes in its own folder: ${PENV/$HOME/\~}"
    [ -x "$PENV_BIN/python$EXE" ] || run python3 -m venv "$PENV" || return 1
    run "$PENV_BIN/python$EXE" -m pip install -U platformio || return 1
    PIO_BIN="$(find_pio || true)"
    need_pio || return 1
    ok "PlatformIO $(pio_version "$PIO_BIN") installed"
  fi
  if [ "$WINDOWS" = 0 ] && [ "$(uname -s)" != Darwin ] && ! id -nG | grep -qw dialout; then
    if ask_yes "Add you to the dialout group (needed for USB, asks your password)?"; then
      run sudo usermod -aG dialout "$USER" && warn "Log out and back in for it to count"
    fi
  fi
}

do_compile() {
  title "🛠️  Compile"
  need_pio || return 1
  if [ -z "$(firmware_file)" ] && [ "$(free_gb)" -lt "$NEED_GB" ]; then
    bad "Only $(free_gb) GB free: the first compile downloads and unpacks about 6 GB of tools"
    return 1
  fi
  info "The first time takes 5-15 minutes (PlatformIO downloads its tools). Time for a snack 🍪"
  pio_run run -e "$ENV_NAME" || return 1
  local bin; bin="$(firmware_file)"
  if [ -n "$bin" ]; then ok "Firmware ready: $bin ($(( $(wc -c < "$bin") / 1024 )) kB)"
  else bad "PlatformIO said OK but made no firmware file"; return 1; fi
}

ensure_compiled() {
  if [ -n "$(firmware_file)" ]; then return 0; fi
  info "No firmware built yet, compiling first."
  do_compile
}

do_usb() {
  title "🔌 Flash over USB"
  need_pio || return 1
  ensure_compiled || return 1
  echo
  printf '%s  Get the board ready:%s\n' "$BOLD$WHITE" "$OFF"
  printf '%s   1. 🔌 USB-C cable into the SuperMini (a data cable, not a charge-only one)%s\n' "$YELLOW" "$OFF"
  printf '%s   2. 🔋 Batteries may stay in: the switch can be on or off%s\n' "$YELLOW" "$OFF"
  printf '%s   3. 🔘 Not found or upload fails? Hold BOOT, plug the cable in, release BOOT%s\n' "$YELLOW" "$OFF"
  read -r -p "${DIM}  Press Enter when ready...${OFF}" _
  pick_port || return 1
  pio_run run -e "$ENV_NAME" -t upload --upload-port "$PORT" || {
    info "Retry in download mode: hold BOOT while you plug the USB-C in."
    return 1
  }
  ok "Flashed! 🎉"
  info "If the board waited in download mode, unplug and plug it back in to start."
}

do_monitor() {
  title "📜 Watch the board (serial monitor)"
  need_pio || return 1
  pick_port || return 1
  info "Every key press and release is printed here. Ctrl+C to stop."
  pio_run device monitor -e "$ENV_NAME" --port "$PORT"
}

do_test() {
  title "🧰 Test a fresh board (self-test firmware)"
  printf '%s  With the self-test firmware flashed, check each part:%s\n\n' "$BOLD$WHITE" "$OFF"
  printf '   %s📺 OLED%s       splash "LEARN MORSE / SELF TEST", then the board code (e.g. 1A2B)\n' "$CYAN$BOLD" "$OFF"
  printf '   %s🌳 LED tree%s   the 27 LEDs light one after the other: A, B, C ... Z, START\n' "$CYAN$BOLD" "$OFF"
  printf '   %s🎛️  MENU%s       left knob: tree brightness 1 to 4\n' "$CYAN$BOLD" "$OFF"
  printf '   %s🎛️  VALUE%s      right knob: tone 400-1200 Hz, and picks an LED by hand for 3 s\n' "$CYAN$BOLD" "$OFF"
  printf '   %s⌨️  Keys%s       each key shows its name and voltage; DOT / DASH beep at the VALUE tone\n' "$CYAN$BOLD" "$OFF"
  printf '   %s🌈 NeoPixels%s  slow rainbow; each word key flashes its own colour\n' "$CYAN$BOLD" "$OFF"
  printf '   %s🔊 Buzzer%s     beeps while a key is held\n\n' "$CYAN$BOLD" "$OFF"
  info "\"rejected\" on the KEY line = voltage between two levels: two keys at once, or a bad joint."
  if ask_yes "Open the serial monitor to see the key log?"; then do_monitor; fi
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

do_docs() {
  title "📚 Open the BLE protocol spec"
  open_url "../docs/ble_protocol.html"
  ok "Opening docs/ble_protocol.html"
}

do_clean() {
  title "🧹 Clean"
  need_pio || return 1
  if ask_yes "Delete the build files? (the next compile will be slow)"; then
    pio_run run -e "$ENV_NAME" -t clean && ok "All clean ✨"
  fi
}

do_all() {
  title "🚀 All: check, compile, flash, watch"
  [ -n "$PIO_BIN" ] || do_install || return 1
  do_compile && do_usb && do_monitor
}

do_help() {
  printf 'Usage: %s [step]\n\n' "$0"
  printf 'Steps: check install compile usb monitor test sim docs clean all help\n'
  printf 'Without a step, a menu is shown. Set PORT to pick the USB port, PIO to pick the pio program.\n'
}

# ---------------------------------------------------------------- Menu
banner() {
  local text="LEARN MORSE" cols=("$RED" "$YELLOW" "$GREEN" "$CYAN" "$BLUE" "$MAGENTA") i out=""
  for (( i = 0; i < ${#text}; i++ )); do
    out+="${cols[i % 6]}${text:i:1}"
  done
  printf '\n  📡  %s%s%s  %s·−·· · ·− ·−· −·%s\n' "$BOLD" "$out" "$OFF" "$DIM" "$OFF"
  printf '%s  ESP32-C3 SuperMini · PlatformIO · firmware milestone 1 (self-test)%s\n' "$DIM" "$OFF"
}

menu() {
  while true; do
    banner
    printf '\n'
    printf '  %s 1%s  🔍 Check install\n'        "$CYAN$BOLD"    "$OFF"
    printf '  %s 2%s  📦 Install\n'              "$GREEN$BOLD"   "$OFF"
    printf '  %s 3%s  🛠️  Compile\n'             "$MAGENTA$BOLD" "$OFF"
    printf '  %s 4%s  🔌 Flash over USB\n'       "$RED$BOLD"     "$OFF"
    printf '  %s 5%s  📜 Watch the board\n'      "$GREEN$BOLD"   "$OFF"
    printf '  %s 6%s  🧰 Test a fresh board\n'   "$BLUE$BOLD"    "$OFF"
    printf '  %s 7%s  🌐 Open the simulator\n'   "$YELLOW$BOLD"  "$OFF"
    printf '  %s 8%s  📚 Open the BLE spec\n'    "$CYAN$BOLD"    "$OFF"
    printf '  %s 9%s  🧹 Clean\n'                "$MAGENTA$BOLD" "$OFF"
    printf '  %s10%s  🚀 All (compile > flash > watch)\n' "$RED$BOLD" "$OFF"
    printf '  %s 0%s  👋 Quit\n\n'               "$WHITE$BOLD"   "$OFF"
    local c
    read -r -p "${BOLD}  Pick a number: ${OFF}" c
    case "$c" in
      1) do_check ;;   2) do_install ;; 3) do_compile ;; 4) do_usb ;;
      5) do_monitor ;; 6) do_test ;;    7) do_sim ;;     8) do_docs ;;
      9) do_clean ;;  10) do_all ;;
      0|q|Q) printf '\n  👋 Bye! ·−−· ·−· ·− −·−· − ·· −·−· ·\n\n'; exit 0 ;;
      *) bad "Pick a number from the list" ;;
    esac
    pause
  done
}

case "${1:-}" in
  "")      menu ;;
  check)   do_check ;;
  install) do_install ;;
  compile) do_compile ;;
  usb|flash) do_usb ;;
  monitor|logs) do_monitor ;;
  test)    do_test ;;
  sim)     do_sim ;;
  docs)    do_docs ;;
  clean)   do_clean ;;
  all)     do_all ;;
  help|-h|--help) do_help ;;
  *) bad "Unknown step: $1"; do_help; exit 1 ;;
esac
