MYOS_DMENU_VERSION="$MYOS_ROOT/target/.myos-dmenu-version"

myos_dmenu_version_hash() (
  h="$(
    {
      myos_dep_hash newlib
      myos_dep_hash x11-xft
      find "$(myos_port_dir dmenu)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_dmenu_is_current() (
  [ -f "$MYOS_DMENU_VERSION" ] \
    && [ "$(cat "$MYOS_DMENU_VERSION")" = "$(myos_dmenu_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/dmenu-${arch}-unknown-none" ] || return 1
    [ -f "$MYOS_ROOT/target/stest-${arch}-unknown-none" ] || return 1
    [ -f "$MYOS_ROOT/target/dmenu-smoke-${arch}-unknown-none" ] || return 1
  done
  [ -f "$MYOS_ROOT/target/dmenu_run" ] && [ -f "$MYOS_ROOT/target/dmenu_path" ]
)
