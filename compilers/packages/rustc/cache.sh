. "$ROOT/packages/llvm/cache.sh"
# The Rust compiler and cargo for myos (packages/rustc): the pinned
# nightly (its source is that nightly's tarball), the port's pin, patches
# and scripts, the std's sources (its wiring is applied to the compiler's
# library/ and its libc patch to the vendored crate), and the whole of
# what the programs link: mlibc, libc++, LibreSSL and the llvm port's
# LLVM libraries; the cross compilers its build writes.
myos_rustc_version_hash() (
  h="$(
    {
      myos_dep_hash mlibc
      myos_dep_hash libcxx
      myos_dep_hash libressl mlibc
      # The OS's generic dependency helper expects all three LLVM
      # outputs. CI supplies only the library for this target.
      llvm_key=$(myos_llvm_version_hash)
      for target in $MYOS_RUSTC_ARCHES; do
        if digest=$(myos_piece_output_hash "llvm:$target" "$llvm_key"); then
          echo "outputs:llvm:$target:$digest"
        else
          echo "dep-hash-unknown:llvm:$target"
        fi
      done
      myos_sysroot_version_hash
      sha256sum "$MYOS_ROOT/rust-toolchain.toml"
      # Not its tests nor its notes: neither is in what is built, and
      # a rebuild is hours.
      find "$(myos_port_dir rustc)" -type f ! -name test.sh ! -name README.md -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
      myos_fn_source myos_mlibc_cflags myos_libcxx_cxxflags myos_write_cross_cc myos_write_cross_cxx \
        _myos_write_cross_driver myos_sh_quote
    } | myos_hash
  )"
  printf '%s' "$h"
)

# Built an arch at a time (PORT_ARCH_JOBS): a stamp per arch, for the
# arches MYOS_RUSTC_ARCHES lists (all by default).
if myos_self_host; then
  MYOS_RUSTC_ARCHES="$(uname -m)"
fi
MYOS_RUSTC_ARCHES="${MYOS_RUSTC_ARCHES:-x86_64 aarch64 riscv64}"
myos_rustc_is_current() (
  h="$(myos_self_host || myos_rustc_version_hash)"
  for arch in $MYOS_RUSTC_ARCHES; do
    stamp="$MYOS_ROOT/target/.myos-rustc-${arch}-version"
    myos_self_host || { [ -f "$stamp" ] && [ "$(cat "$stamp")" = "$h" ]; } || return 1
    [ -f "$MYOS_ROOT/target/rustc-${arch}/bin/rustc" ] || return 1
    # No cargo from a build on myos yet (packages/rustc/build.sh).
    myos_self_host || [ -f "$MYOS_ROOT/target/rustc-${arch}/bin/cargo" ] || return 1
  done
)
