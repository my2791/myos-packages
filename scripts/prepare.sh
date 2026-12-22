#!/bin/sh
# Work only in the disposable checkout. All jobs use the same absolute path.
set -eu
cd "$(dirname "$0")/.."
rev=${1:?resolved myos commit}
shift
case "$rev" in *[!0-9a-f]*) exit 1 ;; esac
[ "${#rev}" = 40 ]
mkdir -p work
mkdir work/myos
mkdir -p work/myos/packages
git init -q work/myos
git -C work/myos fetch --depth=1 --no-tags "${MYOS_REPO:-https://github.com/davide-matasci/myos.git}" "$rev"
git -C work/myos checkout -q --detach FETCH_HEAD
[ "$(git -C work/myos rev-parse HEAD)" = "$rev" ]
if [ $# = 0 ]; then
  for dir in packages/*/port.env; do set -- "$@" "$(basename "$(dirname "$dir")")"; done
fi
for name in "$@"; do
  dest="work/myos/packages/$name"
  test ! -e "$dest"
  cp -R "packages/$name" "$dest"
  git -C work/myos add "packages/$name"
  for script in "$dest"/scripts/*.sh; do
    [ -f "$script" ] || continue
    path="scripts/$(basename "$script")"
    test ! -e "work/myos/$path"
    cp "$script" "work/myos/$path"
    git -C work/myos add "$path"
  done
done
cp THIRD_PARTY_NOTICES.md work/myos/PACKAGE_NOTICES.md
git -C work/myos add PACKAGE_NOTICES.md
printf '%s\n' "$@" > work/names
