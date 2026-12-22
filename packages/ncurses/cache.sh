MYOS_NCURSES_VERSION="$MYOS_ROOT/target/.myos-ncurses-version"

myos_ncurses_version_hash() (
  h="$(
    {
      myos_dep_hash newlib
      myos_dep_hash mlibc
      sha256sum "$(myos_port_dir ncurses)/build.sh"
      sha256sum "$(myos_port_dir ncurses)/prepare.sh"
      sha256sum "$(myos_port_dir ncurses)/fetch.sh"
      sha256sum "$(myos_port_dir ncurses)/versions.env"
      find "$(myos_port_dir ncurses)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_ncurses_is_current() (
  [ -f "$MYOS_NCURSES_VERSION" ] \
    && [ "$(cat "$MYOS_NCURSES_VERSION")" = "$(myos_ncurses_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/ncurses-${arch}/lib/libncurses.a" ] || return 1
    [ -f "$MYOS_ROOT/target/ncurses-mlibc-${arch}/lib/libpanel.a" ] || return 1
  done
)
