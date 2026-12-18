#!/bin/sh
# Only touch a disposable build tree. Never write into a developer's myos checkout.
set -eu
cd "$(dirname "$0")/.."
rev=$(cat myos.rev)
case "$rev" in *[!0-9a-f]*) exit 1 ;; esac
[ "${#rev}" = 40 ]
mkdir -p work
mkdir work/myos
git init -q work/myos
git -C work/myos fetch --depth=1 --no-tags https://github.com/davide-matasci/myos.git "$rev"
git -C work/myos checkout -q --detach FETCH_HEAD
[ "$(git -C work/myos rev-parse HEAD)" = "$rev" ]
for recipe in packages/*; do
  [ ! -e "work/myos/$recipe" ] || { echo "myos already supplies $recipe" >&2; exit 1; }
  cp -R "$recipe" work/myos/packages/
done
