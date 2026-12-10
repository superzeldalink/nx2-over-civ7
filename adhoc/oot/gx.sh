#!/bin/sh
# gx.sh <dis> <hex address of a string/data>: the places an adrp+add makes that address
dis=$1; t=$2
page=$(printf '%x' $(( 0x$t & ~0xfff ))); low=$(printf '%x' $(( 0x$t & 0xfff )))
grep -A6 -E "adrp	x[0-9]+, 0x$page\$" "$dis" | grep -E "add	x[0-9]+, x[0-9]+, #0x$low\$|adrp" | grep -B1 -E "#0x$low\$" | grep -E "add" | awk -F: '{gsub(/ /,"",$1); print $1}'
