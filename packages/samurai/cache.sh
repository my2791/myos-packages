MYOS_SAMURAI_VERSION="$MYOS_ROOT/target/.myos-samurai-version"

# samurai (packages/samurai), against mlibc: its pin and scripts, and mlibc.
myos_samurai_version_hash() (
  h="$(
    {
      myos_dep_hash mlibc
      find "$(myos_port_dir samurai)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_samurai_is_current() (
  [ -f "$MYOS_SAMURAI_VERSION" ] \
    && [ "$(cat "$MYOS_SAMURAI_VERSION")" = "$(myos_samurai_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/samurai-${arch}-unknown-none" ] || return 1
  done
)
