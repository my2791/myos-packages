MYOS_PYTHON_VERSION="$MYOS_ROOT/target/.myos-python-version"

# CPython (packages/python), against mlibc: its sysroot's hash, zlib's pin
# (the module's zlib is built from that source), the libraries of its other
# modules (LibreSSL, ncurses, SQLite, libedit) and the port's files.
myos_python_version_hash() (
  h="$(
    {
      myos_dep_hash mlibc
      sha256sum "$(myos_port_dir zlib)/versions.env"
      myos_dep_hash libressl mlibc
      myos_dep_hash ncurses mlibc
      myos_dep_hash sqlite
      myos_dep_hash libedit
      find "$(myos_port_dir python)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_python_outputs_present() (
  for arch in x86_64 aarch64 riscv64; do
    [ -x "$MYOS_ROOT/target/python-${arch}/usr/bin/python3.13" ] || return 1
  done
)

myos_python_is_current() {
  [ -f "$MYOS_PYTHON_VERSION" ] \
    && [ "$(cat "$MYOS_PYTHON_VERSION")" = "$(myos_python_version_hash)" ] \
    && myos_python_outputs_present
}
