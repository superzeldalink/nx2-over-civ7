#!/bin/sh
# dz.sh <bin> <start hex> <end hex>: disassembly of a range, short form
/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump -D -b binary -m aarch64 --start-address=0x$2 --stop-address=0x$3 "$1" | sed -n 's/^ *\([0-9a-f]*\):\t[0-9a-f]\{8\} *\t/\1: /p' | cut -c1-${4:-90}
