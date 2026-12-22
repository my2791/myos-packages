MYOS_GLIB_VERSION="$MYOS_ROOT/target/.myos-glib-version"

# GLib (packages/glib), against mlibc: its pins and scripts, mlibc's
# interface (a library port: what it compiles against, not the libc it
# never links; docs/ports.md "Cache keys"), the mlibc builds of zlib and
# PCRE2 and the compiler flags. Its programs are glib-tools' (below).
myos_glib_version_hash() (
  h="$(
    {
      myos_dep_hash mlibc compile
      myos_dep_hash zlib mlibc
      myos_dep_hash pcre2 mlibc
      find "$(myos_port_dir glib)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
      # The flags and the cc the build takes.
      myos_fn_source myos_mlibc_cflags myos_mlibc_hosted_cflags myos_write_cross_cc _myos_write_cross_driver myos_sh_quote
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_glib_is_current() (
  [ -f "$MYOS_GLIB_VERSION" ] \
    && [ "$(cat "$MYOS_GLIB_VERSION")" = "$(myos_glib_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/glib-mlibc-${arch}/lib/libgio-2.0.a" ] || return 1
    [ -d "$MYOS_ROOT/target/glib-mlibc-${arch}/lib/gio-tool" ] || return 1
  done
  [ -x "$MYOS_ROOT/target/glib-host/bin/glib-compile-resources" ] \
    && [ -x "$MYOS_ROOT/target/glib-host/bin/glib-mkenums" ] \
    && [ -x "$MYOS_ROOT/target/glib-host/bin/gdbus-codegen" ]
)
