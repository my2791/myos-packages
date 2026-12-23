MYOS_COREUTILS_VERSION="$MYOS_ROOT/target/.myos-coreutils-version"
MYOS_COREUTILS_MANIFEST="$MYOS_ROOT/target/coreutils-manifest-x86_64.txt"

myos_coreutils_version_hash() (
  h="$(
    {
      # uutils links libstd from the myos sysroot: abi.rs etc. must bust this stamp
      # (d72287e a2=0 fix was skipped in CI: "uutils coreutils up to date").
      myos_sysroot_version_hash
      sha256sum "$MYOS_ROOT/packages/coreutils/build-uutils.sh"
      sha256sum "$MYOS_ROOT/packages/coreutils/build.sh"
      sha256sum "$MYOS_ROOT/packages/coreutils/prepare.sh"
      sha256sum "$MYOS_ROOT/packages/coreutils/versions.env"
      find "$MYOS_ROOT/packages/coreutils" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
      find "$MYOS_ROOT/packages/coreutils/crates/libc" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
      sha256sum "$MYOS_ROOT/packages/coreutils/bins.txt"
      sha256sum "$MYOS_ROOT/packages/coreutils/cargo-config.toml"
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_coreutils_manifest_count() (
  manifest="$1"
  [ -f "$manifest" ] || return 1
  wc -l <"$manifest" | tr -d ' '
)

myos_coreutils_is_current() (
  [ -f "$MYOS_COREUTILS_VERSION" ] \
    && [ "$(cat "$MYOS_COREUTILS_VERSION")" = "$(myos_coreutils_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    triple="${arch}-unknown-myos"
    manifest="$MYOS_ROOT/target/coreutils-manifest-${arch}.txt"
    count="$(myos_coreutils_manifest_count "$manifest")" || return 1
    expected="$(myos_bins_txt_count "$MYOS_ROOT/packages/coreutils/bins.txt")" || return 1
    if [ "$count" -lt "$expected" ]; then
      return 1
    fi
    [ -f "$MYOS_ROOT/target/coreutils-${triple}" ] || return 1
  done
)
