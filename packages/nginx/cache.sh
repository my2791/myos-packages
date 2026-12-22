MYOS_NGINX_VERSION="$MYOS_ROOT/target/.myos-nginx-version"

myos_nginx_version_hash() (
  h="$(
    {
      myos_dep_hash newlib
      myos_dep_hash zlib
      myos_dep_hash pcre2
      myos_dep_hash libressl
      find "$(myos_port_dir nginx)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_nginx_is_current() (
  [ -f "$MYOS_NGINX_VERSION" ] \
    && [ "$(cat "$MYOS_NGINX_VERSION")" = "$(myos_nginx_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/nginx-${arch}-unknown-none" ] || return 1
  done
  [ -f "$MYOS_ROOT/target/nginx-conf/mime.types" ]
)
