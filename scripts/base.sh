#!/bin/sh
# A host generator can import Python modules from a dependency after the
# OS has hashed it. Bytecode added then would change its hash on restore.
set -eu
cd "$(dirname "$0")/.."
archive=work/base.tar.zst
if [ "${BASE_CACHE_HIT:-}" != true ]; then
  PYTHONDONTWRITEBYTECODE=1 python3 scripts/build.py base
fi

# Also handle existing caches. Only repack if a tool wrote bytecode.
tar --zstd -tf "$archive" >work/base-files
if grep -qE '(^|/)__pycache__/' work/base-files; then
  echo "Removing generated Python bytecode from the base archive"
  stage=$(mktemp -d work/base.XXXXXXXX)
  trap 'rm -rf "$stage"' EXIT
  tar --zstd -xf "$archive" --exclude=__pycache__ -C "$stage"
  tar --sparse -I 'zstd -T0' -cf "$stage/clean.tar.zst" -C "$stage" target
  mv "$stage/clean.tar.zst" "$archive"
fi
