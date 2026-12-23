MYOS_BOTTOM_VERSION="$MYOS_ROOT/target/.myos-bottom-version"

myos_bottom_version_hash() (
  h="$(
    {
      # Rust: the std sysroot, and the myos libc/errno/rustix crates the
      # Rust ports share (packages/coreutils/prepare.sh); C: newlib (btm_smoke,
      # and libgloss behind the libc crate).
      myos_sysroot_version_hash
      myos_dep_hash newlib
      find "$(myos_port_dir bottom)" "$MYOS_ROOT/packages/coreutils/crates/libc" \
        "$MYOS_ROOT/packages/coreutils/crates" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
      sha256sum "$MYOS_ROOT/packages/coreutils/prepare.sh" "$MYOS_ROOT/packages/coreutils/versions.env"
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_bottom_is_current() (
  [ -f "$MYOS_BOTTOM_VERSION" ] \
    && [ "$(cat "$MYOS_BOTTOM_VERSION")" = "$(myos_bottom_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/btm-${arch}-unknown-myos" ] || return 1
    [ -f "$MYOS_ROOT/target/btm-smoke-${arch}-unknown-none" ] || return 1
  done
)
