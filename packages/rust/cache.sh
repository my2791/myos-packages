MYOS_RUST_VERSION="$MYOS_ROOT/target/.myos-rust-version"

# rust copies the sysroot's std and fills in its script: the sysroot and the
# package's files.
myos_rust_version_hash() (
  h="$(
    {
      myos_sysroot_version_hash
      find "$(myos_port_dir rust)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_rust_is_current() (
  [ -f "$MYOS_RUST_VERSION" ] \
    && [ "$(cat "$MYOS_RUST_VERSION")" = "$(myos_rust_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/rust-$arch/bin/custom/rust" ] || return 1
  done
)
