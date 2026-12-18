#!/bin/sh
set -euo pipefail
cd "$(dirname "$0")/../work/myos"
arch=${1:?architecture}
case $arch in x86_64|aarch64|riscv64) ;; *) exit 2 ;; esac
export MYOS_WEBKITGTK_ARCHES="$arch"
tar --zstd -xf ../sdk.tar.zst
./packages/webkitgtk/build.sh
./packages/webkitgtk-smoke/build.sh
./packages/surf/build.sh

# The development prefix is a separate release asset. The guest only
# needs the linked executables and ICU data, never the static archives.
prefix=webkitgtk-mlibc-$arch
test -s "target/$prefix/lib/libwebkit2gtk-4.1.a"
tar -C target --zstd -cf "../$arch-webkitgtk.tar.zst" "$prefix"
tar -C target --zstd -cf "../$arch-apps.tar.zst" \
  "webkitgtk-smoke-mlibc-$arch-unknown-none" "surf-mlibc-$arch-unknown-none" \
  "surf-check-mlibc-$arch-unknown-none" "$prefix/share/icu-data"
