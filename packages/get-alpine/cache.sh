MYOS_GET_ALPINE_VERSION="$MYOS_ROOT/target/.myos-get-alpine-version"

# get-alpine (packages/get-alpine): its source, get-myos's shared pkgtools,
# the build script, and what it links (newlib, zlib).
myos_get_alpine_version_hash() (
  h="$(
    {
      sha256sum "$MYOS_ROOT/linux-compat/alpine.h" "$MYOS_ROOT/packages/get-alpine/get-alpine.c" "$MYOS_ROOT/packages/get-alpine/build.sh" \
        "$MYOS_ROOT/user/get-myos/pkgtools.c" "$MYOS_ROOT/user/get-myos/pkgtools.h"
      myos_dep_hash newlib
      myos_dep_hash zlib
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_get_alpine_is_current() (
  [ -f "$MYOS_GET_ALPINE_VERSION" ] \
    && [ "$(cat "$MYOS_GET_ALPINE_VERSION")" = "$(myos_get_alpine_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/get-alpine-${arch}-unknown-none" ] || return 1
  done
  return 0
)
