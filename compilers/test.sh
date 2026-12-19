#!/bin/sh
# One boot per job. Rebuild tests get separate disks, budgets and RAM.
set -euo pipefail
cd "$(dirname "$0")/work/myos"
arch=${1:?architecture}
group=${2:-disk}
case "$arch" in
  x86_64) board=uefi; export MYOS_X86_ACCEL=kvm ;;
  aarch64|riscv64) board=$arch; [ "$group" = disk ] || exit 2 ;;
  *) exit 2 ;;
esac
skip=alpine-disk
case "$group" in
  disk)
    budget=45
    if [ "$arch" = riscv64 ]; then budget=68; fi
    skip=$skip,self-host,toolchain,toolchain-rust
    expected="llvm_c llvm_cxx llvm_cross llvm_ld llvm_cmake llvm_dev_link rustc_hello rustc_cargo self_module" ;;
  self-host)
    budget=45
    expected="self_sources self_kernel self_libcxx booted_self_built self_built_https self_built_std self_built_rg self_built_dl" ;;
  toolchain) budget=330; expected=self_llvm ;;
  toolchain-rust)
    export MYOS_X86_MEM=12288 MYOS_SCRATCH_GIB=20
    budget=100; expected=self_rustc ;;
  *) exit 2 ;;
esac
export MYOS_CI_REGISTRY_PUSH=false MYOS_RISCV_IOMMU_BARE=1
export MYOS_LLVM_ARCHES="$arch" MYOS_RUSTC_ARCHES="$arch"
for input in tools source "$arch-llvm" "$arch-rustc"; do
  tar --zstd -xf "../$input.tar.zst"
done
./packages/llvm-dev/build.sh
python3 ../../mirror.py select
cargo run -- "$board" test --tags "$group" --skip "$skip" --budget "$budget" 2>&1 | tee ../boot.log
for name in $expected; do
  grep -F "TEST $name PASS" ../boot.log || { echo "Missing guest result for $name" >&2; exit 1; }
done
if [ "$group" = disk ]; then python3 ../../mirror.py export "$arch"; fi
