MYOS_VIM_VERSION="$MYOS_ROOT/target/.myos-vim-version"

myos_vim_version_hash() (
  h="$(
    {
      myos_dep_hash newlib
      myos_dep_hash ncurses
      sha256sum "$(myos_port_dir vim)/build.sh"
      sha256sum "$(myos_port_dir vim)/prepare.sh"
      sha256sum "$(myos_port_dir vim)/fetch.sh"
      sha256sum "$(myos_port_dir vim)/versions.env"
      find "$(myos_port_dir vim)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_vim_is_current() (
  [ -f "$MYOS_VIM_VERSION" ] \
    && [ "$(cat "$MYOS_VIM_VERSION")" = "$(myos_vim_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/vim-${arch}-unknown-none" ] || return 1
  done
  [ -f "$MYOS_ROOT/target/vim-runtime/defaults.vim" ] || return 1
)
