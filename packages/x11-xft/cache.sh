MYOS_X11_XFT_VERSION="$MYOS_ROOT/target/.myos-x11-xft-version"

myos_x11_xft_version_hash() (
  h="$(
    {
      myos_dep_hash newlib
      myos_dep_hash x11-libs
      find "$(myos_port_dir x11-xft)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_x11_xft_is_current() (
  [ -f "$MYOS_X11_XFT_VERSION" ] \
    && [ "$(cat "$MYOS_X11_XFT_VERSION")" = "$(myos_x11_xft_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/x11-xft-${arch}/lib/x11/lib/libXft.a" ] || return 1
    [ -f "$MYOS_ROOT/target/x11-xft-mlibc-${arch}/lib/x11/lib/libXft.a" ] || return 1
    [ -f "$MYOS_ROOT/target/xft-smoke-${arch}-unknown-none" ] || return 1
    [ -f "$MYOS_ROOT/target/fc-match-${arch}-unknown-none" ] || return 1
  done
)
