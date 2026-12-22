MYOS_LIBSOUP_SMOKE_VERSION="$MYOS_ROOT/target/.myos-libsoup-smoke-version"

# The network libraries' smoke (packages/libsoup-smoke), against mlibc:
# its source, and the whole of what it links: mlibc and libc++, libsoup's
# prefix (GIO's TLS backend among it), GLib, LibreSSL, SQLite; the cc.
myos_libsoup_smoke_version_hash() (
  h="$(
    {
      myos_dep_hash mlibc
      myos_dep_hash libcxx
      myos_dep_hash libsoup
      myos_dep_hash glib
      myos_dep_hash libressl mlibc
      myos_dep_hash sqlite
      find "$(myos_port_dir libsoup-smoke)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
      myos_fn_source myos_mlibc_cflags myos_write_cross_cc _myos_write_cross_driver myos_sh_quote
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_libsoup_smoke_is_current() (
  [ -f "$MYOS_LIBSOUP_SMOKE_VERSION" ] \
    && [ "$(cat "$MYOS_LIBSOUP_SMOKE_VERSION")" = "$(myos_libsoup_smoke_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/libsoup-smoke-mlibc-${arch}-unknown-none" ] || return 1
  done
)
