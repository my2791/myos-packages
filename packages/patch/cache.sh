MYOS_PATCH_VERSION="$MYOS_ROOT/target/.myos-patch-version"

# patch (packages/patch), against mlibc: its pin and scripts, and mlibc.
myos_patch_version_hash() (
  h="$(
    {
      myos_dep_hash mlibc
      find "$(myos_port_dir patch)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_patch_is_current() (
  [ -f "$MYOS_PATCH_VERSION" ] \
    && [ "$(cat "$MYOS_PATCH_VERSION")" = "$(myos_patch_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/patch-${arch}-unknown-none" ] || return 1
  done
)
