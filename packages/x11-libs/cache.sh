MYOS_X11_LIBS_VERSION="$MYOS_ROOT/target/.myos-x11-libs-version"

myos_x11_libs_version_hash() (
  h="$(
    {
      myos_dep_hash newlib
      myos_dep_hash mlibc
      find "$(myos_port_dir x11-libs)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_x11_libs_is_current() (
  [ -f "$MYOS_X11_LIBS_VERSION" ] \
    && [ "$(cat "$MYOS_X11_LIBS_VERSION")" = "$(myos_x11_libs_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/x11-libs-${arch}/lib/x11/lib/libX11.a" ] || return 1
    [ -f "$MYOS_ROOT/target/x11-libs-mlibc-${arch}/lib/x11/lib/libXinerama.a" ] || return 1
    [ -f "$MYOS_ROOT/target/x11-smoke-${arch}-unknown-none" ] || return 1
  done
)
