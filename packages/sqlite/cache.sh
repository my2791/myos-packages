MYOS_SQLITE_VERSION="$MYOS_ROOT/target/.myos-sqlite-version"

# SQLite (packages/sqlite), against mlibc: its pin and scripts, and mlibc.
# SQLite (packages/sqlite), against mlibc: its pin and scripts, and
# mlibc's interface (a library port).
myos_sqlite_version_hash() (
  h="$(
    {
      myos_dep_hash mlibc compile
      find "$(myos_port_dir sqlite)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_sqlite_is_current() (
  [ -f "$MYOS_SQLITE_VERSION" ] \
    && [ "$(cat "$MYOS_SQLITE_VERSION")" = "$(myos_sqlite_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/sqlite-mlibc-${arch}/lib/libsqlite3.a" ] || return 1
  done
)
