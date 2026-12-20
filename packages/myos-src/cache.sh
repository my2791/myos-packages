MYOS_MYOS_SRC_VERSION="$MYOS_ROOT/target/.myos-myos-src-version"

# The source of the system as a package (packages/myos-src): every
# checked-in file is in it, so every one is in its key. (safe.directory:
# git refuses a checkout another user owns, CI's container.)
myos_myos_src_version_hash() (
  h="$(
    cd "$MYOS_ROOT" && git -c safe.directory="$MYOS_ROOT" ls-files -z \
      | xargs -0 sha256sum | myos_hash
  )"
  printf '%s' "$h"
)

myos_myos_src_is_current() {
  [ -f "$MYOS_MYOS_SRC_VERSION" ] \
    && [ "$(cat "$MYOS_MYOS_SRC_VERSION")" = "$(myos_myos_src_version_hash)" ] \
    && [ -f "$MYOS_ROOT/target/myos-src/Cargo.toml" ] \
    && [ -d "$MYOS_ROOT/target/myos-src/vendor" ]
}
