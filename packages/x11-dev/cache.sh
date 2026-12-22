MYOS_X11_DEV_VERSION="$MYOS_ROOT/target/.myos-x11-dev-version"

myos_x11_dev_version_hash() (
  h="$(
    {
      myos_dep_hash x11-libs
      find "$(myos_port_dir x11-dev)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_x11_dev_is_current() (
  [ -f "$MYOS_X11_DEV_VERSION" ] \
    && [ "$(cat "$MYOS_X11_DEV_VERSION")" = "$(myos_x11_dev_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/x11-dev-${arch}/lib/x11/lib/libX11.a" ] || return 1
  done
)
