MYOS_CAIRO_PANGO_VERSION="$MYOS_ROOT/target/.myos-cairo-pango-version"

# The text and drawing libraries (packages/cairo-pango), against mlibc:
# their pins and scripts, and the interfaces of what they compile against
# (a library port): mlibc, libc++, GLib, the image libraries, the X
# libraries and font stack; the compiler flags.
myos_cairo_pango_version_hash() (
  h="$(
    {
      myos_dep_hash mlibc compile
      myos_dep_hash libcxx compile
      myos_dep_hash glib compile
      myos_dep_hash image-libs compile
      myos_dep_hash x11-xft mlibc
      find "$(myos_port_dir cairo-pango)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
      myos_fn_source myos_mlibc_cflags myos_libcxx_cxxflags myos_write_cross_cc myos_write_cross_cxx \
        _myos_write_cross_driver myos_sh_quote myos_mlibc_meson_cross myos_mlibc_meson_build
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_cairo_pango_is_current() (
  [ -f "$MYOS_CAIRO_PANGO_VERSION" ] \
    && [ "$(cat "$MYOS_CAIRO_PANGO_VERSION")" = "$(myos_cairo_pango_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/cairo-pango-mlibc-${arch}/lib/libpangocairo-1.0.a" ] || return 1
  done
)
