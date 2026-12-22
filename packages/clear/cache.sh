MYOS_CLEAR_VERSION="$MYOS_ROOT/target/.myos-clear-version"

# clear: ncurses' progs/{clear,clear_cmd,tty_settings}.c linked against the
# ncurses library. No own source pin: fold in the ncurses hash, which already
# covers newlib, the ncurses source and its build.
myos_clear_version_hash() (
  h="$(
    {
      myos_dep_hash ncurses
      find "$(myos_port_dir clear)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_clear_is_current() (
  [ -f "$MYOS_CLEAR_VERSION" ] \
    && [ "$(cat "$MYOS_CLEAR_VERSION")" = "$(myos_clear_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/clear-${arch}-unknown-none" ] || return 1
  done
)
