#!/bin/bash
# hostrun.sh <out> <game folder on the card, as staged> <nup> <pool MiB> <rounds> <seconds> [NAME=value ...]
# (pool: the free memory wanted at the loader's start + what the emulator has in use then + the 320 MB of remote memory;
# 7120 gives the console's 6195 MB free, with the 508 MB spare block counted (6747, from before it was, gives 5821 MB))
# A game started by nx2-flow's loader in the emulator, as on the console over Civ VII (kaiHEN): the loader (sd/switch/nx2-flow/
# nx2-game.nro) is the program, with kaiHEN's process description for Civ VII (sd/kaihen/contents/0100c3601518c000/exefs/
# main.npdm), taken as a Switch 2 program, handed a session of ldr:ro as kaiHEN hands it (the emulator's local switches
# EDEN_NX2_HOST_NPDM, EDEN_NX2_HOST_SWITCH2, EDEN_NX2_HOST_RO), and the game named in sdmc:/nx2-flow/next.txt.
# The emulator's card (run/user/sdmc): Games/NUP/<the nup's name> (a hard link), nx2-flow/next.txt, nx2-flow/nospare (kaiHEN's
# spare-page commands aren't there), nx2-flow/<title id>/ a copy of the given folder (its logs come back there).
# Driven as emudrive.sh does (A pressed, screenshots, heaps); <out> gets the driver's files and the loader's folder after.
set -u
HERE=$(cd "$(dirname "$0")" && pwd); TOP=$(cd "$HERE/../.." && pwd)
E=${NX2_EMU:-$(cd "$(dirname "$0")/../../.." && pwd)/eglantine}
OUT=$(mkdir -p "$1" && cd "$1" && pwd); FOLDER=$(readlink -f "$2"); NUP=$(readlink -f "$3"); POOL=$4; ROUNDS=$5; MOST=$6; shift 6
ID=$(basename "$FOLDER"); NAME=$(basename "$NUP")
SD="$E/run/user/sdmc"
# (HOST_NRO: another build of the loader than the card's)
NRO="${HOST_NRO:-$TOP/sd/switch/nx2-flow/nx2-game.nro}"; NPDM="$OUT/host-main.npdm"
# (kaiHEN's description allows cores 0 to 2; the console's kernel gives the process cores 0 to 5 all the same (GetInfo
# CoreMask 3f in the console's log, and the game's thread put on core 5 there): the copy the emulator gets says 0 to 5)
# (kaiHEN 23e59c7 on: the card has no edited main.npdm, only the title's sysres setting; the emulator gets Civ VII's own file
# with that size, as kaiHEN serves it (from kaihen-original/bin/game/main.npdm, the same bytes but that word). An edited file
# on the card, as before, is taken as it is.)
SRC="$TOP/sd/kaihen/contents/0100c3601518c000/exefs/main.npdm"
if [ "$(head -c 4 "$SRC" 2>/dev/null)" != META ]; then
    MB=$(tr -dc 0-9 < "$TOP/sd/kaihen/contents/0100c3601518c000/sysres" 2>/dev/null); MB=${MB:-2}
    python3 -I "$TOP/npdm_sysres.py" "$TOP/kaihen-original/bin/game/main.npdm" "$OUT/host-sysres.npdm" "$MB" > /dev/null || exit 1
    SRC="$OUT/host-sysres.npdm"
fi
python3 -I - "$SRC" "$NPDM" <<'PY' || exit 1
import sys, struct
d = bytearray(open(sys.argv[1], 'rb').read())
assert d[:4] == b'META'
aci, acid = struct.unpack_from('<I', d, 0x70)[0], struct.unpack_from('<I', d, 0x78)[0]
n = 0
for base, at in ((aci, aci + 0x30), (acid, acid + 0x230)):
    ko, ks = struct.unpack_from('<II', d, at)
    for i in range(ks // 4):
        o = base + ko + 4 * i
        v = struct.unpack_from('<I', d, o)[0]
        if v & 0xF == 0x7:
            struct.pack_into('<I', d, o, (v & 0x00FFFFFF) | (5 << 24)); n += 1
assert n == 2, n
open(sys.argv[2], 'wb').write(d)
PY
"$HERE/emustop.sh"
mkdir -p "$SD/Games/NUP" "$SD/nx2-flow"
# (where a hard link is refused (a file of another owner, as OoT's NUP is root's), the file is mounted read-only over an empty one
# inside the emulator's sandbox (emurun.sh's EMU_BIND_FILE): the emulator doesn't read the card's files through a symbolic link)
[ -L "$SD/Games/NUP/$NAME" ] && rm -f "$SD/Games/NUP/$NAME"
if [ ! -e "$SD/Games/NUP/$NAME" ] && ! ln "$NUP" "$SD/Games/NUP/$NAME" 2>/dev/null; then
  : > "$SD/Games/NUP/$NAME" || { echo "the game file couldn't be put on the emulator's card"; exit 1; }
fi
[ "$(stat -c %s "$SD/Games/NUP/$NAME")" = "$(stat -c %s "$NUP")" ] || export EMU_BIND_FILE="$(readlink -f "$NUP")|$SD/Games/NUP/$NAME"
printf 'sdmc:/Games/NUP/%s\n' "$NAME" > "$SD/nx2-flow/next.txt"
# (with EDEN_NX2_HOST_SPARE_MIB among the switches: the console's spare code pages and kaiHEN's commands for them, so the
# loader uses them as on the console; without it, nospare: the loader maps the modules through ldr:ro from its heap)
case " $* " in
  *" EDEN_NX2_HOST_SPARE_MIB="*) rm -f "$SD/nx2-flow/nospare" ;;
  *) printf 'the emulator: kaiHEN is not there (hostrun.sh)\n' > "$SD/nx2-flow/nospare" ;;
esac
rm -f "$SD/nx2-flow/spare-trying"
rm -rf "$SD/nx2-flow/$ID"; cp -r "$FOLDER" "$SD/nx2-flow/$ID"
"$HERE/emurun.sh" vk "$MOST" "$NRO" LP_NATIVE_VECTOR_WIDTH=128 EDEN_NX2_APP_POOL_MIB="$POOL" EDEN_NX2_HOST_NPDM="$NPDM" \
  EDEN_NX2_HOST_SWITCH2=0100c3601518c000 EDEN_NX2_HOST_RO=1 EDEN_NX2_REMOTE_MIB=320 "$@" &
EMU=$!
"$HERE/emudrive.sh" "$OUT" "$ROUNDS" "$ID" > "$OUT/drive.log" 2>&1
wait $EMU
cp -r "$SD/nx2-flow/$ID" "$OUT/folder"
cp "$E/run/run.log" "$OUT/run.log" 2>/dev/null
tr -d '\0' < "$E/run/user/log/eden_log.txt" > "$OUT/eden_log.txt" 2>/dev/null
echo "the loader's log: $OUT/folder/log.txt"; tail -3 "$OUT/folder/log.txt" 2>/dev/null | cut -c1-200
