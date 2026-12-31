# myos-packages

Each directory in [packages](packages/) owns a package. Its `port.env`
declares build inputs, runtime dependencies, OS requirements and tests.
A single [workflow](.github/workflows/packages.yml) builds and tests
x86_64, aarch64 and riscv64 and publishes one versioned app mirror.

## Install on myos

Choose a [release](https://github.com/my2791/myos-packages/releases)
with a `packages-` tag and substitute its tag for TAG. Use an updated
`get-myos` that understands per-package requirements. Mount an ext2 disk
at `/mnt` for large apps and use a fresh app root for each mirror.

```sh
mirror=https://github.com/my2791/myos-packages/releases/download/TAG
get-myos -r /mnt/apps -m "$mirror" ripgrep
run-myos -r /mnt/apps ripgrep:rg --version
get-myos -r /mnt/apps -m "$mirror" rustc
run-myos -r /mnt/apps rustc:cargo --version
get-myos -r /mnt/apps -m "$mirror" tinyx surf
run-myos -r /mnt/apps tinyx:Xfbdev :0 -br &
DISPLAY=:0 run-myos -r /mnt/apps surf https://example.org/
```

Skip the X server command when display 0 already exists. See the
[package directories](packages/) for individual usage and
[native development](packages/myos-src/self-hosting.md) for building
the OS from source. Use the OS mirror for system upgrades.

## Add a package

Create `packages/<name>/`. Supply a build script, an optional guest test and the
[myos port descriptor](https://github.com/davide-matasci/myos/blob/master/docs/ports.md).
Keep sources, fetch scripts, patches and any cache logic beside the
descriptor. Use simple single-line assignments. For example, a static
application might declare

```sh
PORT_CORE=0
PORT_LIBC=mlibc
PORT_DEPS="mlibc zlib"
PORT_RDEPS="x11-fonts"
PORT_REQUIRES="abi=96"
PORT_BUILD=build.sh
PORT_OUTPUTS="example-{arch}"
PORT_FILES="bin:example-{arch}:bin/custom/example"
PORT_TEST=test.sh
PORT_CHECK_FILES="bin/custom/example"
```

The pipeline discovers the package from this directory. Names in
`PORT_DEPS` (build), `PORT_RDEPS` (install) and `PORT_TEST_DEPS` (extra
guest tools) resolve across the two repositories. The mirror includes
the tools and the runtime dependency closure. A build-only library can
leave `PORT_FILES` empty and set `PORT_EXPORT` to its development prefix
under `target/`. `PORT_CHECK_FILES` lists required archive members and
accepts globs and `{arch}`. Include third-party license notices for new
upstreams.

Run `python3 scripts/workflow.py` after adding or removing a package or
changing its dependencies. GitHub reads `needs` before it runs any job.
The script writes those edges into the workflow from the descriptors.
The planner tests check that the generated jobs are current.

### Compatibility

`PORT_REQUIRES` is per package. `abi=N` is a minimum native syscall table
size. Use the tested build's count unless a lower floor has been verified.
Add `mlibc=1` when the package requires that shared libc and loader
interface, or `modules=75` for that kernel module interface. Those
versions must match exactly. Static linkage alone needs no shared libc
version. The package manager checks the selected apps and their runtime
dependencies before downloading. Older installers check only the header.

Declare an exact userspace protocol only where the shipped files use it.
For example, `PORT_REQUIRES="abi=96 netfs=2"` covers the new TCP and Unix
connection offer protocol. Check programs that call `accept` or
`socketpair`, including through static libraries, and development packages
shipping those implementations. A connect-only client, an archive whose
consumer links libc later, or a program merely tested with a server needs
no such declaration. Keep test servers in their own packages. Runtime
dependencies are checked at their pinned versions by the installer and
launcher. Requirements are stored in the index, archive and `builds.json`.

A myos change does not dispatch package CI. After a breaking change lands,
a maintainer updates the relevant `PORT_REQUIRES` entries here and submits
the change through the usual package workflow. A push to main publishes
the tested mirror. A manual test run alone does not publish. To introduce
a new named interface, add its lowercase name to `USER_ABIS` in
`scripts/plan.py` and publish the corresponding `NAME_ABI` constant in
myos. Missing versions do not satisfy an exact requirement.

`PORT_BUILD_REQUIRES` optionally constrains the OS's LLVM source tag or
Rust channel, for example `llvm=llvmorg-22.1.8 rust=nightly-2026-07-26`.
These are build constraints. No OS commit is hard-coded. The planner
walks myos master from newest to oldest. Packages connected by build,
runtime or test dependencies share the newest checkout satisfying their
combined requirements. Independent packages can select different commits.
Resolution fails when a connected group has no compatible checkout.
PRs can test a same-named branch of the OS repository. Published builds
always start at master.

### CI

After the shared OS inputs are ready, each selected package runs the same
[workflow](.github/workflows/package.yml). A package waits for its declared
prerequisites. For example, surf and webkitgtk-smoke can run in parallel
once webkitgtk finishes, even while LLVM is still running.

* **Build.** Look for the exact input key in the Actions cache and then
  in prior workflow artifacts. Compile only when both miss.
  Each job validates its outputs. A missing prerequisite fails the
  consumer without starting a second copy of the prerequisite build.
* **Test.** Boot myos for this package's named tests on each architecture.
  Reuse a previous pass for the same OS revision, architecture, test
  script, test group, package and dependency archives. Packages without
  guest tests skip this step. Failed tests never create a pass record.

A package-only PR selects changed packages, their consumers and the
prerequisites needed to run them. A test-only edit selects its owners
and prerequisites. Independent packages can finish even if another
package fails. A shared change selects all packages.

### Local build and test

Use Linux with Python 3.11+, the tools from the myos CI image, and the
host toolchain, components and targets in the resolved OS
`rust-toolchain.toml`. Use a POSIX.1-2024 shell with pipefail.
From a clean checkout, run

```sh
python3 -m unittest discover -s tests -v
python3 scripts/plan.py
```

For each base job, use its full SHA and space-separated package names
in a clean workspace. `MYOS_REPO` can select a local myos clone.

```sh
./scripts/prepare.sh "$rev" $names
python3 scripts/build.py check
./scripts/base.sh
```

Preparation stages recipes in a disposable checkout's Git index so a
source archive can carry them. A recipe's `scripts/*.sh` also goes into
the OS's `scripts/` directory. Existing paths cannot be overwritten.
The base job builds the OS inputs in dependency order. Repeat preparation
in a clean workspace at the same absolute path for each package job,
using that package's `names` and `rev` from the plan.
Put `base.tar.zst` and any prerequisite archives under `work/`, then run

```sh
python3 scripts/build.py key "$name" "$arch"
python3 scripts/build.py package "$name" "$arch"
```

By default a job builds once (`all`). With `PORT_ARCH_JOBS=1`, CI runs
one job per architecture and sets `MYOS_<NAME>_ARCHES` for staged recipes.
`PORT_HOST_TOOLS` lists extra Ubuntu packages. An optional `preflight.sh`
runs from the OS root with the architecture argument before compilation.
CI caches each package's declared outputs. An optional `cache.sh` defines
`myos_<name>_version_hash` and `myos_<name>_is_current` for precise keys
and freshness checks. Use underscores in place of dashes in function names.

Only declared userspace protocols enter a package's build key. Pre-split
imports have no protocol metadata and cannot supply a declared consumer.
Generic keys use dependency outputs rather than transport archive metadata.
Use `PORT_LIBRARY=1` for compile-only inputs (headers and exported symbols).
A custom `cache.sh` should use `myos_dep_hash NAME compile` for those inputs
and the full output hash wherever it links a static implementation.
Long, architecture-split builds also reuse Clang objects through ccache
on a package miss. Links and packaging still run with the selected inputs.
The archive digest includes the manifest and pinned runtime dependencies,
so repacking can change the installed version without changing a build key.

The cache is a fast local lookup. GitHub scopes a PR cache to its merge
ref, so CI also uploads each package archive and passing guest result under
its input key with the repository's default retention. After merge, main
can reuse them directly. Cross-run imports require a successful Packages
run on main or the exact merged head of a same-repository PR into main.
CI checks GitHub's SHA-256 before extracting a download. Expired artifacts
are misses. Corruption and service errors stop the job. The archive keeps
the original build revision even when tested on a newer OS.

For the netfs transition, `migration.toml` pins reviewed artifact IDs from
one successful main run. The migration PR exercises those packages, the
listed consumers and their dependencies on all three architectures.
The publication run still covers the complete graph. CPython's built-in
socket module and the static Cargo executable in the `rustc` package
need fresh builds against the new socket implementation. The pinned
packages must hit the exact cache or pass migration. Missing artifacts,
changed OS build inputs and failed validation stop the job before compilation.
For a package supplying a new protocol implementation, the recipe's
`refresh.sh` replaces the affected files from the new base. The compiler
itself keeps its original build revision. Retire the file after publication.
Changing the package tree disables these imports.

For the move out of myos, CI first checks the previous base, then the
public OS port registry. It compares the old recipe with the staged build
files and evaluates the old stamp against current dependency outputs before
accepting an archive. For registry imports without a recorded build commit,
`built_with` is null and `verified_against` names the OS source snapshot
used to verify the inputs. Existing consumers can match their former keys
when libraries move from the base to individual package jobs.

The shared base tracks each OS port's sources, build dependencies and
common tooling. When the set of ports or one of those inputs changes,
CI can carry forward the unchanged ports from an earlier base. A new OS
commit still invalidates guest passes.

For each guest, prepare again and place the base and matching package
archives in `work/`. Run `python3 scripts/build.py guest "$arch" "$name"`.
Use KVM for x86_64. Each package's tests run by name in QEMU.
`PORT_TEST_ALSO` adds OS test names. A test with a host helper can set
`PORT_HOST=host.sh` and list loopback TCP ports in `PORT_TEST_FORWARD`. Monthly and optional manual
`extended` runs include the extra boots specified by package-local
`extended.toml` files. Each section names a test tag, target architecture,
budget in minutes and any additional expected results or resource limits.

## Releases

On a push to main, the release job packs the verified outputs without
booting another guest. A successful run publishes
`packages-<12-character commit>`. Only that job can write releases.
The three architecture indices carry exact runtime dependency versions.
The release includes the tested tarballs, any development prefixes,
`builds.json` with each package's OS requirements and commits,
`SHA256SUMS`, the [notices](THIRD_PARTY_NOTICES.md) and license texts.
In that manifest, `myos` identifies the checkout used to pack and test the
app. The `built_with` map preserves the original build commit for each
architecture, even on cache hits across compatible OS revisions.
Conflicting versions of a shared runtime dependency stop publication.
For reproducible checkout selection use the recorded commit with
`scripts/prepare.sh`. Development prefixes can contain absolute build paths.
