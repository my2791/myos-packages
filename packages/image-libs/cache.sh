MYOS_IMAGE_LIBS_VERSION="$MYOS_ROOT/target/.myos-image-libs-version"

# The image libraries (packages/image-libs), against mlibc: their pins and
# scripts, mlibc's interface (a library port), the mlibc builds of zlib and
# the X libraries and the compiler flags.
myos_image_libs_version_hash() (
  h="$(
    {
      myos_dep_hash mlibc compile
      myos_dep_hash zlib mlibc
      myos_dep_hash x11-libs mlibc
      find "$(myos_port_dir image-libs)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
      myos_fn_source myos_mlibc_cflags myos_write_cross_cc _myos_write_cross_driver myos_sh_quote
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_image_libs_is_current() (
  [ -f "$MYOS_IMAGE_LIBS_VERSION" ] \
    && [ "$(cat "$MYOS_IMAGE_LIBS_VERSION")" = "$(myos_image_libs_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/image-libs-mlibc-${arch}/lib/libpixman-1.a" ] || return 1
  done
)
