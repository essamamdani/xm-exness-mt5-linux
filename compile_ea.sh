#!/bin/bash
set -euo pipefail

export DISPLAY=:99
export WINEDEBUG=-all
export WINEPREFIX=/home/headless/.wine

source_file=/opt/mt5api/mql5/AccountBridge.mq5
log_file=/opt/mt5api/mql5/AccountBridge.log
binary_file=/opt/mt5api/mql5/AccountBridge.ex5
metaeditor=$(find "$WINEPREFIX/drive_c/Program Files" -type f -iname metaeditor64.exe -print -quit)

if [ -z "$metaeditor" ]; then
    echo "MetaEditor64.exe not found; MT5 build-time installation failed" >&2
    exit 1
fi

rm -f "$log_file" "$binary_file"
Xvfb :99 -screen 0 1024x768x24 -ac >/tmp/xvfb_compile.log 2>&1 &
xvfb_pid=$!
trap 'kill "$xvfb_pid" 2>/dev/null || true' EXIT

for _ in $(seq 1 50); do
    xset q >/dev/null 2>&1 && break
    sleep 0.1
done
xset q >/dev/null 2>&1 || { echo "Xvfb not ready" >&2; exit 1; }

source_windows=$(winepath -w "$source_file")
set +e
timeout --signal=TERM --kill-after=10 120 \
    wine "$metaeditor" "/compile:$source_windows" /log \
    >/tmp/metaeditor_compile.log 2>&1
compile_status=$?
set -e
timeout 10 wineserver -k >/dev/null 2>&1 || true
if [ "$compile_status" -eq 124 ] || [ "$compile_status" -eq 137 ]; then
    echo "MetaEditor compilation timed out" >&2
    exit 1
fi

python3 - "$log_file" <<'PY'
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
if not path.is_file():
    raise SystemExit("MetaEditor did not create a compiler log")
raw = path.read_bytes()
if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
    text = raw.decode("utf-16")
elif b"\x00" in raw:
    text = raw.decode("utf-16-le")
else:
    text = raw.decode("utf-8-sig")
print(text)
match = re.search(r"(\d+) errors?,\s*(\d+) warnings?", text, re.IGNORECASE)
if not match:
    raise SystemExit("MetaEditor compiler summary missing")
if match.groups() != ("0", "0"):
    raise SystemExit("MQL5 compilation failed")
PY

test -s "$binary_file" || { echo "MetaEditor did not create AccountBridge.ex5" >&2; exit 1; }
sha256sum "$source_file" "$binary_file"
