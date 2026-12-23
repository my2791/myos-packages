MYOS_GTK3_VERSION="$MYOS_ROOT/target/.myos-gtk3-version"

# GTK 3 and ATK (packages/gtk3), against mlibc: their pins, patch and
# scripts, and the interfaces of what they compile against (a library
# port): mlibc, libc++, GLib, the image, text and drawing libraries, the
# X libraries and font stack.
myos_gtk3_version_hash() (
  h="$(
    {
      myos_dep_hash mlibc compile
      myos_dep_hash libcxx compile
      myos_dep_hash glib compile
      myos_dep_hash image-libs compile
      myos_dep_hash cairo-pango compile
      myos_dep_hash x11-xft mlibc
      find "$(myos_port_dir gtk3)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_gtk3_is_current() (
  [ -f "$MYOS_GTK3_VERSION" ] \
    && [ "$(cat "$MYOS_GTK3_VERSION")" = "$(myos_gtk3_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/gtk3-mlibc-${arch}/lib/libgtk-3.a" ] || return 1
  done
)
