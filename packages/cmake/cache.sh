MYOS_CMAKE_VERSION="$MYOS_ROOT/target/.myos-cmake-version"

# CMake (packages/cmake), against mlibc and libc++: its pin, patch and
# scripts, the two it links and the cross drivers it is compiled with.
myos_cmake_version_hash() (
  h="$(
    {
      myos_dep_hash mlibc
      myos_dep_hash libcxx
      find "$(myos_port_dir cmake)" -type f ! -name test.sh ! -name README.md -print0 2>/dev/null \
        | sort -z | xargs -0 sha256sum
      myos_fn_source myos_mlibc_cflags myos_libcxx_cxxflags myos_write_cross_cc myos_write_cross_cxx \
        _myos_write_cross_driver myos_sh_quote
    } | myos_hash
  )"
  printf '%s' "$h"
)

myos_cmake_is_current() (
  [ -f "$MYOS_CMAKE_VERSION" ] \
    && [ "$(cat "$MYOS_CMAKE_VERSION")" = "$(myos_cmake_version_hash)" ] \
    || return 1
  for arch in x86_64 aarch64 riscv64; do
    [ -f "$MYOS_ROOT/target/cmake-${arch}/bin/cmake" ] || return 1
  done
)
