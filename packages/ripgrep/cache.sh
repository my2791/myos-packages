MYOS_RIPGREP_VERSION="$MYOS_ROOT/target/.myos-ripgrep-version"

myos_ripgrep_version_hash() (
  h="$(
    {
      sha256sum "$MYOS_ROOT/packages/ripgrep/build.sh"
      sha256sum "$MYOS_ROOT/packages/ripgrep/prepare.sh"
      sha256sum "$MYOS_ROOT/packages/ripgrep/fetch.sh"
      sha256sum "$MYOS_ROOT/packages/ripgrep/versions.env"
      sha256sum "$MYOS_ROOT/packages/ripgrep/cargo-config.toml"
      find "$MYOS_ROOT/packages/ripgrep" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
      myos_sysroot_version_hash
      myos_dep_hash newlib
      myos_dep_hash pcre2
      sha256sum "$MYOS_ROOT/packages/coreutils/prepare.sh" "$MYOS_ROOT/packages/coreutils/versions.env"
      find "$MYOS_ROOT/packages/coreutils/crates" -type f -print0 | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_ripgrep_is_current() (
  myos_self_host \
    || { [ -f "$MYOS_RIPGREP_VERSION" ] \
      && [ "$(cat "$MYOS_RIPGREP_VERSION")" = "$(myos_ripgrep_version_hash)" ]; } \
    || return 1
  for arch in $MYOS_ARCHES; do
    triple="${arch}-unknown-myos"
    [ -f "$MYOS_ROOT/target/rg-${triple}" ] || return 1
  done
)
