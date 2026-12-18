#!/bin/sh
# Build the common dependencies once. Only pack declared outputs, never source
# or object trees. All jobs use the same path because .pc files contain it.
set -euo pipefail
cd "$(dirname "$0")/../work/myos"
deps=$(./scripts/ports.sh --deps webkitgtk)
mkdir -p target
for dep in newlib $deps; do
  script=$(./scripts/ports.sh --script "$dep")
  "./$script"
done
for dep in newlib $deps; do
  ./scripts/ports.sh --outputs "$dep"
done | sort -u | while read -r path; do
  # The registry creates these records lazily. Recompute them from the
  # restored files, including any dependencies no consumer has read yet.
  case "$path" in target/.myos-*-outputs) continue ;; esac
  printf '%s\n' "$path"
done | tar --zstd -cf ../sdk.tar.zst -T -
