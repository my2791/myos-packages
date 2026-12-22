MYOS_CAIRO_PANGO_SMOKE_VERSION="$MYOS_ROOT/target/.myos-cairo-pango-smoke-version"

# The text and drawing libraries' smoke (packages/cairo-pango-smoke),
# against mlibc: its source, and the whole of what it links: mlibc and
# libc++, cairo-pango's prefix, GLib, the image libraries, the X libraries
# and font stack; the cross compilers.
myos_cairo_pango_smoke_version_hash() (
  h="$(
    {
      myos_dep_hash mlibc
      myos_dep_hash libcxx
      myos_dep_hash cairo-pango
      myos_dep_hash glib
      myos_dep_hash image-libs
      myos_dep_hash x11-xft mlibc
      find "$(myos_port_dir cairo-pango-smoke)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
      myos_fn_source myos_mlibc_cflags myos_libcxx_cxxflags myos_write_cross_cc myos_write_cross_cxx \
        _myos_write_cross_driver myos_sh_quote myos_mlibc_meson_cross
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_cairo_pango_smoke_is_current() (
  [ -f "$MYOS_CAIRO_PANGO_SMOKE_VERSION" ] \
    && [ "$(cat "$MYOS_CAIRO_PANGO_SMOKE_VERSION")" = "$(myos_cairo_pango_smoke_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/cairo-pango-smoke-mlibc-${arch}-unknown-none" ] || return 1
  done
)
