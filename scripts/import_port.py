"""Import a matching OS port into a standalone package archive.

The old registry and base predate package-local keys. Use the last OS
snapshot containing the recipes as a reference for evaluating their stamps.
This is never used to select the OS to build or test against.
"""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import build
from plan import OS, REPO, git, origin_file, recipes, user_abis

REFERENCE = "d2ed1e302ea2e3abb4671eed8fe723f8fd01761a"


def sources(directory):
    # Compare actual build files, including file modes. New metadata for
    # scheduling, compatibility and tests does not affect compilation.
    ignore = {"README.md", "test.sh", "host.sh", "extended.toml", "cache.sh"}
    files = {}
    for path in directory.rglob("*"):
        rel = path.relative_to(directory).as_posix()
        if not path.is_file() or rel in ignore:
            continue
        data = path.read_bytes()
        if rel == "port.env":
            data = b"".join(line for line in data.splitlines(True)
                            if not line.startswith((b"PORT_REQUIRES=", b"PORT_BUILD_REQUIRES=",
                                                    b"PORT_TEST_", b"PORT_CHECK_FILES=")))
        files[rel] = (bool(path.stat().st_mode & 0o111), data)
    return files


def fetch_reference():
    if subprocess.run(["git", "-C", OS, "cat-file", "-e", REFERENCE],
                      stderr=subprocess.DEVNULL).returncode:
        git(OS, "fetch", "--depth=1", "--no-tags", REPO, REFERENCE)


def previous_key(name, arch):
    # Generic keys used to hash OS dependency outputs directly, plus
    # the shared shell library's git blob. Replay that layout only for
    # the reviewed extraction of the stamps (identical compiler helpers).
    library = "scripts/myos-c-userspace-lib.sh"
    split = "e734052f447b11369a6621aabd427995c0e7ea23"
    if git(OS, "rev-parse", "HEAD:" + library) != split:
        return None
    fetch_reference()
    former = git(OS, "ls-tree", "--name-only", REFERENCE + ":packages").splitlines()
    if name in former:
        return None
    return build.key(name, arch, former=former, library=(split, git(OS, "rev-parse", REFERENCE + ":" + library)))


def import_port(name, arch, key):
    if arch != "all" or not (OS / "packages" / name / "cache.sh").is_file():
        return False
    with tempfile.TemporaryDirectory(dir=build.WORK) as tmp:
        old = Path(tmp)
        fetch_reference()
        directory = Path("packages") / name
        if not git(OS, "ls-tree", REFERENCE, "--", directory):
            return False
        data = subprocess.check_output(["git", "archive", REFERENCE, "--", "packages", "user",
                                        "scripts", "toolchain", "targets",
                                        "rust-toolchain.toml", "Dockerfile"], cwd=OS)
        subprocess.run(["tar", "-xf", "-"], cwd=old, input=data, check=True)
        if sources(old / directory) != sources(OS / directory):
            return False
        # Compute the old recipe's key using *today's* toolchain and
        # dependency outputs. A changed header or library must still miss.
        # Some stamps hash OS port sources directly, bypassing myos_dep_hash.
        # Keep the paths relative to the reference tree for myos_hash.
        shutil.copytree(OS / "ports", old / "ports")
        for path in ("Dockerfile", "rust-toolchain.toml",
                     "toolchain/std/lib.sh", "toolchain/newlib/tool-wrappers.sh"):
            if (old / path).read_bytes() != (OS / path).read_bytes():
                return False
        lib = old / "scripts/myos-c-userspace-lib.sh"
        with lib.open("a") as f:
            f.write("""
myos_dep_hash() (
  cd "$CURRENT"
  ROOT=$PWD
  MYOS_PORTS_ROOT=$PWD
  . scripts/ports.sh
  . scripts/myos-c-userspace-lib.sh
  myos_dep_hash "$@"
)
myos_fn_source() (
  cd "$CURRENT"
  ROOT=$PWD
  MYOS_PORTS_ROOT=$PWD
  . scripts/ports.sh
  . scripts/myos-c-userspace-lib.sh
  myos_fn_source "$@"
)
""")
        # These builds predate myos's move to my2791 and stayed in the old registry.
        env = dict(os.environ, CURRENT=str(OS), GITHUB_REPOSITORY="davide-matasci/myos")
        for var in ("GITHUB_TOKEN", "GH_TOKEN", "MYOS_PORTS_ROOT"):
            env.pop(var, None)
        stamp = Path(f"target/.myos-{name}-version")
        outputs = [path for path in build.outputs(name, arch) if "/.myos-" not in path]
        prior = build.WORK / "prior.tar.zst"
        if prior.exists():
            # Extract only this port, never a previous dependency.
            files = [str(stamp), *outputs]
            entries = subprocess.check_output(["tar", "--zstd", "-tf", prior], text=True).splitlines()
            if str(stamp) in entries:
                subprocess.run(["tar", "--zstd", "-xf", prior, *files], cwd=old, check=True)
        def current():
            return subprocess.run(["./scripts/ci-registry.sh", "current", name],
                                  env=env, cwd=old, check=False).returncode == 0
        from_base = (old / stamp).exists() and current()
        if not from_base:
            result = subprocess.check_output(["./scripts/ci-registry.sh", "pull", name],
                                             cwd=old, env=env, text=True)
            print(result, end="")
            if "registry hit " not in result:
                if "no manifest" in result:
                    return False
                raise ValueError(f"cannot verify registry download for {name}")
            if not current():
                raise ValueError(f"invalid stamp for {name}")
        for path in outputs:
            src = old / path
            if not src.exists():
                raise ValueError(f"missing prior output: {path}")
            (OS / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.move(src, OS / path)
        (OS / stamp).write_text(key.rsplit("-", 1)[1] + "\n")
        build.cache(name, "is_current")
        origin = origin_file(name, arch, build.LOCAL[name])
        (OS / origin).parent.mkdir(exist_ok=True)
        # Registry manifests carry the verified input key but no build SHA.
        (OS / origin).write_text(("" if from_base else "verified:") + REFERENCE + "\n")
        build.save(build.archive(name, arch), build.outputs(name, arch) + [str(origin)])
        print(f"Imported verified OS port {name}")
        return True


if __name__ == "__main__":
    name, arch, key = sys.argv[1:]
    ports = recipes()
    build.LOCAL = {n: ports[n] for n in (build.WORK / "names").read_text().split()}
    build.environment(arch)
    # The old registry predates userspace protocol versions.
    hit = not user_abis(ports[name]) and import_port(name, arch, key)
    build.report("hit", str(hit).lower())
