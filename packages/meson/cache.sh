MYOS_MESON_VERSION="$MYOS_ROOT/target/.myos-meson-version"

# Meson (packages/meson), its source as an app: its pin and scripts.
myos_meson_version_hash() (
  h="$(
    find "$(myos_port_dir meson)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
      | sort -z | xargs -0 sha256sum | myos_hash
  )"
  printf '%s' "$h"
)

myos_meson_is_current() {
  [ -f "$MYOS_MESON_VERSION" ] \
    && [ "$(cat "$MYOS_MESON_VERSION")" = "$(myos_meson_version_hash)" ] \
    && [ -f "$MYOS_ROOT/target/meson/meson.py" ]
}
