#!/bin/bash
# emutrial.sh <out folder> <game file> <TITLE ID, capitals> <rounds> <seconds> <name>=<mod folder or -> ... : one run of the game
# in the emulator for each mod given, one after another ("-": no mod: the game as it is, with all the memory it asks for).
# A mod folder holds romfs/ and/or exefs/ as the emulator takes them (user/load/<TITLE ID>/<name>/). For each run:
# <out>/<name>/ with the driver's files (emudrive.sh) and summary.txt: a line a round, how bright each screenshot is, how many
# heaps the game has. All runs with LP_NATIVE_VECTOR_WIDTH=128 (lavapipe stops the program on one of the game's shaders without).
# EMU_ENV="NAME=value ...": more settings for the emulator (e.g. EDEN_NX2_APP_POOL_MIB=6339: the console's memory).
# EMU_MAPPED=1: at each look also the memory mapped (emumapped.py, about 20 s) into <out>/<name>/mapped-NN.txt.
set -u
HERE=$(cd "$(dirname "$0")" && pwd); E=${NX2_EMU:-$(cd "$(dirname "$0")/../../.." && pwd)/eglantine}
OUT=$1; GAME=$2; TITLE=$3; ROUNDS=$4; MOST=$5; shift 5
LOAD="$E/run/user/load/$TITLE"
stop() { pkill -f "[e]muinner.sh"; pkill -f "[l]ichii-build/bin/eden-cli"; pkill -f "[s]ockrelay.py"; pkill -f "[X]vfb :7"; sleep 3; }
for pair in "$@"; do
  name=${pair%%=*}; mod=${pair#*=}
  stop; rm -rf "$LOAD"/trial-*; mkdir -p "$LOAD" "$OUT/$name"
  if [ "$mod" != - ]; then cp -r "$mod" "$LOAD/trial-$name"; fi
  rm -rf "$OUT/$name"/*
  ( "$HERE/emurun.sh" vk "$MOST" "$GAME" LP_NATIVE_VECTOR_WIDTH=128 ${EMU_ENV:-} > /dev/null 2>&1 & )
  "$HERE/emudrive.sh" "$OUT/$name" "$ROUNDS" "$(echo "$TITLE" | tr A-Z a-z)" A > "$OUT/$name/drive.txt" 2>&1
  stop; rm -rf "$LOAD"/trial-*
  tr -d '\0' < "$E/run/user/log/eden_log.txt" | sed 's/\x1b\[[0-9;]*m//g' > "$OUT/$name/eden_log.txt"
  python3 -I "$HERE/emusummary.py" "$OUT/$name" > "$OUT/$name/summary.txt" 2>&1
  echo "== $name"; cat "$OUT/$name/summary.txt"
done
