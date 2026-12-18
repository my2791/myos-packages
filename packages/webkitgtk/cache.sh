# WebKitGTK (packages/webkitgtk), against mlibc: its pins, patches and
# scripts, cairo-pango's pins (its HarfBuzz is built again), and the
# interfaces of what it compiles against (a library port, docs/ports.md
# "Cache keys"): mlibc and libc++, GLib, the image, text and drawing
# libraries, the X libraries and font stack, GTK 3, libsoup (libsoup,
# libxml2, libpsl and nghttp2; not GIO's TLS backend or LibreSSL, which
# only its programs link: issue #664), SQLite; the cross compilers and
# meson helpers. A libc fix rebuilds none of it (#773).
myos_webkitgtk_version_hash() (
  h="$(
    {
      myos_dep_hash mlibc compile
      myos_dep_hash libcxx compile
      myos_dep_hash glib compile
      myos_dep_hash image-libs compile
      myos_dep_hash cairo-pango compile
      myos_dep_hash x11-xft mlibc
      myos_dep_hash gtk3 compile
      myos_dep_hash libsoup compile
      myos_dep_hash sqlite compile
      sha256sum "$MYOS_ROOT/packages/cairo-pango/versions.env"
      find "$(myos_port_dir webkitgtk)" -type f -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
      myos_fn_source myos_mlibc_cflags myos_libcxx_cxxflags myos_write_cross_cc myos_write_cross_cxx \
        _myos_write_cross_driver myos_sh_quote myos_mlibc_meson_cross myos_mlibc_meson_build
    } | myos_hash
  )"
  printf '%s' "$h"
)

# Built an arch at a time (PORT_ARCH_JOBS): a stamp per arch, for the
# arches MYOS_WEBKITGTK_ARCHES lists (all by default).
myos_webkitgtk_is_current() (
  h="$(myos_webkitgtk_version_hash)"
  for arch in ${MYOS_WEBKITGTK_ARCHES:-x86_64 aarch64 riscv64}; do
    stamp="$MYOS_ROOT/target/.myos-webkitgtk-${arch}-version"
    [ -f "$stamp" ] && [ "$(cat "$stamp")" = "$h" ] || return 1
    [ -f "$MYOS_ROOT/target/webkitgtk-mlibc-${arch}/lib/libwebkit2gtk-4.1.a" ] || return 1
  done
)
