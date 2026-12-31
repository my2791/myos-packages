#!/bin/sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
# shellcheck source=scripts/myos-c-userspace-lib.sh
. "$ROOT/scripts/myos-c-userspace-lib.sh"
"$ROOT/packages/x11-libs/build.sh"
export PATH="$ROOT/target/newlib-bin:$PATH"
headers="$ROOT/packages/x11-libs"
for arch in $MYOS_ARCHES; do
  cc="$ROOT/target/x11-smoke-$arch-cc"
  prefix="$ROOT/target/x11-libs-$arch/lib/x11"
  PORT_LIBC=newlib myos_write_cross_cc "$arch" "$cc" -I"$headers/include" -include "$headers/myos_compat.h"
  "$cc" -O2 -Wall -Wextra -I"$prefix/include" "$HERE/x11_smoke.c" \
    -o "$ROOT/target/x11-smoke-${arch}-unknown-none" -L"$prefix/lib" -lX11 -lxcb -lXau
done
