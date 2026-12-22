MYOS_OS_TEST_VERSION="$MYOS_ROOT/target/.myos-os-test-version"

myos_os_test_version_hash() (
  h="$(
    {
      myos_dep_hash newlib
      sha256sum "$(myos_port_dir os-test)/versions.env"
      sha256sum "$(myos_port_dir os-test)/build.sh"
      sha256sum "$(myos_port_dir os-test)/fetch.sh"
      sha256sum "$(myos_port_dir os-test)/prebuild-basic-smoke.sh"
      find "$(myos_port_dir os-test)/overlay" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
      sha256sum "$MYOS_ROOT/ports/sbase/trunctfdf2.c" 2>/dev/null
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_os_test_is_current() (
  [ -f "$MYOS_OS_TEST_VERSION" ] \
    && [ "$(cat "$MYOS_OS_TEST_VERSION")" = "$(myos_os_test_version_hash)" ] \
    || return 1
  [ -f "$MYOS_ROOT/target/os-test-embed/basic/ctype/isalnum.c" ] || return 1
  for arch in x86_64 aarch64 riscv64; do
    marker="$MYOS_ROOT/target/os-test-prebuilt/${arch}/basic/arpa_inet/htons"
    [ -f "$marker" ] || return 1
  done
)
