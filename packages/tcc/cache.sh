MYOS_TCC_VERSION="$MYOS_ROOT/target/.myos-tcc-version"

myos_tcc_version_hash() (
  h="$(
    {
      myos_dep_hash newlib
      sha256sum "$(myos_port_dir tcc)/build.sh"
      sha256sum "$(myos_port_dir tcc)/prepare.sh"
      sha256sum "$(myos_port_dir tcc)/fetch.sh"
      sha256sum "$(myos_port_dir tcc)/versions.env"
      find "$(myos_port_dir tcc)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
      sha256sum "$MYOS_ROOT/ports/sbase/trunctfdf2.c" 2>/dev/null
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_tcc_is_current() (
  [ -f "$MYOS_TCC_VERSION" ] \
    && [ "$(cat "$MYOS_TCC_VERSION")" = "$(myos_tcc_version_hash)" ] \
    && [ -f "$MYOS_ROOT/target/tcc-include/stddef.h" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    triple="${arch}-unknown-myos"
    [ -f "$MYOS_ROOT/target/tcc-${triple}" ] || return 1
    [ -f "$MYOS_ROOT/target/libtcc1-${triple}.a" ] || return 1
  done
)
