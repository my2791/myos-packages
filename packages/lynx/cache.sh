MYOS_LYNX_VERSION="$MYOS_ROOT/target/.myos-lynx-version"

myos_lynx_version_hash() (
  h="$(
    {
      myos_dep_hash newlib
      myos_dep_hash ncurses
      # versions.env content hashed below
      # shellcheck source=ports/lynx/versions.env
      # LYNX_VERSION may be unset when called from registry; hash the env file.
      sha256sum "$(myos_port_dir lynx)/versions.env"
      sha256sum "$(myos_port_dir lynx)/build.sh"
      sha256sum "$(myos_port_dir lynx)/prepare.sh"
      sha256sum "$(myos_port_dir lynx)/fetch.sh"
      # LibreSSL is a lynx build dependency: its inputs, not its build
      # stamp, which a job that only pulls the artifacts lacks.
      myos_dep_hash libressl
      find "$(myos_port_dir lynx)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_lynx_is_current() (
  [ -f "$MYOS_LYNX_VERSION" ] \
    && [ "$(cat "$MYOS_LYNX_VERSION")" = "$(myos_lynx_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/lynx-${arch}-unknown-none" ] || return 1
  done
)
