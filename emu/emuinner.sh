#!/bin/bash
# emuinner.sh: what emurun.sh runs inside the sandbox (not for running by hand).
set -u
E=$1; S=$2; HERE=$3; MODE=$4; MOST=$5; GAME=$6; shift 6
# (a file mounted for this run, emurun.sh's EMU_BIND_FILE: what the sandbox sees there, for the record)
if [ -n "${EMU_BIND_FILE:-}" ]; then stat -c '%s bytes: %n' "${EMU_BIND_FILE#*|}" > "$E/run/bind-check.txt" 2>&1 || true; fi
for kv in "$@"; do export "$kv"; done
mkdir -p /tmp/xdg; chmod 700 /tmp/xdg
# (the emulator saves what a run was started with as its settings: each run starts from the kept copy, if there is one)
[ -f "$E/run/sdl2-config.kept.ini" ] && cp "$E/run/sdl2-config.kept.ini" "$E/run/user/config/sdl2-config.ini"
python3 -I "$HERE/sockrelay.py" "$S/dbg.sock" 6545 &
ARGS=()
if [ "$MODE" = vk ]; then
  Xvfb :7 -screen 0 1920x1080x24 -nolisten tcp -ac > /tmp/xvfb.log 2>&1 &
  for k in 1 2 3 4 5 6 7 8 9 10; do [ -e /tmp/.X11-unix/X7 ] && break; sleep 0.5; done
  export DISPLAY=:7 VK_DRIVER_FILES="$E/gfx/share/vulkan/icd.d/lvp_icd.x86_64.json"
  export VK_ICD_FILENAMES="$VK_DRIVER_FILES"
else
  export SDL_VIDEODRIVER=dummy
  ARGS+=(-n)
fi
if [ -n "${EMU_GDB:-}" ]; then
  # (EMU_GDB=1: under gdb, stopped at the first SIGSEGV with a backtrace: for a crash of the emulator itself while it loads,
  # before any of the program's code runs, when dynarmic's own faults haven't begun)
  timeout -s TERM -k 20 "$MOST" gdb -q -batch -ex 'handle SIGSEGV stop print' -ex run -ex 'bt 30' -ex 'info registers rip' \
    --args "$E/lichii-build/bin/eden-cli" "${ARGS[@]}" -x "${EMU_LOG:-*:Info Loader:Debug}" "$GAME" 2>&1 | tr -d '\0' > "$E/run/run.log"
else
# (the console output kept to 300 MB at most: once an exiting program's thread raised an exception at every instruction and
# the emulator printed a backtrace for each, 18.8 GB in 150 s, and the shared drive was full. Past the cap the emulator is
# ended by the closed pipe.)
timeout -s TERM -k 20 "$MOST" "$E/lichii-build/bin/eden-cli" "${ARGS[@]}" -x "${EMU_LOG:-*:Info Loader:Debug}" "$GAME" 2>&1 | tr -d '\0' | head -c 300000000 > "$E/run/run.log"
fi
echo "the emulator ended: ${PIPESTATUS[0]}" >> "$E/run/run.log"
