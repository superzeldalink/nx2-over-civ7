#!/bin/bash
# emustep.sh <out.png> [<button> ...] : by hand, one step: each button given pressed once (5 frames held, then 40 frames),
# "wait:<frames>" waits that many frames, then a screenshot to <out.png> and one line: uptime, frames shown.
# (For driving the emulator a step at a time and looking at each picture.)
HERE=$(cd "$(dirname "$0")" && pwd); S=unix:${NX2_EMU_SOCK:-/var/tmp/nx2-emu}/dbg.sock
OUT=$1; shift
call() { python3 -I "$HERE/emucall.py" --server "$S" "$@"; }
steps=""
for b in "$@"; do
  case $b in
    wait:*) steps="$steps{\"frames\":${b#wait:}},";;
    *) steps="$steps{\"buttons\":[\"$b\"],\"frames\":5},{\"frames\":40},";;
  esac
done
if [ -n "$steps" ]; then call --timeout 300 input_sequence "{\"steps\":[${steps%,}],\"timeout_s\":280}" > /dev/null 2>&1 || echo "input: no answer"; fi
call --timeout 120 --out "$OUT" screenshot '{"height":360}' > /dev/null 2>&1 || echo "screenshot: no answer"
call --timeout 20 status 2>/dev/null | tr -d '\n ' | sed -n 's/.*"presents":\([0-9]*\).*"uptime_s":\([0-9.]*\).*/frames \1, at \2 s/p'
