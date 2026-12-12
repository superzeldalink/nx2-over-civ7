#!/bin/bash
# emudrive.sh <out folder> <rounds> <title id> [buttons, default A] : a game in the emulator driven without anyone at it.
# Waits for the emulator's debug server, then each round: the button pressed six times (about 300 frames in all), a screenshot
# (shot-NN.png), and every second round the game's heaps read (look-NN/heaps.txt, by memtest). One line a round in progress.txt.
# Ends after <rounds>, or when the emulator is gone.
set -u
HERE=$(cd "$(dirname "$0")" && pwd); TOP=$(cd "$HERE/../.." && pwd); R=$TOP/nx2-flow/loader/runtime
E=${NX2_EMU:-$(cd "$(dirname "$0")/../../.." && pwd)/eglantine}; S=unix:${NX2_EMU_SOCK:-/var/tmp/nx2-emu}/dbg.sock
OUT=$1; ROUNDS=$2; TITLE=$3; BUTTON=${4:-A}
mkdir -p "$OUT"
gcc -O1 -g -w -DNX2_LOADER -I"$HERE/stubs" -I"$HERE" -I"$R" -DHEAPS_C="\"$R/heaps.c\"" -o "$OUT/memtest" "$HERE/memtest.c" "$R/fit.c" "$R/allocs.c" || exit 1
call() { python3 -I "$HERE/emucall.py" --server "$S" "$@"; }
for k in $(seq 1 120); do call --timeout 5 status > /dev/null 2>&1 && break; sleep 2; done
STEPS='{"steps":[{"buttons":["'$BUTTON'"],"frames":5},{"frames":45},{"buttons":["'$BUTTON'"],"frames":5},{"frames":45},{"buttons":["'$BUTTON'"],"frames":5},{"frames":45},{"buttons":["'$BUTTON'"],"frames":5},{"frames":45},{"buttons":["'$BUTTON'"],"frames":5},{"frames":45},{"buttons":["'$BUTTON'"],"frames":5},{"frames":45}],"timeout_s":280}'
for n in $(seq -w 1 "$ROUNDS"); do
  st=$(call --timeout 20 status 2>/dev/null | tr -d '\n ' ) || { echo "round $n: the emulator doesn't answer: ended" >> "$OUT/progress.txt"; break; }
  pres=$(echo "$st" | sed -n 's/.*"presents":\([0-9]*\).*/\1/p'); up=$(echo "$st" | sed -n 's/.*"uptime_s":\([0-9]*\).*/\1/p')
  call --timeout 300 input_sequence "$STEPS" > "$OUT/input-$n.txt" 2>&1; in=$?
  call --timeout 120 --out "$OUT/shot-$n.png" screenshot '{"height":360}' > "$OUT/shot-$n.txt" 2>&1; sh=$?
  heaps=-
  if [ $((10#$n % 2)) = 0 ]; then
    mkdir -p "$OUT/look-$n"
    NX2_FOLDER="$OUT/look-$n" "$OUT/memtest" --looks 1 --title "$TITLE" python3 -I "$HERE/emumem.py" --server "$S" --log "$E/run/run.log" > "$OUT/look-$n/out.txt" 2>&1
    heaps=$(sed -n 's/^look 1: \([0-9]*\) heaps.*/\1/p' "$OUT/look-$n/out.txt")
    if [ "${EMU_MAPPED:-0}" = 1 ]; then timeout 90 python3 -I "$HERE/emumapped.py" --server "$S" > "$OUT/mapped-$n.txt" 2>&1; fi
    # (EMU_POOLSCAN=1: how much of the texture pool has been written, by poolscan.py, from the heaps just read)
    if [ "${EMU_POOLSCAN:-0}" = 1 ] && [ -f "$OUT/look-$n/heaps.txt" ]; then
      timeout 600 python3 -I "$TOP/adhoc/oot-2026-12-11/poolscan.py" "$S" "$E/run/run.log" "$OUT/look-$n/heaps.txt" > "$OUT/look-$n/pool.txt" 2>&1
    fi
  fi
  echo "round $n: at ${up:-?} s, ${pres:-?} frames shown; input $in, screenshot $sh, heaps ${heaps:-none}" >> "$OUT/progress.txt"
done
echo "done" >> "$OUT/progress.txt"
