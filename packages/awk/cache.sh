MYOS_AWK_VERSION="$MYOS_ROOT/target/.myos-awk-version"

# awk (packages/awk): its pin and scripts, and newlib.
myos_awk_version_hash() (
  h="$(
    {
      myos_dep_hash newlib
      find "$(myos_port_dir awk)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_awk_is_current() (
  [ -f "$MYOS_AWK_VERSION" ] \
    && [ "$(cat "$MYOS_AWK_VERSION")" = "$(myos_awk_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/awk-${arch}-unknown-none" ] || return 1
  done
)
