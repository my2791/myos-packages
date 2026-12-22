MYOS_IMAGE_LIBS_SMOKE_VERSION="$MYOS_ROOT/target/.myos-image-libs-smoke-version"

# The image libraries' smoke (packages/image-libs-smoke), against mlibc:
# its source, and the whole of what it links: mlibc, the image libraries,
# the mlibc builds of zlib and the X libraries; the cc.
myos_image_libs_smoke_version_hash() (
  h="$(
    {
      myos_dep_hash mlibc
      myos_dep_hash image-libs
      myos_dep_hash zlib mlibc
      myos_dep_hash x11-libs mlibc
      find "$(myos_port_dir image-libs-smoke)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
      myos_fn_source myos_mlibc_cflags myos_write_cross_cc _myos_write_cross_driver myos_sh_quote
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_image_libs_smoke_is_current() (
  [ -f "$MYOS_IMAGE_LIBS_SMOKE_VERSION" ] \
    && [ "$(cat "$MYOS_IMAGE_LIBS_SMOKE_VERSION")" = "$(myos_image_libs_smoke_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/image-smoke-mlibc-${arch}-unknown-none" ] || return 1
  done
)
