MYOS_X11_FONTS_VERSION="$MYOS_ROOT/target/.myos-x11-fonts-version"

myos_x11_fonts_version_hash() (
  h="$(
    find "$(myos_port_dir x11-fonts)" -type f ! -name test.sh ! -name README.md ! -name host.sh ! -name extended.toml -print0 2>/dev/null \
      | sort -z | xargs -0 sha256sum | myos_hash
  )"
  printf '%s' "$h"
)

myos_x11_fonts_is_current() {
  [ -f "$MYOS_X11_FONTS_VERSION" ] \
    && [ "$(cat "$MYOS_X11_FONTS_VERSION")" = "$(myos_x11_fonts_version_hash)" ] \
    && [ -f "$MYOS_ROOT/target/x11-fonts/DejaVuSansMono.ttf" ]
}
