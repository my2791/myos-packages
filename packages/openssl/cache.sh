MYOS_OPENSSL_VERSION="$MYOS_ROOT/target/.myos-openssl-version"

myos_openssl_version_hash() (
  h="$(
    {
      myos_dep_hash newlib
      myos_dep_hash libressl
      find "$(myos_port_dir openssl)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_openssl_is_current() (
  [ -f "$MYOS_OPENSSL_VERSION" ] \
    && [ "$(cat "$MYOS_OPENSSL_VERSION")" = "$(myos_openssl_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/openssl-${arch}-unknown-none" ] || return 1
  done
  [ -f "$MYOS_ROOT/target/openssl-src/openssl.cnf" ] || return 1
)
