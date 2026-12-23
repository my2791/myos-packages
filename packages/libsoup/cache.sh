MYOS_LIBSOUP_VERSION="$MYOS_ROOT/target/.myos-libsoup-version"

# The network libraries (packages/libsoup), against mlibc: their pins,
# patch and scripts, and the interfaces of what they compile against (a
# library port): mlibc, libc++, GLib, LibreSSL, SQLite; the cross
# compilers and the meson helpers.
myos_libsoup_version_hash() (
  h="$(
    {
      myos_dep_hash mlibc compile
      myos_dep_hash libcxx compile
      myos_dep_hash glib compile
      myos_dep_hash libressl mlibc
      myos_dep_hash sqlite compile
      find "$(myos_port_dir libsoup)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
      myos_fn_source myos_mlibc_cflags myos_libcxx_cxxflags myos_write_cross_cc myos_write_cross_cxx \
        _myos_write_cross_driver myos_sh_quote myos_mlibc_meson_cross myos_mlibc_meson_build
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_libsoup_is_current() (
  [ -f "$MYOS_LIBSOUP_VERSION" ] \
    && [ "$(cat "$MYOS_LIBSOUP_VERSION")" = "$(myos_libsoup_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/libsoup-mlibc-${arch}/lib/libsoup-3.0.a" ] || return 1
  done
)
