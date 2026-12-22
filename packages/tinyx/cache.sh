MYOS_TINYX_VERSION="$MYOS_ROOT/target/.myos-tinyx-version"

myos_tinyx_version_hash() (
  h="$(
    {
      myos_dep_hash newlib
      myos_dep_hash x11-libs
      myos_dep_hash zlib
      find "$(myos_port_dir tinyx)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_tinyx_is_current() (
  [ -f "$MYOS_TINYX_VERSION" ] \
    && [ "$(cat "$MYOS_TINYX_VERSION")" = "$(myos_tinyx_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/xfbdev-${arch}-unknown-none" ] || return 1
    [ -f "$MYOS_ROOT/target/tinyx-smoke-${arch}-unknown-none" ] || return 1
    [ -f "$MYOS_ROOT/target/startx-${arch}-unknown-none" ] || return 1
  done
)
