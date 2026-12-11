#!/bin/bash
# emustop.sh: ends the emulator run started by emurun.sh (its own processes only), and waits until they are gone.
pkill -f "[l]ichii-build/bin/eden-cli -x"; sleep 3
for p in $(pgrep -f "[e]muinner.sh|[X]vfb :7 |[s]ockrelay.py"); do kill $p 2>/dev/null; done
for k in $(seq 1 20); do pgrep -f "[l]ichii-build/bin/eden-cli" > /dev/null || exit 0; sleep 1; done
