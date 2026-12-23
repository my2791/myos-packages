MYOS_MAKE_VERSION="$MYOS_ROOT/target/.myos-make-version"

myos_make_version_hash() (
  h="$(
    {
      myos_dep_hash newlib
      find "$(myos_port_dir make)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
      sha256sum "$MYOS_ROOT/ports/sbase/trunctfdf2.c" 2>/dev/null
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_make_is_current() (
  [ -f "$MYOS_MAKE_VERSION" ] \
    && [ "$(cat "$MYOS_MAKE_VERSION")" = "$(myos_make_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/make-${arch}-unknown-none" ] || return 1
  done
)
