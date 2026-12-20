#!/bin/sh
# The development tree is a subset of the LLVM job's outputs. Stage it
# under its own app root without compiling or fetching LLVM again.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
for arch in ${MYOS_LLVM_ARCHES:-x86_64 aarch64 riscv64}; do
  case $arch in x86_64|aarch64|riscv64) ;; *) exit 2 ;; esac
  src="$ROOT/target/llvm-$arch/dev"
  out="$ROOT/target/llvm-dev-$arch"
  test -s "$src/bin/llvm-config"
  rm -rf "$out"
  mkdir -p "$out/tree"
  for d in lib include share; do
    cp -al "$src/$d" "$out/tree/$d" 2>/dev/null || cp -a "$src/$d" "$out/tree/$d"
  done
  cp "$src/bin/llvm-config" "$out/llvm-config"
  chmod +x "$out/llvm-config"
  echo "llvm-dev -> $out"
done
