MYOS_GIT_VERSION="$MYOS_ROOT/target/.myos-git-version"

myos_git_version_hash() (
  h="$(
    {
      myos_dep_hash newlib
      myos_dep_hash zlib
      sha256sum "$(myos_port_dir git)/build.sh"
      sha256sum "$(myos_port_dir git)/prepare.sh"
      sha256sum "$(myos_port_dir git)/fetch.sh"
      sha256sum "$(myos_port_dir git)/versions.env"
      find "$(myos_port_dir git)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_git_elfs_present() (
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/git-${arch}-unknown-none" ] || return 1
  done
)

myos_git_is_current() {
  [ -f "$MYOS_GIT_VERSION" ] \
    && [ "$(cat "$MYOS_GIT_VERSION")" = "$(myos_git_version_hash)" ] \
    || return 1
  myos_git_elfs_present
}
