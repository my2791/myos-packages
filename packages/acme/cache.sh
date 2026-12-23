MYOS_ACME_VERSION="$MYOS_ROOT/target/.myos-acme-version"

# acme is a shell script: no toolchain in its hash.
myos_acme_version_hash() (
  h="$(
    find "$(myos_port_dir acme)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name acme-server.py ! -name extended.toml -print0 2>/dev/null \
      | sort -z | xargs -0 sha256sum | myos_hash
  )"
  printf '%s' "$h"
)

myos_acme_is_current() {
  [ -f "$MYOS_ACME_VERSION" ] \
    && [ "$(cat "$MYOS_ACME_VERSION")" = "$(myos_acme_version_hash)" ] \
    || return 1
  [ -f "$MYOS_ROOT/target/acme-app/lib/acme/acme.sh" ] && [ -f "$MYOS_ROOT/target/acme-app/bin/custom/acme" ]
}
