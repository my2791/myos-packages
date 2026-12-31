#!/bin/sh
# Stage the current SDK independently of the compiler and its resource files.
set -eu
T="$(cd "$(dirname "$0")/../.." && pwd)/target"
arch=${1:?target architecture}
case "$arch" in x86_64|aarch64|riscv64) ;; *) exit 2 ;; esac
out="$T/llvm-$arch"
test -s "$out/bin/llvm"
rm -rf "$out/lib/mlibc"
mkdir -p "$out/lib/mlibc/lib"
# The development tree: mlibc's and libc++'s, as their ports built them.
cp -r "$T/mlibc-$arch/include" "$out/lib/mlibc/include"
mkdir -p "$out/lib/mlibc/include/c++"
cp -r "$T/libcxx-$arch/include/c++/v1" "$out/lib/mlibc/include/c++/v1"
cp "$T/mlibc-$arch/lib/"*.o "$T/mlibc-$arch/lib/"*.a "$out/lib/mlibc/lib/"
cp "$T/libcxx-$arch/lib/libc++.a" "$T/libcxx-$arch/lib/libunwind.a" "$out/lib/mlibc/lib/"
