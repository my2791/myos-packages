MYOS_GTK3_SMOKE_VERSION="$MYOS_ROOT/target/.myos-gtk3-smoke-version"

# GTK 3's smoke (packages/gtk3-smoke), against mlibc: its source, and the
# whole of what it links: mlibc and libc++, GTK 3's prefix, the text,
# image and X libraries, GLib; the cross compilers.
myos_gtk3_smoke_version_hash() (
  h="$(
    {
      myos_dep_hash mlibc
      myos_dep_hash libcxx
      myos_dep_hash gtk3
      myos_dep_hash cairo-pango
      myos_dep_hash glib
      myos_dep_hash image-libs
      myos_dep_hash x11-xft mlibc
      find "$(myos_port_dir gtk3-smoke)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
      myos_fn_source myos_mlibc_cflags myos_libcxx_cxxflags myos_write_cross_cc myos_write_cross_cxx \
        _myos_write_cross_driver myos_sh_quote myos_mlibc_meson_cross
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_gtk3_smoke_is_current() (
  [ -f "$MYOS_GTK3_SMOKE_VERSION" ] \
    && [ "$(cat "$MYOS_GTK3_SMOKE_VERSION")" = "$(myos_gtk3_smoke_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/gtk3-smoke-mlibc-${arch}-unknown-none" ] || return 1
  done
)
