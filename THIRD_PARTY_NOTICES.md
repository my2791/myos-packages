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
and link commands under `packages/`. The release's `myos.rev` identifies the
corresponding myos build scripts, libraries, toolchain and X11 recipes.
The [pinned OS notices](https://github.com/davide-matasci/myos/blob/5671dd184e10f48dad227311d1751cd678d0868f/THIRD_PARTY_NOTICES.md)
identify their licenses and source locations, including GTK, GLib, the
graphics and font stack, libsoup, LibreSSL and TinyX. HarfBuzz's ICU library
uses the HarfBuzz pin in `packages/cairo-pango/versions.env` there. License
texts are in `licenses/`, `LICENSE-MIT` and `LICENSE-APACHE`.

For the corresponding source, check out the release tag, run
`scripts/prepare.sh` and use the fetch scripts in `work/myos/packages/`
and `work/myos/ports/`. The pins give the exact source URLs and revisions
or tarball hashes. To relink against a modified library, apply your changes
to the staged recipe or its patches before building the SDK and browser
as described in the README. Use a fresh build tree without cached outputs.
The smoke program and surf link from their own source in separate steps.
