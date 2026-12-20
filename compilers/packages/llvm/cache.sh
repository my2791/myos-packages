# LLVM's compiler on myos (packages/llvm), against mlibc and libc++: its
# patches and scripts, the LLVM pin (toolchain/libcxx's: one version in
# the tree), and the whole of mlibc and libc++, which the program links
# and whose development files the package ships; the cross compilers its
# build writes.
myos_llvm_version_hash() (
  h="$(
    {
      myos_dep_hash mlibc
      myos_dep_hash libcxx
      sha256sum "$MYOS_ROOT/toolchain/libcxx/versions.env"
      # Not its tests nor its notes: neither is in what is built, and
      # a rebuild is hours.
      find "$(myos_port_dir llvm)" -type f ! -name test.sh ! -name README.md -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
      myos_fn_source myos_mlibc_cflags myos_libcxx_cxxflags myos_write_cross_cc myos_write_cross_cxx \
        _myos_write_cross_driver myos_sh_quote
    } | myos_hash
  )"
  printf '%s' "$h"
)

# Built an arch at a time (PORT_ARCH_JOBS): a stamp per arch, for the
# arches MYOS_LLVM_ARCHES lists (all by default).
if myos_self_host; then
  MYOS_LLVM_ARCHES="$(uname -m)"
fi
MYOS_LLVM_ARCHES="${MYOS_LLVM_ARCHES:-x86_64 aarch64 riscv64}"
myos_llvm_is_current() (
  h="$(myos_self_host || myos_llvm_version_hash)"
  for arch in $MYOS_LLVM_ARCHES; do
    stamp="$MYOS_ROOT/target/.myos-llvm-${arch}-version"
    myos_self_host || { [ -f "$stamp" ] && [ "$(cat "$stamp")" = "$h" ]; } || return 1
    [ -s "$MYOS_ROOT/target/llvm-${arch}/bin/llvm" ] || return 1
    [ -x "$MYOS_ROOT/target/llvm-${arch}/dev/bin/llvm-config" ] || return 1
    [ -s "$MYOS_ROOT/target/llvm-${arch}/dev/lib/libLLVMCore.a" ] || return 1
  done
)
