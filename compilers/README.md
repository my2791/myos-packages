# Native compilers

[LLVM](packages/llvm/README.md) supplies clang, clang++, lld, binutils,
headers and the target libraries. [llvm-dev](packages/llvm-dev/README.md)
contains LLVM's static libraries, headers and llvm-config.
[rustc](packages/rustc/README.md) includes native Cargo and installs LLVM
as a dependency. [myos-src](packages/myos-src/README.md) includes the
prepared OS source, recipes, patches and vendored crates for offline
builds. The Alpine-based `rust` app remains in the regular OS mirror.

## Install on myos

Choose a [compiler release](https://github.com/my2791/myos-packages/releases)
and replace TAG with its full `compilers-...` tag. Use a fresh app root
on an ext2 disk mounted at `/mnt`. The compiler library exceeds the
tmpfs file limit. Keep the build directory on disk too.

```sh
mirror=https://github.com/my2791/myos-packages/releases/download/TAG
get-myos -r /mnt/apps -m "$mirror" rustc
run-myos -r /mnt/apps llvm --version
run-myos -r /mnt/apps rustc --version
run-myos -r /mnt/apps rustc:cargo --version
```

For an offline OS rebuild, allow several GiB of space and install the
source package from the same release. For the compiler rebuilds, also
install `llvm-dev cmake patch` and provide network access.

```sh
get-myos -r /mnt/apps -m "$mirror" myos-src
sh /mnt/apps/myos-src/src/myos/scripts/self-host.sh -r /mnt/apps
```

See [native development](self-hosting.md) for details. The mirror ships
application packages and their runtime dependencies. Use the OS mirror
for system upgrades. The OS package manager checks the ABI in the index.

## Build and test

Use the tools in the pinned OS Dockerfile, including a POSIX.1-2024
shell, and its Rust toolchain with rust-src, llvm-tools-preview and all
the targets in rust-toolchain.toml. From the repository root, start with
a clean `compilers/work` directory.

```sh
./compilers/prepare.sh
python3 -m unittest discover -s compilers/tests -v
./compilers/build.sh sdk
./compilers/build.sh source
arch=x86_64
export GITHUB_OUTPUT="$PWD/compilers/work/keys"
./compilers/build.sh llvm "$arch" key
./compilers/build.sh llvm "$arch"
./compilers/build.sh rustc "$arch" key
./compilers/build.sh rustc "$arch"
```

CI builds the supporting apps and OS image inputs in a separate fresh
checkout with `./compilers/build.sh tools` and `sdk.tar.zst`. For the
guest test, prepare another fresh checkout and put `tools.tar.zst`,
`source.tar.zst`, `$arch-llvm.tar.zst` and `$arch-rustc.tar.zst` under
`compilers/work/`. Use the same absolute build path in each job.
Run `./compilers/test.sh "$arch"` with KVM available for x86-64. The
other architectures are `aarch64` and `riscv64`.

## CI and releases

The [compiler workflow](../.github/workflows/compilers.yml) uses its own
[OS commit](myos.rev), separate from the browser. Preparation stages the
four recipes and the self-host scripts in a disposable checkout's Git
index so `myos-src` includes them. When changing the pin, match the Rust
source date and both digests in `packages/rustc/versions.env`, check its
patches, and compare the LLVM patch to `toolchain/libcxx/versions.env`.

Each architecture caches LLVM and Rust separately. Keys cover recipe
inputs, the toolchain and relevant dependency outputs. Tests and README
edits leave compiler keys unchanged. Rust uses only the LLVM libraries
for its architecture. The compiler and browser suites have independent
triggers. Use workflow dispatch to run a workflow-only browser change.

Every architecture runs tests in QEMU for C, C++, linking, cross-compilation,
llvm-config, CMake, Rust, Cargo and an offline kernel module build and load.
Monthly and optional manual runs also rebuild the OS, LLVM and Rust
in separate x86-64 guests. The OS test boots its rebuilt kernel. The
native Rust rebuild produces rustc and the standard libraries, using
the released Cargo. These longer tests retain their original x86-64 scope.

After the three standard guest jobs pass on a push to main, CI publishes
`compilers-<nightly date>-<12-character package commit>` with per-architecture
indices, app archives, the OS revision, [notices](THIRD_PARTY_NOTICES.md),
licenses and SHA256SUMS. Pull requests, schedules and dispatches never publish.
