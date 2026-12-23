MYOS_GLIB_TOOLS_VERSION="$MYOS_ROOT/target/.myos-glib-tools-version"

# GLib's programs (packages/glib-tools), against mlibc: its sources, and
# the whole of what they link: mlibc, GLib's prefix (gio's objects among
# it), the mlibc builds of zlib and PCRE2; the cc.
myos_glib_tools_version_hash() (
  h="$(
    {
      myos_dep_hash mlibc
      myos_dep_hash glib
      myos_dep_hash zlib mlibc
      myos_dep_hash pcre2 mlibc
      find "$(myos_port_dir glib-tools)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
      myos_fn_source myos_mlibc_cflags myos_write_cross_cc _myos_write_cross_driver myos_sh_quote
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_glib_tools_is_current() (
  [ -f "$MYOS_GLIB_TOOLS_VERSION" ] \
    && [ "$(cat "$MYOS_GLIB_TOOLS_VERSION")" = "$(myos_glib_tools_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/glib-smoke-mlibc-${arch}-unknown-none" ] || return 1
    [ -f "$MYOS_ROOT/target/gio-mlibc-${arch}-unknown-none" ] || return 1
  done
)
