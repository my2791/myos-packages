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
| The Rust crates of the tree, as source (package `myos-src`: `vendor/`, what `cargo vendor` takes for every workspace of the tree and for ripgrep's when the package is built, unmodified but for `pcre2-sys`'s build script (`packages/ripgrep/pcre2-sys-build.rs`), each with its license files; the tree's three patched crates, `acpi`, `virtio-drivers` and `smoltcp`, with the myos patches of `modules/acpi/crate`, `modules/virtio/crate` and `user/net/smoltcp`; and the four ripgrep takes patched, `errno`, `libc`, `rustix` and `getrandom` (`target/patched-crates`, with the myos patches of `packages/coreutils/crates`); the patches stay under those crates' licenses) | the versions `cargo` resolves at build time (the `Cargo.lock` files in the package name them) | each crate's own (its `Cargo.toml` and license files in `vendor/`): MIT, Apache-2.0 or both for nearly all; ISC (`ring` in part, `rustls-webpki`, `untrusted`), BSD-3-Clause (`subtle`), 0BSD (`smoltcp`, `managed`), Unicode-3.0 (`unicode-ident`'s tables), CDLA-Permissive-2.0 (`webpki-roots`: Mozilla's CA list as data); **MPL-2.0**: `fdt` (unmodified source, `licenses/MPL-2.0.txt`) | https://crates.io/ |
| The sources of the C ports a build on myos makes (package `myos-src`: oksh, sbase, ubase and Dropbear with libtomcrypt and libtommath as their prepare scripts leave them, with the myos patches of `ports/<name>`, which stay under each port's license; curl's `lib`, `src` and `include`; zlib's C files; Limine's `limine.c` and the BIOS stage it embeds, `limine-bios-hdd.h`; ripgrep's tree as its prepare script leaves it, and PCRE2's `src`), each with its license file | the pins of `ports/<name>/versions.env` | each port's own, as in its row of this file | the upstreams of those rows |
| LibreSSL (libcrypto, libssl, libtls: TLS for `curl`, `lynx`, `nginx`, `user/tls`, and `python` from its mlibc build; the myos patch `ports/libressl/cafile.myos.patch` under the same license; the `myos-src` package carries its source, patched, as `target/libressl-src`) | 4.3.3 | ISC (new code) and the OpenSSL and SSLeay licenses (inherited code); the texts in `licenses/LibreSSL.txt` | https://www.libressl.org/ (`ports/libressl`) |
| LLVM compiler-rt builtins (binary128 `long double` helpers, `libtf.a` / mlibc's `libbuiltins.a`) | llvmorg-22.1.8 | Apache-2.0 WITH LLVM-exception | fetched by `linux-compat/build.sh` and `toolchain/mlibc/fetch.sh` (every program linked against mlibc; the files mlibc's build compiles are in the `myos-src` package, `target/mlibc-compiler-rt`) |


## Optional applications and libraries

Recipes migrated from [myos](https://github.com/davide-matasci/myos/tree/d2ed1e302ea2e3abb4671eed8fe723f8fd01761a/packages).
The OS source and shared toolchain files are at the myos revisions recorded in builds.json.

| Component | Pinned version | License | Source |
|-----------|----------------|---------|--------|
| The Rust toolchain `rust setup` installs (package `rust`: rustc with LLVM and rust-lld, cargo, the musl std; the official musl builds, sha256-pinned in `packages/rust/versions.env`) | pinned nightly (`rust-toolchain.toml`) | MIT OR Apache-2.0 (LLVM: Apache-2.0 WITH LLVM-exception); their `COPYRIGHT` files list the bundled parts | downloaded **at run time** from https://static.rust-lang.org/ on the user's machine (with Alpine's lld, by `get-alpine`); not in the image or the package |
| ripgrep (+ its Rust dependencies) | 15.2.0 | Unlicense OR MIT | https://github.com/BurntSushi/ripgrep |
| uutils coreutils (+ its Rust dependencies) | 0.10.0 (see `packages/coreutils/README.md`) | MIT (dependencies: MIT / Apache-2.0 and similar permissive licenses) | https://github.com/uutils/coreutils |
| TinyCC (package `tcc`, with newlib's sysroot) and `libtcc1` | `TCC_REV` in `packages/tcc/versions.env` | **LGPL-2.1** | https://github.com/TinyCC/tinycc |
| Vim | 9.2.0 | Vim license (GPL-compatible, "charityware") | https://github.com/vim/vim |
| ncurses | 6.5 | X11/MIT-style | https://ftp.gnu.org/gnu/ncurses/ |
| SQLite (package `sqlite`, linked into python) | `SQLITE_VERSION` in `packages/sqlite/versions.env` | Public domain | https://sqlite.org/ |
| libedit (package `libedit`, linked into python) | `LIBEDIT_VERSION` in `packages/libedit/versions.env` | BSD-3-Clause | https://thrysoee.dk/editline/ |
| Git | 2.55.0 | **GPL-2.0-only** (some parts LGPL-2.1+) | https://github.com/git/git |
| Lynx | 2.9.3 | **GPL-2.0-only** | https://invisible-island.net/lynx/ |
| GNU Make | 4.4.1 | **GPL-3.0-or-later** | https://ftp.gnu.org/gnu/make/ |
| Lua | 5.4.7 | MIT | https://www.lua.org/ |
| awk (package `awk`: the one true awk, unmodified; its parser is generated by GNU Bison at build time, whose skeleton in that file is under GPL-3.0-or-later with Bison's exception, which lets a parser it generates be distributed under the program's own terms) | 2025-12-25 (`AWK_VERSION` in `packages/awk/versions.env`) | the Lucent license (a permission notice in the style of MIT's, `LICENSE` in the source) | https://github.com/onetrue-awk/awk |
| samurai (package `samurai`: a ninja in C, unmodified, against mlibc) | 1.2 (`SAMURAI_VERSION` in `packages/samurai/versions.env`) | ISC, with parts written after ninja's source, Apache-2.0, and a hash function under MIT (`LICENSE` in the source) | https://github.com/michaelforney/samurai |
| CMake (package `cmake`: the program and its modules, against mlibc and libc++; the myos patch, `packages/cmake/cmake-myos.myos.patch`, stays under its license). The program links CMake's bundled copies of KWSys and KWIML (BSD-3-Clause), libuv (MIT, parts BSD), libarchive (BSD-2-Clause), curl (the curl license, MIT-style), nghttp2, expat, jsoncpp and llpkgc (MIT), zlib (zlib), bzip2 (the bzip2 license, BSD-style), liblzma (0BSD and public domain), zstd (BSD-3-Clause), librhash (0BSD) and the ELF definitions of `cmelf` (BSD-2-Clause) | 4.1.2 (`CMAKE_VERSION` in `packages/cmake/versions.env`, with the tarball's sha256) | BSD-3-Clause (`LICENSE.rst` in the source); the bundled libraries under theirs, permissive every one (`Utilities/*/` in the source) | https://cmake.org |
| patch (package `patch`: OpenBSD's `usr.bin/patch`, against mlibc; the myos patch `packages/patch/patch.myos.patch` under the same terms) | `PATCH_REV` in `packages/patch/versions.env` (the commit of OpenBSD's tree) | Larry Wall's license for patch (a one-clause BSD: the notice kept in the source), with `mkpath.c` under BSD-3-Clause (The Regents of the University of California), `ed.c` under ISC and `backupfile.c` free "without restriction" (Free Software Foundation); each file's header | https://github.com/openbsd/src/tree/master/usr.bin/patch |
| Meson (package `meson`: the release's `meson.py` and `mesonbuild`, unmodified Python source, with its `COPYING`) | 1.10.0 (`MESON_VERSION` in `packages/meson/versions.env`) | Apache-2.0 | https://github.com/mesonbuild/meson |
| CPython (package `python`, built against mlibc; its bundled expat, libmpdec, `_hacl` and `_blake2` sources under their own permissive licenses, `Doc/license.rst` in the upstream source; the myos patches `packages/python/*.myos.patch` under the same license; `pip`, unpacked from the wheel CPython bundles, MIT, with its vendored packages under their own licenses, all in its `dist-info/licenses`: MIT, BSD, Apache-2.0 and, for `certifi` and its CA bundle, **MPL-2.0** (`licenses/MPL-2.0.txt`)) | `PYTHON_VERSION` in `packages/python/versions.env` | PSF-2.0 (the Python Software Foundation License, GPL-compatible, permissive) | https://www.python.org/ |
| nginx (package `nginx`) | `NGINX_VERSION` in `packages/nginx/versions.env` | BSD-2-Clause (the myos patches, `packages/nginx/*.myos.patch`, under the same license) | https://nginx.org/ |
| PCRE2 (`packages/pcre2`, the 8-bit library linked into ripgrep and nginx; its mlibc build into the glib package) | `PCRE2_VERSION` in `packages/pcre2/versions.env` | BSD-3-Clause WITH PCRE2-exception | https://github.com/PCRE2Project/pcre2 |
| libpng (package `image-libs`, against mlibc) | `LIBPNG_VERSION` in `packages/image-libs/versions.env` | libpng License (PNG Reference Library License version 2: permissive, `LICENSE` in the upstream source) | http://www.libpng.org/pub/png/libpng.html |
| libjpeg-turbo (package `image-libs`, against mlibc) | `LIBJPEG_TURBO_VERSION` in `packages/image-libs/versions.env` | IJG License, BSD-3-Clause and zlib (`LICENSE.md` in the upstream source; "this software is based in part on the work of the Independent JPEG Group") | https://libjpeg-turbo.org/ |
| libwebp (package `image-libs`, against mlibc) | `LIBWEBP_VERSION` in `packages/image-libs/versions.env` | BSD-3-Clause, with Google's patent grant (`COPYING`, `PATENTS` in the upstream source) | https://chromium.googlesource.com/webm/libwebp |
| pixman (package `image-libs`, against mlibc) | `PIXMAN_VERSION` in `packages/image-libs/versions.env` | MIT (`COPYING` in the upstream source) | https://pixman.org/ |
| fribidi (package `cairo-pango`, against mlibc) | `FRIBIDI_VERSION` in `packages/cairo-pango/versions.env` | **LGPL-2.1-or-later** (`licenses/LGPL-2.1.txt`) | https://github.com/fribidi/fribidi |
| HarfBuzz (package `cairo-pango`, against mlibc) | `HARFBUZZ_VERSION` in `packages/cairo-pango/versions.env` | MIT ("Old MIT", `COPYING` in the upstream source) | https://harfbuzz.github.io/ |
| cairo (package `cairo-pango`, against mlibc) | `CAIRO_VERSION` in `packages/cairo-pango/versions.env` | **LGPL-2.1** (cairo is LGPL-2.1 or MPL-1.1; taken under the LGPL-2.1, `licenses/LGPL-2.1.txt`; a few files under MIT-style licenses, `COPYING` in the upstream source) | https://cairographics.org/ |
| pango (package `cairo-pango`, against mlibc) | `PANGO_VERSION` in `packages/cairo-pango/versions.env` | **LGPL-2.0-or-later** (taken as LGPL-2.1, `licenses/LGPL-2.1.txt`) | https://gitlab.gnome.org/GNOME/pango |
| gdk-pixbuf (package `cairo-pango`, against mlibc, its loaders built in) | `GDK_PIXBUF_VERSION` in `packages/cairo-pango/versions.env` | **LGPL-2.1-or-later** (`licenses/LGPL-2.1.txt`) | https://gitlab.gnome.org/GNOME/gdk-pixbuf |
| libepoxy (package `cairo-pango`, against mlibc) | `LIBEPOXY_VERSION` in `packages/cairo-pango/versions.env` | MIT (`COPYING` in the upstream source; its generated GL dispatch from the Khronos registry, Apache-2.0) | https://github.com/anholt/libepoxy |
| ATK (package `gtk3`, against mlibc) | `ATK_VERSION` in `packages/gtk3/versions.env` | **LGPL-2.0-or-later** (taken as LGPL-2.1, `licenses/LGPL-2.1.txt`) | https://gitlab.gnome.org/GNOME/atk |
| GTK 3 (package `gtk3`, against mlibc, patched: `packages/gtk3/*.myos.patch`) | `GTK_VERSION` in `packages/gtk3/versions.env` | **LGPL-2.0-or-later** (taken as LGPL-2.1, `licenses/LGPL-2.1.txt`) | https://gitlab.gnome.org/GNOME/gtk |
| libxml2 (package `libsoup`, against mlibc, patched: `packages/libsoup/libxml2-*.myos.patch`) | `LIBXML2_VERSION` in `packages/libsoup/versions.env` | MIT (`Copyright` in the upstream source) | https://gitlab.gnome.org/GNOME/libxml2 |
| libpsl (package `libsoup`, against mlibc), with the Public Suffix List built in (`list/public_suffix_list.dat` of the same release) | `LIBPSL_VERSION` in `packages/libsoup/versions.env` | MIT; the list **MPL-2.0** (`licenses/MPL-2.0.txt`) | https://github.com/rockdaboot/libpsl |
| nghttp2 (package `libsoup`, its library, against mlibc) | `NGHTTP2_VERSION` in `packages/libsoup/versions.env` | MIT (`COPYING` in the upstream source) | https://nghttp2.org/ |
| libsoup 3 (package `libsoup`, against mlibc) | `LIBSOUP_VERSION` in `packages/libsoup/versions.env` | **LGPL-2.0-or-later** (taken as LGPL-2.1, `licenses/LGPL-2.1.txt`) | https://gitlab.gnome.org/GNOME/libsoup |
| glib-networking (package `libsoup`, its OpenSSL backend over LibreSSL, against mlibc, patched: `packages/libsoup/*.myos.patch`) | `GLIB_NETWORKING_VERSION` in `packages/libsoup/versions.env` | **LGPL-2.1-or-later** (`licenses/LGPL-2.1.txt`) with its OpenSSL linking exception (`LICENSE_EXCEPTION` in the upstream source), which covers linking LibreSSL; the myos patches extend it to the files they change | https://gitlab.gnome.org/GNOME/glib-networking |
| Khronos EGL headers (`EGL/egl.h`, `EGL/eglext.h`, `EGL/eglplatform.h`, `KHR/khrplatform.h`, from EGL-Registry; in the cairo-pango package's prefix: libepoxy's EGL dispatch compiles against them) | `EGL_REGISTRY_COMMIT` in `packages/cairo-pango/versions.env` | Apache-2.0 (the `EGL/` headers; `LICENSE-APACHE`), MIT-style (`khrplatform.h`) | https://github.com/KhronosGroup/EGL-Registry |
| GLib: GLib, GObject, GIO, GModule (package `glib`, built against mlibc and linked statically into the glib-tools package's `gio` and `glib-smoke`; the myos patch `packages/glib/*.myos.patch` under the same license) | `GLIB_VERSION` in `packages/glib/versions.env` | **LGPL-2.1-or-later** (`licenses/LGPL-2.1.txt`; a few files under other permissive licenses, `LICENSES/` in the upstream source) | https://gitlab.gnome.org/GNOME/glib |
| libffi (in the glib package, GObject's generic marshaller) | `LIBFFI_VERSION` in `packages/glib/versions.env` | MIT | https://github.com/libffi/libffi |
| GNU libiconv (in the glib package: the library, GLib's iconv, mlibc having none) | `LIBICONV_VERSION` in `packages/glib/versions.env` | **LGPL-2.1-or-later** (the library; `licenses/LGPL-2.1.txt`) | https://www.gnu.org/software/libiconv/ |
| proxy-libintl (in the glib package: GLib's gettext, returning the message, built without its `dlopen` of a real libintl) | `PROXY_LIBINTL_REV` in `packages/glib/versions.env` | **LGPL-2.0-or-later** (taken as LGPL-2.1, `licenses/LGPL-2.1.txt`) | https://github.com/frida/proxy-libintl |
| bottom (package `bottom`, `btm`) + its Rust dependencies | `packages/bottom/versions.env` (dependencies: bottom's `Cargo.lock`) | bottom, crossterm, sysinfo, ratatui: MIT (the myos patches to them: the same); dependencies: MIT / Apache-2.0 and similar permissive licenses (Zlib, Unlicense OR MIT); `option-ext` 0.2.0 (used unmodified, through `dirs-sys`): **MPL-2.0** (`licenses/MPL-2.0.txt`) | https://github.com/ClementTsang/bottom |
| X client libraries (package `x11-libs`, built against newlib and against mlibc; their headers and static libraries also as package `x11-dev`): xorgproto, xtrans, libXau, xcb-proto, libxcb, libX11, libXext, libXrender, libXfixes, libXi, libXrandr, libXdamage, libXcomposite, libXcursor, libXinerama | see `packages/x11-libs/versions.env` | MIT / X11-style (X.Org, The Open Group and others; each upstream `COPYING`) | https://www.x.org/releases/individual/ |
| TinyX `Xfbdev` (package `tinyx`; the X server) | `TINYX_REV` in `packages/tinyx/versions.env` | **GPL-3.0** (TinyX's changes; the X.Org code it started from is MIT/X11) | https://github.com/tinycorelinux/tinyx |
| libfontenc, libXfont 1.x, libXdmcp's header (linked into / used to build `Xfbdev`) | see `packages/tinyx/versions.env` | MIT / X11-style | https://www.x.org/releases/individual/lib/ |
| dwm (package `dwm`; the window manager) | `DWM_VERSION` in `packages/dwm/versions.env` | MIT/X Consortium | https://dwm.suckless.org/ |
| st (package `st`; the terminal), and the `st` / `st-256color` entries of `/lib/termcap` (`ports/termcap/termcap`, converted from its `st.info`, notice kept in the file) | `ST_VERSION` in `packages/st/versions.env` | MIT/X Consortium | https://st.suckless.org/ |
| dmenu (package `dmenu`; the menu, with `stest`, `dmenu_run`, `dmenu_path`) | `DMENU_VERSION` in `packages/dmenu/versions.env` | MIT/X Consortium | https://tools.suckless.org/dmenu/ |
| xev, xprop (package `x11-apps`) | see `packages/x11-apps/versions.env` | MIT/X Consortium | https://www.x.org/releases/individual/ |
| Xft font stack (package `x11-xft`, built against newlib and against mlibc): expat, FreeType, fontconfig, libXft | see `packages/x11-xft/versions.env` | expat, libXft: MIT; fontconfig: MIT-style (HPND); FreeType: the FreeType License (FTL, used instead of its GPL-2.0 alternative; credit below) | https://libexpat.github.io/ https://freetype.org/ https://www.freedesktop.org/wiki/Software/fontconfig/ https://www.x.org/releases/individual/lib/ |
| DejaVu Sans Mono and DejaVu Sans (package `x11-fonts`, `/lib/fonts`) | `DEJAVU_VERSION` in `packages/x11-fonts/versions.env` | Bitstream Vera Fonts license and Arev Fonts license (DejaVu's changes public domain); the text ships as `/lib/fonts/LICENSE.DejaVu` | https://dejavu-fonts.github.io/ |
| openssl(1), LibreSSL's command-line tool (the `openssl` package, built from the same release) | 4.3.3 (`ports/libressl/versions.env`) | LibreSSL's, as above | https://www.libressl.org/ (`packages/openssl`) |
| acme.sh, the ACME client (the `acme` package: the script with its dnsapi, deploy and notify hooks; the myos patch, `packages/acme/acme.sh.myos.patch`, under the same license) | 3.1.6 | **GPL-3.0** (`licenses/GPL-3.0.txt`) | https://github.com/acmesh-official/acme.sh |
| os-test suite (`/lib/os-test`, when included) | `OSTEST_REV` in `packages/os-test/versions.env` | ISC | https://gitlab.com/sortix/os-test |

Portions of this software are copyright © The FreeType Project
(www.freetype.org). All rights reserved. (The FreeType License's credit, for
the `x11-xft` package and the X programs linked with it.)

## Source code for copyleft components

The following distributed components are under copyleft licenses
(GPL-2.0-only, GPL-3.0-or-later, GPL-3.0, LGPL-2.1, MPL-2.0): **Git, Lynx,
GNU Make, TinyCC, TinyX (`Xfbdev`), acme.sh, the Mozilla CA bundle, and
`option-ext` in the bottom package, `certifi` (pip's, its CA bundle) in the python package,
GLib, GNU libiconv and proxy-libintl in the glib package, fribidi,
cairo, pango and gdk-pixbuf in the cairo-pango package, ATK and GTK in
the gtk3 package, libsoup, glib-networking and libpsl's Public Suffix
List in the libsoup package.** (The glib-tools, cairo-pango-smoke,
gtk3-smoke and libsoup-smoke packages' programs link those LGPL
libraries statically: the programs'
sources and every build script are in this repository too, so they can
be relinked against a modified library.) (Vim's license also allows redistribution. LibreSSL's
inherited OpenSSL and SSLeay licenses ask that binary distributions carry
their notices: `licenses/LibreSSL.txt`, and this product includes software
developed by the OpenSSL Project for use in the OpenSSL Toolkit
(http://www.openssl.org/) and cryptographic software written by Eric Young
(eay@cryptsoft.com).)

The complete corresponding source for each of them is:

1. the pinned upstream source named in the table above (exact revision or
   version and, where available, SHA-256 in `ports/<name>/versions.env` or
   `packages/<name>/versions.env`), plus
2. the myos build scripts and patches in this repository, at the git commit
   from which the image was built (`ports/<name>/`, `packages/<name>/`,
   `scripts/`, `toolchain/`). The TinyX patches (`packages/tinyx/*.myos.patch`,
   the new `kdrive/myos` files among them) are under TinyX's license.

If you received a myos image or ISO from the maintainers and would like these
sources on a physical medium, or cannot download them from the locations above,
open an issue at https://github.com/my2791/myos-packages/issues. For at
least three years after distributing an image, the maintainers will provide a
copy of the corresponding source of those components, for a charge no more
than the cost of physically performing the distribution.
