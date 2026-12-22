MYOS_LUA_VERSION="$MYOS_ROOT/target/.myos-lua-version"

myos_lua_version_hash() (
  h="$(
    {
      myos_dep_hash newlib
      sha256sum "$(myos_port_dir lua)/versions.env"
      sha256sum "$(myos_port_dir lua)/build.sh"
      sha256sum "$(myos_port_dir lua)/fetch.sh"
      find "$(myos_port_dir lua)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_lua_is_current() (
  [ -f "$MYOS_LUA_VERSION" ] \
    && [ "$(cat "$MYOS_LUA_VERSION")" = "$(myos_lua_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/lua-${arch}-unknown-none" ] || return 1
  done
)
