# Native development on myos

Use the [installation instructions](../../README.md#install-on-myos) to set `mirror` and mount a disk. Paths to OS files refer to the prepared checkout.

## The compiler on myos

`packages/llvm` is LLVM's compiler built for myos, against mlibc and
libc++: clang, lld and the binutils (`llvm-ar`, `-ranlib`, `-nm`,
`-objcopy`, `-strip`, `-readelf`, `-objdump`, `-size`) as one static
program, LLVM's multicall driver, which is the tool it is run as. It is at
the LLVM release of `toolchain/libcxx` and has the X86, AArch64 and RISC-V
backends, so the compiler on one machine builds for the three.

```sh
get-myos -r /mnt/apps -m "$mirror" llvm
run-myos -r /mnt/apps llvm -O2 -o hello hello.c            # clang; the link is lld's
run-myos -r /mnt/apps llvm:clang++ -std=c++20 -o prog prog.cc
run-myos -r /mnt/apps llvm --target=riscv64-unknown-myos -c x.c
run-myos -r /mnt/apps llvm:llvm-readelf -h x.o
```

The app holds what a program is built against: clang's own headers
(`/lib/clang/22`) and the development tree of the target, `/lib/mlibc`:
`include/` (mlibc's headers, libc++'s in `c++/v1`) and `lib/` (`crt0.o`,
`libc.a` and its companions, the compiler builtins as `libbuiltins.a`,
`libc++.a` with libc++abi in it, `libunwind.a`), the host arch's.

clang knows myos by `llvm-myos.myos.patch`:

- **The triple** `<arch>-unknown-myos`, the default. Its target is the
  arch's generic ELF one, what `<arch>-unknown-none` is for the cross
  builds (`myos_mlibc_cflags`), so objects of either link together; it
  defines `__myos__` (and `_GNU_SOURCE` in C++, as `myos_libcxx_cxxflags`
  does), and no `unix` macro, as nothing on mlibc is built with one.
  RISC-V is rv64gc with the lp64d ABI and no linker relaxation.
- **The driver's toolchain**: position-independent code; mlibc's headers
  before the compiler's and `stdc-predef.h` first; libc++, compiler-rt's
  builtins and libunwind; and the link of `myos_libcxx_link`: a static
  PIE (`-pie --no-dynamic-linker --entry=_start`, `crt0.o`, `-lc
  -lbuiltins`, `--eh-frame-hdr`). `-shared` makes a shared object against
  the system's `libc.so` ("Shared objects"). `--sysroot=DIR` looks in
  `DIR/lib/mlibc`.
- **The program's own path** is the name it was run under (`argv[0]`),
  as the tools of the one program are run by theirs.

There is no alternate signal stack on myos (`sigaltstack`), so LLVM is
built without its use of one: a stack overflow in the compiler is a plain
fault. The build (`packages/llvm/build.sh`) is CMake's cross build with
the build machine's clang, an arch at a time in CI (`PORT_ARCH_JOBS`,
`docs/ports.md`).


The compiler itself is a program of the mlibc flavour: the **rustc**
package (`packages/rustc/README.md`) is `rustc` and `cargo` with myos as
their host, built from the pinned nightly's source with the same std.
`get-myos -r /mnt/apps -m "$mirror" rustc` (on a disk: the compiler's library is 145 MiB), then
`run-myos -r /mnt/apps rustc hello.rs` or `run-myos -r /mnt/apps rustc:cargo build`: programs for
`<arch>-unknown-myos-mlibc`, with build scripts and proc macros, linked
by the llvm app's lld. Under emulation (x86_64, TCG) a small program
compiles in about 15 s and a package with a build script and a proc
macro builds in under 10.

### Building myos on myos

The kernel, the modules, the Rust programs (`no_std` and `std`) and
newlib build on myos, with that compiler and clang, and myos boots what
it built: from the source package, offline, or from a plain checkout,
whose sources it fetches itself (below). The **myos-src** package
(`packages/myos-src/README.md`) is the source the system was built from,
with every crate it is built of (`vendor/`), and `scripts/self-host.sh`
in it runs the build, offline, with no Linux layer:

```sh
mirror=https://github.com/my2791/myos-packages/releases/download/TAG
get-myos -r /mnt/apps -m "$mirror" myos-src        # with rustc, llvm, make, awk, python and meson
sh /mnt/apps/myos-src/src/myos/scripts/self-host.sh -r /mnt/apps
```

Its main step is `cargo build -p kernel` for the kernel's bare-metal
target on the arch it runs on: the kernel, every module and every
`no_std` program (`init`, `netd`, `http`, ...).

One of them has C in it: `http`, whose TLS is LibreSSL (`user/tls`). The
script compiles LibreSSL first, with the llvm app's clang and the port's
own build script (`ports/libressl/build.sh`, for the one arch, from the
source the package carries), against newlib.

And before it newlib itself, with libgloss (`toolchain/newlib/build.sh`,
for the one arch): newlib's own `configure` and `make all-target-newlib`,
run by oksh, sbase's tools and three apps, GNU make, awk (`config.status`
is an awk program) and python (the script's edits of the installed
headers). The source is the package's (`target/newlib-src`, fetched and
patched where the package was built); `configure` is told what it runs
on (`--build`), which `config.guess` does not know.

The C programs (`user/c`) are compiled against it right after
(`scripts/build-c-smokes.sh`, for the one arch): `sec`, `play` and
`battery` are in the new initramfs, and `sec` runs `/etc/rc` in the boot
of it.

The ports of the image that are C against newlib follow LibreSSL, each
by its own build script (`ports/<name>/build.sh`), for the one arch: the
shell (oksh), sbase, ubase, dropbear, curl, Limine's tool, and `get-myos`
with the zlib it links. Their sources are the package's, as the fetch and
prepare scripts left them where the package was built (the patches
applied: myos has no `patch`), and curl's CA bundle is the system's
(`/lib/cacert.pem`). The shell that logs in to the boot of the new
initramfs, and every tool it runs, are these.

mlibc, the second C library, is built by its own script too
(`toolchain/mlibc/build.sh`), which is a meson build: the meson app is
Meson's Python source, run by the python app, and its ninja is the
samurai app's (`packages/meson`, `packages/samurai`). The source is the
package's (`target/mlibc-src`, with the subprojects and the myos sysdeps
in place, and `target/mlibc-compiler-rt`). What the image has of it is
the dynamic linker and the shared libc (`/lib/ld.so`, `/lib/libc.so` and
its like); the programs the tests link against it, and the C++ runtimes
(a CMake build), are still a build machine's.

`MYOS_SELF_HOST` tells the tree's scripts they run on myos: a port is
current when its outputs exist, since the cache keys of a build machine
need its tools (GNU `sort` and `find`). The rustc app has
`core` and `alloc` for the bare-metal targets; build scripts
(`kernel/build.rs`, which runs the nested builds and the tree's `sh`
scripts) and proc macros are myos programs.

The `std` programs (`user/std`, `/bin/std`) come with their `std`:
Rust's library with myos in it, built from source for
`<arch>-unknown-myos` as on a build machine (`toolchain/std`, `cargo -Z
build-std`). The source is the package's (`target/rust-std-patch`: the
pinned nightly's library as `wire-myos.py` patches it, a Python script,
run where the package is built), the crates `std` is built on are the
ones that library vendors, and the sysroot the programs then link
(`target/myos-sysroot`) is that source, the new rlibs and the rustc
app's own libraries, which build scripts are compiled against. The
`std` of the mlibc flavour is the rustc app's.

The optional ripgrep binary (`target/rg-<arch>-unknown-myos`) is built over that `std` by its port's
script (`packages/ripgrep/build.sh`), with PCRE2's library, C against
newlib, built before it (`packages/pcre2/build.sh`). Its tree is the
package's (`target/ripgrep-src`, as `prepare.sh` left it where the
package was built, with the four crates it takes patched in
`target/patched-crates`), and its crates are in `vendor/` with the
tree's own.

The script then packs the initramfs, `target/initramfs-<arch>.cpio.zst`:
the running system's (`/proc/boot/initramfs`) with every module and
program built here in place of its own. The packer is `user/mkinitramfs`,
a program of myos the script builds too; it takes what it writes from the
launcher's packer (`src/initramfs.rs`) and compresses with the kernel's
zstd crate, myos having no `zstd` program. The kernel and that archive
are a boot slot's two files (`docs/install.md`):

```sh
cd /mnt/apps/myos-src/src/myos
cp target/x86_64-unknown-none/debug/kernel /boot/boot/a/kernel
cp target/initramfs-x86_64.cpio.zst /boot/boot/a/initramfs
```

For an online build, use the prepared checkout from `scripts/prepare.sh`.
On the build host, archive the indexed sources (including the compiler
recipes and self-host scripts) before selecting packages.

```sh
git -C work/myos archive --prefix=myos/ "$(git -C work/myos write-tree)" | gzip > myos.tar.gz
```

Transfer the archive to `/mnt/myos.tar.gz` in the guest. The following
build uses the network for the pinned sources and crates.

```sh
get-myos -r /mnt/apps -m "$mirror" rustc make awk python meson patch
run-myos -r /mnt/apps python:python3 -m tarfile -e /mnt/myos.tar.gz /mnt
sh /mnt/myos/scripts/self-host.sh -r /mnt/apps
```

What fetches and patches there:

- **A pinned git repository** is one commit, by `scripts/fetch-rev.sh`.
  myos's git has no HTTPS (`packages/git/README.md`), so the fetch is
  `scripts/git-tree.py`'s: git's smart HTTP in Python (protocol 2, a pack
  one commit deep), every object checked by the SHA-1 that names it, the
  commit's tree written out. A build machine fetches the same commit with
  git.
- **A tarball** is curl's, checked by `sha256sum` and unpacked by
  `scripts/untar.py` (Python's `tarfile`: sbase's tar has no
  `--strip-components` and no gzip to run).
- **A patch** is applied by the `patch` app (`packages/patch`, OpenBSD's).
- **Rust's library** is the pinned nightly's `rust-src`, the tarball
  rustup would install, from static.rust-lang.org, which
  `toolchain/std/patches/wire-myos.py` then puts myos in.

What comes out is what the package has, file for file (the `self_sources`
test compares them), but for sbase's `bc`, whose parser a build machine
makes with yacc: a plain checkout's sbase is built without it.

cargo with the network has died as the kernel's build began, twice, in
libmyos's UDP receive (davide-matasci/myos#824): the build is started again and goes
on from what it had built.

Every program and library of the new initramfs is compiled there. Not
the boot disk itself (the ESP, Limine), nor the tests module. `linux-compat/self-host.sh` is the older way to
the same kernel, through Alpine's toolchain under the Linux layer
(`docs/linux-compat.md`).

### Building the compiler on myos

What the compiler itself is made of is built on myos too, a piece at a
time (`scripts/self-host-toolchain.sh`; it builds against the mlibc
`self-host.sh` left in `target/mlibc-<arch>`, or builds it first):

```sh
get-myos -r /mnt/apps -m "$mirror" myos-src llvm-dev cmake patch
sh /mnt/apps/myos-src/src/myos/scripts/self-host-toolchain.sh -r /mnt/apps
```

A word after the options stops it early or leaves a piece out: `libcxx`
(the runtimes alone), `llvm` (the runtimes and the compiler) or `rustc`
(the runtimes and the Rust compiler, against the `llvm-dev` app's LLVM
libraries in place of an LLVM built there).

- **LLVM's C++ runtimes** (libc++, libc++abi, libunwind:
  `toolchain/libcxx/build.sh`, the script of the build machine), by
  LLVM's CMake with the `cmake` app (`packages/cmake`) and samurai, into
  `target/libcxx-<arch>`: what every C++ program of myos links, clang
  and lld among them. Twenty minutes under emulation.
- **LLVM, clang and lld** (`packages/llvm/build.sh`, the script of the
  build machine: one program, the llvm app's, with clang's headers and
  the target's development tree beside it), by the llvm app's clang
  against that mlibc and those runtimes, into `target/llvm-<arch>`. A
  native build: the table generators it makes run as they are built,
  where the build machine builds them twice. 3760 compiles and links:
  three and a half to four and a half hours where the machine runs on the host's CPU (four
  of them, CI's test machine), days under emulation;
  a run that stops goes on where it stopped.
- **The Rust compiler** (`packages/rustc/build.sh`, the script of the
  build machine), from the pinned nightly's source, into
  `target/rustc-<arch>`: the compiler, the std of
  `<arch>-unknown-myos-mlibc` and core and alloc for the arch's
  bare-metal targets. The rustc app is that nightly, so it stands in for
  the beta compiler Rust's build system starts from (its stage 0: a
  local rebuild, as a distribution builds a release with the one
  before), and the one build of the compiler it makes is the result,
  where the build machine builds two (one for itself, which builds the
  one for myos). It links the LLVM libraries the step before left in
  `target/llvm-<arch>/dev`, or the ones of the `llvm-dev` package
  (`packages/llvm-dev`: the same libraries and headers as CI built
  them, with their `llvm-config`). 33 minutes where the machine runs on
  the host's CPU (four of them), with 12 GiB of memory (four rustc at a
  time on the compiler's largest crates ran out of 4.6) and more disk
  than the test machine's 8 GiB (20 there): Rust's build system copies each library where it cannot
  hard-link it, and myos has no hard links. cargo is not built there yet
  (davide-matasci/myos#829): the result is used with the rustc app's.

The sources are llvm-project's at its pin, only the directories the
build reads, fetched there (`scripts/fetch-rev.sh` with paths: a fetch
of the commit's trees without its files, then of those files alone),
over the network: the myos-src package does not carry them. The Rust
compiler's is the nightly's source tarball (`packages/rustc/fetch.sh`:
the `.tar.gz`, which myos's Python unpacks, without the tests, the
documentation and the copy of LLVM the build does not read). The
`self_libcxx` test builds the runtimes and links a C++ program with the
result; `self_llvm`, in the monthly toolchain boot, builds
the compiler and compiles a program with it; `self_rustc`, in a boot of
its own beside it, builds the Rust compiler against the `llvm-dev`
package and compiles a program with it. On x86_64: davide-matasci/myos#827 for
aarch64 and riscv64.
