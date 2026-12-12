#!/bin/bash
# emurun.sh <null|vk> <seconds> <game file> [NAME=value ...] : a game in the emulator Lichii, on this PC, shut in.
#   null: nothing is drawn (the emulator's "Null" renderer; no graphics card needed, fast)
#   vk:   drawn by the processor (Mesa's lavapipe as the Vulkan device, an X server of memory only): slow, but screenshots work
# Shut in (bubblewrap): no network at all, every file read-only but the emulator's own folder ($E/run) and the folder of the
# socket file; ended after <seconds> at the latest. The emulator's debug server (127.0.0.1:6545 inside) is reached from outside
# through the socket file $S/dbg.sock (sockrelay.py); emumem.py and emucall.py take "unix:$S/dbg.sock".
# The emulator's output: $E/run/run.log. NAME=value: more of the emulator's switches for this run (EDEN_NX2_...).
set -eu
E=${NX2_EMU:-$(cd "$(dirname "$0")/../../.." && pwd)/eglantine}; S=${NX2_EMU_SOCK:-/var/tmp/nx2-emu}
HERE=$(cd "$(dirname "$0")" && pwd)
MODE=$1; SECONDS_MOST=$2; GAME=$(readlink -f "$3"); shift 3
mkdir -p "$S" "$E/run"; chmod 700 "$S"; rm -f "$S/dbg.sock"
# (EMU_BIND_FILE="<file>|<path>": that file read-only at that path inside, over an empty file there; for a game file that can't be
# hard-linked into the emulator's card, which doesn't read through a symbolic link)
EXTRA=()
if [ -n "${EMU_BIND_FILE:-}" ]; then EXTRA=(--ro-bind "${EMU_BIND_FILE%%|*}" "${EMU_BIND_FILE#*|}"); fi
exec bwrap --unshare-net --unshare-ipc --unshare-pid --die-with-parent \
  --ro-bind / / --dev /dev --proc /proc --tmpfs /tmp --bind "$E/run" "$E/run" --bind "$S" "$S" ${EXTRA[@]+"${EXTRA[@]}"} --chdir "$E/run" \
  --setenv XDG_RUNTIME_DIR /tmp/xdg --setenv SDL_AUDIODRIVER dummy --setenv EDEN_NX2_DEBUG_SERVER 127.0.0.1:6545 \
  /bin/bash "$HERE/emuinner.sh" "$E" "$S" "$HERE" "$MODE" "$SECONDS_MOST" "$GAME" "$@"
