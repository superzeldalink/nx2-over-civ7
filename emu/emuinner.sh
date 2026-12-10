#!/bin/bash
# emuinner.sh: what emurun.sh runs inside the sandbox (not for running by hand).
set -u
E=$1; S=$2; HERE=$3; MODE=$4; MOST=$5; GAME=$6; shift 6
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
timeout -s TERM -k 20 "$MOST" "$E/lichii-build/bin/eden-cli" "${ARGS[@]}" -x '*:Info Loader:Debug' "$GAME" 2>&1 | tr -d '\0' > "$E/run/run.log"
echo "the emulator ended: ${PIPESTATUS[0]}" >> "$E/run/run.log"
