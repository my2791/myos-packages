MYOS_LIBEDIT_VERSION="$MYOS_ROOT/target/.myos-libedit-version"

# libedit (packages/libedit), against mlibc: its pin and scripts, mlibc's
# interface and the ncurses it compiles against (a library port).
myos_libedit_version_hash() (
  h="$(
    {
      myos_dep_hash mlibc compile
      myos_dep_hash ncurses mlibc
      find "$(myos_port_dir libedit)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_libedit_is_current() (
  [ -f "$MYOS_LIBEDIT_VERSION" ] \
    && [ "$(cat "$MYOS_LIBEDIT_VERSION")" = "$(myos_libedit_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/libedit-mlibc-${arch}/lib/libedit.a" ] || return 1
  done
)
