#!/bin/sh
set -eu
cd "$(dirname "$0")"
for arch in x86_64 aarch64 riscv64; do
  test -s "dist/$arch-index.txt"
  test -s "dist/$arch-packages.txt"
  for name in llvm llvm-dev rustc myos-src; do
    grep -Fxq "$name" "dist/$arch-packages.txt"
  done
  while read -r name; do test -s "dist/$arch-$name.tar.gz"; done < "dist/$arch-packages.txt"
done
. packages/rustc/versions.env
sha=$(git rev-parse HEAD)
tag="compilers-$RUST_NIGHTLY-$(git rev-parse --short=12 HEAD)"
cp THIRD_PARTY_NOTICES.md myos.rev dist/
tar -C .. -czf dist/licenses.tar.gz LICENSE-APACHE LICENSE-MIT licenses
(cd dist && sha256sum -- * > SHA256SUMS)
gh release create "$tag" dist/* --target "$sha" --latest=false \
  --title "Native LLVM and Rust ($tag)" \
  --notes "Built with davide-matasci/myos@$(cat myos.rev) for x86_64, aarch64 and riscv64.
Install on a mounted disk in a fresh app root:

    get-myos -r /mnt/apps -m https://github.com/$GITHUB_REPOSITORY/releases/download/$tag rustc
    run-myos -r /mnt/apps rustc --version

See compilers/README.md at this tag for LLVM development files and self-hosting."
