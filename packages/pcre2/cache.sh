MYOS_PCRE2_VERSION="$MYOS_ROOT/target/.myos-pcre2-version"

myos_pcre2_version_hash() (
  h="$(
    {
      myos_dep_hash newlib
      myos_dep_hash mlibc
      find "$(myos_port_dir pcre2)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_pcre2_is_current() (
  myos_self_host \
    || { [ -f "$MYOS_PCRE2_VERSION" ] \
      && [ "$(cat "$MYOS_PCRE2_VERSION")" = "$(myos_pcre2_version_hash)" ]; } \
    || return 1
  for arch in $MYOS_ARCHES; do
    [ -f "$MYOS_ROOT/target/pcre2-${arch}/lib/libpcre2-8.a" ] || return 1
    myos_self_host || [ -f "$MYOS_ROOT/target/pcre2-mlibc-${arch}/lib/libpcre2-8.a" ] || return 1
  done
)
