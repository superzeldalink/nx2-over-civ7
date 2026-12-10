#!/bin/sh
# Downloads (only) what the nx2-flow loader build needs, into $OUT. No sudo, nothing installed or run.
set -e
OUT=/tmp/claude-1000/s/225278410674/scratchpad/dl
mkdir -p "$OUT"
cd "$OUT"
UA="pacman/6.0.2 (Linux x86_64) libalpm/13.0.2"
fetch_list() { curl -fsSL -A "$UA" "$1" -o "$2"; }
fetch_list https://pkg.devkitpro.org/packages/linux/x86_64/ host.html
fetch_list https://pkg.devkitpro.org/packages/ any.html
latest() {  # $1 index file, $2 package name: the newest file of that package
  grep -oE "\"$2-[0-9][^\"/]*\.pkg\.tar\.(zst|xz)\"" "$1" | tr -d '"' | sort -V | tail -1
}
get() {  # $1 base url, $2 index, $3 package
  f=$(latest "$2" "$3")
  if [ -z "$f" ]; then echo "NOT FOUND: $3"; return 0; fi
  echo "fetching $f"
  curl -fsSL -A "$UA" "$1$f" -o "$f"
}
H=https://pkg.devkitpro.org/packages/linux/x86_64/
A=https://pkg.devkitpro.org/packages/
for p in devkitA64 general-tools switch-tools dkp-toolchain-vars; do get $H host.html $p || get $A any.html $p; done
for p in libnx devkita64-rules switch-mesa switch-libdrm_nouveau devkitpro-keyring; do get $A any.html $p; done
[ -d ounce-devkit ] || git clone --depth 1 https://github.com/ouncebrew/ounce-devkit
ls -la "$OUT"
echo DONE
