MYOS_X11_APPS_VERSION="$MYOS_ROOT/target/.myos-x11-apps-version"

myos_x11_apps_version_hash() (
  h="$(
    {
      myos_dep_hash newlib
      myos_dep_hash x11-xft
      find "$(myos_port_dir x11-apps)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_x11_apps_is_current() (
  [ -f "$MYOS_X11_APPS_VERSION" ] \
    && [ "$(cat "$MYOS_X11_APPS_VERSION")" = "$(myos_x11_apps_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/xev-${arch}-unknown-none" ] || return 1
  done
)
