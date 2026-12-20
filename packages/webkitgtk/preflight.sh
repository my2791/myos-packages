#!/bin/sh
# Exercise cross-strip before starting the long build.
set -eu
./toolchain/newlib/tool-wrappers.sh
tools="target/newlib-bin/$1-unknown-myos"
echo 'int probe(void) { return 0; }' | "$tools-cc" -x c -c - -o target/probe.o
"$tools-strip" -o target/probe-stripped.o target/probe.o
test -s target/probe-stripped.o
