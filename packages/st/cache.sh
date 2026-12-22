MYOS_ST_VERSION="$MYOS_ROOT/target/.myos-st-version"

myos_st_version_hash() (
  h="$(
    {
      myos_dep_hash newlib
      myos_dep_hash x11-xft
      find "$(myos_port_dir st)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_st_is_current() (
  [ -f "$MYOS_ST_VERSION" ] \
    && [ "$(cat "$MYOS_ST_VERSION")" = "$(myos_st_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/st-${arch}-unknown-none" ] || return 1
    [ -f "$MYOS_ROOT/target/st-smoke-${arch}-unknown-none" ] || return 1
  done
)
