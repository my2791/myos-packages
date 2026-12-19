#!/bin/sh
# Build in a disposable copy. The browser suite has its own workspace and OS pin.
set -eu
cd "$(dirname "$0")"
rev=$(cat myos.rev)
case "$rev" in *[!0-9a-f]*|'') exit 1 ;; esac
[ "${#rev}" = 40 ]
mkdir -p work
mkdir work/myos
git init -q work/myos
git -C work/myos fetch --no-tags --depth=1 https://github.com/davide-matasci/myos.git "$rev"
git -C work/myos checkout -q --detach FETCH_HEAD
[ "$(git -C work/myos rev-parse HEAD)" = "$rev" ]
for path in packages/* scripts/self-host*.sh; do
  [ ! -e "work/myos/$path" ] || { echo "OS already provides $path" >&2; exit 1; }
  cp -R "$path" "work/myos/$path"
  # The source package and its cache key both enumerate the Git index.
  git -C work/myos add -- "$path"
done
cp THIRD_PARTY_NOTICES.md work/myos/COMPILER_NOTICES.md
git -C work/myos add COMPILER_NOTICES.md
. packages/rustc/versions.env
grep -Fx "channel = \"nightly-$RUST_NIGHTLY\"" work/myos/rust-toolchain.toml
