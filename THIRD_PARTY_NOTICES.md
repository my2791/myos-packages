# Source and licensing

The initial recipes, tests and compatibility code came from
[myos at 93389688](https://github.com/davide-matasci/myos/tree/93389688808c30b831cac04d3fc6138c009a7892).
Original myos code is available under MIT or Apache-2.0. Patches to upstream
files keep their upstream licenses. References to historical issues in
the recipes refer to davide-matasci/myos.

| Software | Source pin | License | Upstream |
|---|---|---|---|
| ICU (package `webkitgtk`, its common, i18n and data libraries, against mlibc) | `ICU_VERSION` in `packages/webkitgtk/versions.env` | Unicode-3.0 (the Unicode License v3; the data's and the third-party code's notices in `LICENSE` in the upstream source) | https://icu.unicode.org/ |
| libgpg-error (package `webkitgtk`, the library, against mlibc) | `LIBGPG_ERROR_VERSION` in `packages/webkitgtk/versions.env` | **LGPL-2.1-or-later** (`licenses/LGPL-2.1.txt`) | https://gnupg.org/software/libgpg-error/ |
| libgcrypt (package `webkitgtk`, the library, against mlibc) | `LIBGCRYPT_VERSION` in `packages/webkitgtk/versions.env` | **LGPL-2.1-or-later** (`licenses/LGPL-2.1.txt`; a few files under permissive licenses, `LICENSES` in the upstream source) | https://gnupg.org/software/libgcrypt/ |
| libtasn1 (package `webkitgtk`, the library, against mlibc) | `LIBTASN1_VERSION` in `packages/webkitgtk/versions.env` | **LGPL-2.1-or-later** (`licenses/LGPL-2.1.txt`) | https://www.gnu.org/software/libtasn1/ |
| WebKitGTK (package `webkitgtk`, against mlibc, patched: `packages/webkitgtk/*.myos.patch`, under the licenses of the files it changes; its new `Source/WebKit/myos/MultiCall.cpp` BSD-2-Clause, as WebKit's own; the compat headers `packages/webkitgtk/compat/` myos's own) | `WEBKITGTK_VERSION` in `packages/webkitgtk/versions.env` | **LGPL-2.1** and **LGPL-2.0-or-later** (WebCore, parts of WebKit; `licenses/LGPL-2.1.txt`), BSD-2-Clause (JavaScriptCore, WTF, most of WebKit), and the third-party code it builds in under its own licenses (Skia BSD-3-Clause; xdgmime AFL-2.0 or LGPL-2.0-or-later; simdutf, fast_float and the others permissive: `Source/ThirdParty/*` and the files' headers in the upstream source) | https://webkitgtk.org/ |
| surf (package `surf`, against mlibc, patched: `packages/surf/surf.myos.patch`, under surf's license) | `SURF_REV` in `packages/surf/versions.env` (git) | MIT/X Consortium | https://surf.suckless.org/ |

The programs statically link LGPL components. The release tag identifies
the exact program sources, fetch scripts, patches, compatibility headers
and link commands under `packages/`. The release's `builds.json` identifies the
corresponding myos build scripts, libraries, toolchain and X11 recipes.
The OS notices shipped with each release
identify their licenses and source locations, including GTK, GLib, the
graphics and font stack, libsoup, LibreSSL and TinyX. HarfBuzz's ICU library
uses the HarfBuzz pin in `packages/cairo-pango/versions.env` there. License
texts are in `licenses/`, `LICENSE-MIT` and `LICENSE-APACHE`.

For the corresponding source, check out the release tag, run
`scripts/prepare.sh COMMIT` with the SHA in `builds.json` and use the fetch scripts in `work/myos/packages/`
and `work/myos/ports/`. The pins give the exact source URLs and revisions
or tarball hashes. To relink against a modified library, apply your changes
to the staged recipe or its patches before building the SDK and browser
as described in the README. Use a fresh build tree without cached outputs.
The smoke program and surf link from their own source in separate steps.


## Native compiler and source packages

The initial recipes, patches and self-hosting tools come from
[myos at 6c861d9a](https://github.com/davide-matasci/myos/tree/6c861d9a44dff742c1959cf4c83a6291a54fd003).
Original myos code is available under MIT or Apache-2.0. Changes to
upstream sources keep their upstream licenses. Paths below are relative
to the prepared source tree, which combines the pinned OS and these
recipes. For the other dependencies and bundled tools, see
`myos-<commit>-notices.md` in the release and the license files in the source
package. To obtain the corresponding source, check out the release tag,
run `scripts/prepare.sh COMMIT` with the SHA in `builds.json` and use the fetch and build scripts in
`work/myos`. The source package includes the patched OS tree,
its vendored Rust crates, lockfiles and build scripts.

| Component | Pin | License | Source |
|---|---|---|---|
| mlibc (the second C library; `toolchain/mlibc/`, its sysroot at `/lib/mlibc` in the image, the `/bin/etc/mlibc/*` smokes linked against it; the checked-in ABI headers derived from its `abis/linux` ones, `toolchain/mlibc/sysdeps/myos/include/abi-bits`, and the patches of `toolchain/mlibc/patch.sh` stay under its license; the `myos-src` package carries its source as patched, `target/mlibc-src`, with the subprojects of the next three rows, each with its license files) | 7.0.0 | MIT (parts from musl, MIT, and from other permissive sources: `LICENSE` in the upstream source) | https://github.com/managarm/mlibc |
| LLVM's compiler: LLVM, clang and lld (package `llvm`: one program, with clang's headers; the myos patch, `packages/llvm/llvm-myos.myos.patch`, stays under its license; the package also holds mlibc's and the C++ runtimes' headers and static libraries, the rows above; LLVM's own static libraries and headers of the same build are package `llvm-dev`) | `LLVM_TAG` in `toolchain/libcxx/versions.env` | Apache-2.0 WITH LLVM-exception (`LICENSE.TXT` in the upstream source; parts of LLVM's support library under other permissive licenses listed there: the BSD-style ones of its regex and hash code) | https://github.com/llvm/llvm-project |
| freestnd-c-hdrs, freestnd-cxx-hdrs (GCC's freestanding C and C++ headers, which mlibc's build compiles against; build time only, nothing of them is in an image; their unmodified source is in the `myos-src` package, in `target/mlibc-src/subprojects`, for mlibc's build on myos; `FREESTND_*_HDRS_REV`) | pinned revisions | **GPL-3.0-or-later WITH GCC-exception-3.1** (`COPYING3`, `COPYING.RUNTIME` in the upstream sources; `licenses/GPL-3.0.txt`) | https://github.com/osdev0/freestnd-c-hdrs, https://github.com/osdev0/freestnd-cxx-hdrs |
| Rust `std` and `core` (patched; `toolchain/std/`), linked into Rust userspace programs; their rlibs also ship in the `rust` package (`/lib/rust`), and the `myos-src` package carries the library's source as patched, with the crates it vendors (`target/rust-std-patch`: the pinned nightly's `rust-src`, each crate with its license files) | pinned nightly (`rust-toolchain.toml`) | MIT OR Apache-2.0 | https://github.com/rust-lang/rust |
| The Rust compiler and cargo (package `rustc`: built from the source tarball of the pinned nightly, sha256 in `packages/rustc/versions.env`; the myos patch `packages/rustc/rust-myos.myos.patch` and the changes `port-crates.py` makes to the vendored crates stay under their licenses). The compiler's library holds LLVM (the `llvm` package's build of it, the row above) and LLVM's libc++; cargo holds the copies its crates carry of curl, **libgit2**, libssh2, nghttp2 and zlib, and the mlibc build of LibreSSL (the row above) | pinned nightly (`rust-toolchain.toml`) | MIT OR Apache-2.0 (the compiler, cargo and most crates; the tarball's `COPYRIGHT`, `LICENSES/` and `license-metadata.json` list every bundled part); LLVM: Apache-2.0 WITH LLVM-exception; curl: the curl license (MIT-like); libssh2: BSD-3-Clause; nghttp2: MIT; zlib: Zlib; **libgit2: GPL-2.0-only WITH a linking exception** (`COPYING` in the crate: a program may link it without becoming GPL; `licenses/GPL-2.0.txt`) | https://static.rust-lang.org/ (the source tarball), https://github.com/rust-lang/rust |
| The Rust crates of the tree, as source (package `myos-src`: `vendor/`, what `cargo vendor` takes for every workspace of the tree and for ripgrep's when the package is built, unmodified but for `pcre2-sys`'s build script (`ports/ripgrep/pcre2-sys-build.rs`), each with its license files; the tree's two patched crates, `acpi` and `smoltcp`, with the myos patches of `modules/acpi/crate` and `user/net/smoltcp`; and the four ripgrep takes patched, `errno`, `libc`, `rustix` and `getrandom` (`target/patched-crates`, with the myos patches of `packages/coreutils/crates` and `ports/crates`); the patches stay under those crates' licenses) | the versions `cargo` resolves at build time (the `Cargo.lock` files in the package name them) | each crate's own (its `Cargo.toml` and license files in `vendor/`): MIT, Apache-2.0 or both for nearly all; ISC (`ring` in part, `rustls-webpki`, `untrusted`), BSD-3-Clause (`subtle`), 0BSD (`smoltcp`, `managed`), Unicode-3.0 (`unicode-ident`'s tables), CDLA-Permissive-2.0 (`webpki-roots`: Mozilla's CA list as data); **MPL-2.0**: `fdt` (unmodified source, `licenses/MPL-2.0.txt`) | https://crates.io/ |
| The sources of the C ports a build on myos makes (package `myos-src`: oksh, sbase, ubase and Dropbear with libtomcrypt and libtommath as their prepare scripts leave them, with the myos patches of `ports/<name>`, which stay under each port's license; curl's `lib`, `src` and `include`; zlib's C files; Limine's `limine.c` and the BIOS stage it embeds, `limine-bios-hdd.h`; ripgrep's tree as its prepare script leaves it, and PCRE2's `src`), each with its license file | the pins of `ports/<name>/versions.env` | each port's own, as in its row of this file | the upstreams of those rows |
| LibreSSL (libcrypto, libssl, libtls: TLS for `curl`, `lynx`, `nginx`, `user/tls`, and `python` from its mlibc build; the myos patch `ports/libressl/cafile.myos.patch` under the same license; the `myos-src` package carries its source, patched, as `target/libressl-src`) | 4.3.3 | ISC (new code) and the OpenSSL and SSLeay licenses (inherited code); the texts in `licenses/LibreSSL.txt` | https://www.libressl.org/ (`ports/libressl`) |
| LLVM compiler-rt builtins (binary128 `long double` helpers, `libtf.a` / mlibc's `libbuiltins.a`) | llvmorg-22.1.8 | Apache-2.0 WITH LLVM-exception | fetched by `linux-compat/build.sh` and `toolchain/mlibc/fetch.sh` (every program linked against mlibc; the files mlibc's build compiles are in the `myos-src` package, `target/mlibc-compiler-rt`) |
