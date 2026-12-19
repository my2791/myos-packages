# myos-packages

There are two independent release series for x86-64, AArch64 and RISC-V.

- The [native compiler suite](compilers/README.md) ships LLVM, its development libraries,
  rustc with Cargo, and the offline myos source package. Choose a `compilers-` tag.
- The browser suite below uses `webkitgtk-` tags.

## Browser packages

Independent releases of [WebKitGTK](packages/webkitgtk/README.md),
[webkitgtk-smoke](packages/webkitgtk-smoke/README.md) and
[surf](packages/surf/README.md) for x86_64, AArch64 and RISC-V (riscv64).
This repository pins [myos](https://github.com/davide-matasci/myos) in
[myos.rev](myos.rev). The operating system has no dependency on this repository.

## Install on myos

Choose a [WebKitGTK release](https://github.com/my2791/myos-packages/releases) and
substitute its tag for TAG. Give this mirror its own app root so the normal
OS packages and their update source stay intact.

```sh
mirror=https://github.com/my2791/myos-packages/releases/download/TAG
get-myos -r /data/browser -m "$mirror" tinyx surf webkitgtk-smoke
```

The mirror includes the exact X11 dependencies of the browser. In an
existing X session on display 0, run either program with the same root.

```sh
DISPLAY=:0 run-myos -r /data/browser surf https://example.org/
DISPLAY=:0 run-myos -r /data/browser webkitgtk-smoke,x11-xft,x11-fonts:webkitgtk-smoke https://example.org/
```

Without an X server, start one first with
`run-myos -r /data/browser tinyx:Xfbdev :0 -br &`.
Use a fresh root when switching release tags. The package manager checks
the kernel ABI declared in each architecture's index. This mirror contains
apps only. Use the OS mirror for system upgrades.

## Build and test

Use a clean checkout on Linux with the tools in the pinned myos Dockerfile,
plus Ruby, gperf and unifdef. The browser build needs the pinned myos Rust
nightly with `llvm-tools-preview` for cross-architecture stripping. Guest
tests also need rust-src and the targets in the OS rust-toolchain.toml.
Use a POSIX.1-2024 /bin/sh with pipefail as in the CI image.

```sh
./scripts/prepare.sh
python3 -m unittest discover -s tests -v
./scripts/sdk.sh
./scripts/browser.sh x86_64
./scripts/test.sh x86_64
```

Use a separate clean workspace for each architecture. The other arguments
are `aarch64` and `riscv64`. Preparation makes a disposable checkout in
`work/myos`, verifies its commit and adds this repository's three recipes.
The scripts in each recipe run from that checkout. The SDK step builds
newlib and the transitive build dependencies declared by the WebKitGTK
port. Its archive contains absolute build paths, so restore it at the same
location. CI uses the same container workspace path in every job.

The library build takes hours. A stamp checks its inputs on cache hits.
The two small clients always relink. Their app versions come from the
packed bytes. The guest job limits the disposable checkout to the image,
the selected packages and their dependencies. The original myos packer
creates the mirror that the QEMU guest installs from. Both tests must pass
by name. They check page rendering, JavaScript and navigation with xprop.

## Publishing

Browser changes build and test all three architectures. A successful main
branch run creates one GitHub release named
`webkitgtk-<upstream version>-<package commit prefix>`. The release job
alone has write access. It never modifies the OS repository.

- `<arch>-webkitgtk.tar.zst` contains the development prefix, including
  static libraries, headers, pkg-config files and ICU data. It is a build
  artifact, not an installable app. Its pkg-config paths refer to the CI
  build tree. For a different build path, rebuild locally with the scripts above.
- `<arch>-index.txt`, `<arch>-packages.txt` and the app tarballs make up the
  guest mirror. Each index preserves the OS ABI header and pins runtime
  dependency versions. The OS boot files stay out of the release.
- `myos.rev`, `SHA256SUMS`, the notices and license texts accompany every
  release. See [third-party notices](THIRD_PARTY_NOTICES.md) for source
  and relinking instructions.

To upgrade the OS build inputs, change `myos.rev` to a full commit ID,
check the Rust toolchain in the workflow against that revision and run
the same builds and guest tests. To update a package, change its pins,
patches and notices here. No OS pull request is needed.
