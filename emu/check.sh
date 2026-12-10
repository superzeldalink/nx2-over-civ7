#!/bin/bash
# check.sh <work folder> <seed> <MB mapped when first refused> : one whole round on the PC, with the game's own heap code in the emulator.
#   1. the game's heaps at full size with the table that runs (step 1), and a made-up course of taking and giving back   (closedloop.py make)
#   2. the loader's reader over them, and its table for the next start                                            (readtest: heaps.c, fit.c)
#   3. the reader's figures against the game's own answers; the loader's table against fit.py's, byte for byte
#   4. the same course again with the fitted table                                                                (closedloop.py replay)
# Needs: the game's main image (unnso.py) as $MAIN, python3 with unicorn, gcc.
set -e
HERE=$(cd "$(dirname "$0")" && pwd); TOP=$(cd "$HERE/../.." && pwd); R=$TOP/nx2-flow/loader/runtime
W=$1; SEED=$2; MAPPED=$3
MAIN=${MAIN:-/tmp/claude-1000/s/225278410674/scratchpad/oot/out/main.bin}
TABLE=$TOP/oot-heapdef/step1/heapdef.byml; ORDER=$TOP/oot-heapdef/module-order.json; TOLD=7654
mkdir -p "$W"; rm -rf "$W/loop" "$W/card"; mkdir -p "$W/loop" "$W/card/game" "$W/card/mods"
gcc -O1 -g -w -DNX2_LOADER -I"$HERE/stubs" -I"$HERE" -I"$R" -DHEAPS_C="\"$R/heaps.c\"" -o "$W/readtest" "$HERE/readtest.c" "$R/fit.c" "$R/allocs.c"
python3 "$HERE/closedloop.py" make "$MAIN" "$TABLE" "$ORDER" $TOLD "$W/loop" "$SEED" | tail -2
NX2_FOLDER="$W/card/game" "$W/readtest" "$MAIN" "$W/loop/misc.bin" "$TABLE" "$W/card/mods" "$MAPPED" "$W/loop/arena-0.bin" "$W/loop/arena-1.bin" "$W/loop/arena-2.bin" | grep '^\[fit\]' | cut -c1-260
rm -f "$W"/loop/arena-*.bin
python3 -I - "$TOP" "$W" $TOLD <<'P'
import json, sys
top, w, told = sys.argv[1], sys.argv[2], int(sys.argv[3])
sys.path.insert(0, top + '/nx2-fit')
import fit, heapdef
t = json.load(open(w + '/loop/truth.json'))
head, rows = fit.measured(w + '/card/game/heaps.txt')
by = dict((r['at'], r) for r in rows)
bad = [n for n, h in t['heaps'].items() if not (by.get(h['at']) and by[h['at']]['name'] == n and by[h['at']]['size'] == h['size'] and by[h['at']]['free_now'] == h['free'] and by[h['at']]['hole_now'] == h['largest'])]
print('the reader against the game\'s own answers: %d heaps, %s' % (len(t['heaps']), 'ALL THE SAME' if not bad and len(rows) == len(t['heaps']) else 'DIFFERENT: %s' % bad))
raw = open(top + '/oot-heapdef/step1/heapdef.byml', 'rb').read()
cur = heapdef.table(raw)
said = []
new, new_told = fit.fit(cur, cur, told, [w + '/card/game/heaps.txt'], say=said.append, take='needed')
table = heapdef.with_sizes(raw, dict((n, kb) for n, kb in new.items() if kb and kb > 0))
same = open(w + '/card/game/fit-next.zs', 'rb').read() == heapdef.packed(table)
note = dict(l.split(' ', 1) for l in open(w + '/card/game/fit-next.txt').read().split('\n') if ' ' in l and not l.startswith('#'))
print('the loader\'s table against fit.py\'s: %s; told %d (the loader: %s); %s' % ('THE SAME BYTES' if same else 'DIFFERENT', new_told, note['told'], 'took ' + note['took']))
open(w + '/card/fitted.byml', 'wb').write(table)
open(w + '/card/told', 'w').write(note['told'])
if bad or not same or int(note['told']) != new_told: sys.exit(1)
P
python3 "$HERE/closedloop.py" replay "$MAIN" "$W/card/fitted.byml" "$ORDER" "$(cat "$W/card/told")" "$W/loop" | tail -12
