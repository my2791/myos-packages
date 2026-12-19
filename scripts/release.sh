#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
for arch in x86_64 aarch64 riscv64; do
  for asset in webkitgtk.tar.zst index.txt packages.txt surf.tar.gz webkitgtk-smoke.tar.gz; do
    test -s "dist/$arch-$asset"
  done
done
version=$(sed -n 's/^WEBKITGTK_VERSION=//p' packages/webkitgtk/versions.env)
tag="webkitgtk-$version-$(git rev-parse --short=12 HEAD)"
cp THIRD_PARTY_NOTICES.md myos.rev dist/
tar -czf dist/licenses.tar.gz LICENSE-APACHE LICENSE-MIT licenses
(cd dist && sha256sum -- * > SHA256SUMS)
gh release create "$tag" dist/* --target "$(git rev-parse HEAD)" \
  --title "WebKitGTK $version and surf ($tag)" \
  --notes "Built against davide-matasci/myos@$(cat myos.rev). Install from an isolated app root on myos:

    get-myos -r /data/browser -m https://github.com/$GITHUB_REPOSITORY/releases/download/$tag tinyx surf
    DISPLAY=:0 run-myos -r /data/browser surf https://example.org/

Start an X server first. See README.md for the smoke test and development archives."
