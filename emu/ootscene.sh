#!/bin/bash
# ootscene.sh <out dir> <mod folder or -> [NAME=value ...]: Ocarina of Time in the emulator with the console's memory
# (EDEN_NX2_APP_POOL_MIB=6339) and the given mod as trial-x, the user's newest save loaded (title: A, Continue: A, the newest
# slot: A, Load: A), then frames watched for 60 s after the gameplay scene ("3D TIC"). Prints "scene <s>", the presents at
# the scene and 60 s later, and "moving" or "stuck". The emulator is left running (stop it with emustop.sh).
set -u
HERE=$(cd "$(dirname "$0")" && pwd); TOP=$(cd "$HERE/../.." && pwd)
E=${NX2_EMU:-$(cd "$(dirname "$0")/../../.." && pwd)/eglantine}; OUT=$(mkdir -p "$1" && cd "$1" && pwd); MOD=$2; shift 2
GAME="$TOP/games/The Legend of Zelda Ocarina of Time [0400486024DEC000][v131072].nup"
LD=$E/run/user/load/0400486024DEC000
# (the emulator of a run before is stopped first: files it still has open can't be taken away)
"$HERE/emustop.sh" > /dev/null 2>&1
mkdir -p "$OUT" "$LD"
# (the network drive lets go of the files a stopped emulator held a few seconds later: tried again for up to 30 s)
for k in $(seq 30); do rm -rf "$LD"/trial-* 2> /dev/null; ls -d "$LD"/trial-* > /dev/null 2>&1 || break; sleep 1; done
ls -d "$LD"/trial-* > /dev/null 2>&1 && { echo "the mod folder of a run before couldn't be taken away: $(ls -d "$LD"/trial-*)"; exit 1; }
[ "$MOD" != - ] && cp -r "$MOD" "$LD/trial-x"
("$HERE/emurun.sh" vk 3400 "$GAME" LP_NATIVE_VECTOR_WIDTH=128 EDEN_NX2_APP_POOL_MIB=6339 "$@" > /dev/null 2>&1 &)
st() { timeout 25 python3 -I "$HERE/emucall.py" --server unix:/var/tmp/nx2-emu/dbg.sock --timeout 20 status 2>/dev/null | grep -o '"presents": [0-9]*' | grep -o '[0-9]*'; }
for k in $(seq 1 60); do python3 -I "$HERE/emucall.py" --server unix:/var/tmp/nx2-emu/dbg.sock --timeout 5 status > /dev/null 2>&1 && break; sleep 2; done
L=$E/run/user/log/eden_log.txt
ended() { tr -d '\0' < "$L" | grep -a -q "broke execution\|ExceptionRaised"; }
# (a game that ends, its own abort or a fault, is said at once: the steps below would wait out their timeouts on it)
step() { ended && { echo "the game ended: $(tr -d '\0' < "$L" | grep -a -m1 "SetTerminateResult\|broke execution\|ExceptionRaised" | cut -c1-160)"; exit 2; }; "$HERE/emustep.sh" "$@" > /dev/null; }
step "$OUT/s1.png" wait:900; step "$OUT/s2.png" A wait:120
step "$OUT/s3.png" A wait:120; step "$OUT/s4.png" A wait:30 A wait:150
t0=$SECONDS
until [ $((SECONDS - t0)) -ge 120 ] || tr -d '\0' < "$L" | grep -a -q "3D TIC" || ended; do sleep 2; done
ended && { echo "the game ended before the scene"; exit 2; }
a=$(st); echo "scene after $((SECONDS - t0)) s more; presents $a"
t1=$SECONDS; until [ $((SECONDS - t1)) -ge 60 ]; do sleep 5; done
b=$(st); echo "60 s later: presents $b"
if [ -n "$a" ] && [ -n "$b" ] && [ "$b" -gt $((a + 30)) ]; then echo moving; else echo stuck; fi
# with NX2_LOOK=1: the game's heaps read (memtest, built from the loader's heaps.c) into <out>/look-1, and the texture pool scanned
if [ "${NX2_LOOK:-}" = 1 ]; then
    R=$TOP/nx2-flow/loader/runtime; MT=$OUT/memtest
    [ -x "$MT" ] || gcc -O1 -g -w -DNX2_LOADER -I"$HERE/stubs" -I"$HERE" -I"$R" -DHEAPS_C="\"$R/heaps.c\"" -o "$MT" "$HERE/memtest.c" "$R/fit.c" "$R/allocs.c" || exit 1
    mkdir -p "$OUT/look-1"
    (cd "$OUT" && NX2_FOLDER="$OUT/look-1" timeout 400 "$MT" --looks 1 --title 0400486024dec000 python3 -I "$HERE/emumem.py" --server unix:/var/tmp/nx2-emu/dbg.sock --log "$E/run/run.log" > "$OUT/look-1/out.txt" 2>&1)
    tail -1 "$OUT/look-1/out.txt"
    timeout 580 python3 -I "$TOP/adhoc/oot-2026-12-11/poolscan.py" unix:/var/tmp/nx2-emu/dbg.sock "$E/run/run.log" "$OUT/look-1/heaps.txt"
fi
