#!/bin/sh
# Use the pinned system's packer and actual in-guest package manager.
set -euo pipefail
cd "$(dirname "$0")/../work/myos"
arch=${1:?architecture}
case $arch in
  x86_64) board=uefi ;;
  aarch64|riscv64) board=$arch ;;
  *) exit 2 ;;
esac
export MYOS_CI_REGISTRY_PUSH=false
tar --zstd -xf ../sdk.tar.zst
tar --zstd -C target -xf "../$arch-apps.tar.zst"
python3 ../../scripts/mirror.py select
./scripts/ports.sh --build-list image | while read -r name script; do
  "./$script"
done
cargo run -- "$board" test --tags webkitgtk,surf --skip alpine-disk --budget 30 2>&1 | tee ../boot.log
for test in webkitgtk surf; do
  grep -F "TEST $test PASS" ../boot.log >/dev/null
done
python3 ../../scripts/mirror.py export "$arch"
