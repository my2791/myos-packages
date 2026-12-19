#!/bin/sh
# Each stage starts with a fresh prepared checkout and the archives
# produced by its prerequisites. Keep the same absolute path across jobs.
set -euo pipefail
cd "$(dirname "$0")/work/myos"
stage=${1:?stage}
arch=${2:-}
export MYOS_CI_REGISTRY_PUSH=false
case "$stage" in
  sdk)
    for dep in newlib mlibc libcxx libressl; do
      "./$(./scripts/ports.sh --script "$dep")"
    done
    for dep in newlib mlibc libcxx libressl; do
      ./scripts/ports.sh --outputs "$dep"
    done | grep -v '/\.myos-.*-outputs$' | sort -u | tar --zstd -cf ../sdk.tar.zst -T -
    exit ;;
  source)
    # Before descriptor selection: ship the full indexed tree.
    ./packages/myos-src/build.sh
    tar --zstd -cf ../source.tar.zst target/myos-src
    exit ;;
  tools)
    tar --zstd -xf ../sdk.tar.zst
    python3 ../../mirror.py select
    ./scripts/ports.sh --build-list all | while read -r name script; do
      case "$name" in llvm|llvm-dev|rustc|myos-src) continue ;; esac
      "./$script"
      ./scripts/ports.sh --outputs "$name" >> ../outputs
    done
    # Host-generated output records are optional. Dependencies reconstruct
    # them from the restored files and input stamps when needed.
    sort -u ../outputs | while read -r path; do
      case "$path" in */.myos-*-outputs) continue ;; esac
      if [ -e "$path" ] || [ -L "$path" ]; then echo "$path"; fi
    done | tar --zstd -cf ../tools.tar.zst -T -
    exit ;;
  llvm|rustc) ;;
  *) exit 2 ;;
esac
case "$arch" in x86_64|aarch64|riscv64) ;; *) exit 2 ;; esac
export MYOS_LLVM_ARCHES="$arch" MYOS_RUSTC_ARCHES="$arch"
ROOT=$PWD
. scripts/myos-c-userspace-lib.sh
. "packages/$stage/cache.sh"
archive="../$arch-$stage.tar.zst"
if [ "${3:-}" = key ]; then
  tar --zstd -xf ../sdk.tar.zst
  if [ "$stage" = rustc ]; then
    tar --zstd -xf "../$arch-llvm.tar.zst"
    myos_llvm_is_current || { echo "stale LLVM input" >&2; exit 1; }
  fi
  key=$("myos_${stage}_version_hash")
  echo "$key" | grep -Eq '^[0-9a-f]{64}$' || { echo "unresolved $stage dependencies" >&2; exit 1; }
  echo "key=compiler-v1-$stage-$arch-$key" >> "$GITHUB_OUTPUT"
  exit 0
fi
if [ -f "$archive" ]; then
  tar --zstd -xf "$archive"
else
  "./packages/$stage/build.sh"
fi
"myos_${stage}_is_current" || { echo "invalid $stage output for $arch" >&2; exit 1; }
if [ ! -f "$archive" ]; then
  tar --zstd -cf "$archive" "target/$stage-$arch" "target/.myos-$stage-$arch-version"
fi
