"""Import a tested build into the normal package cache, or stop on a mismatch."""
import hashlib
import os
from pathlib import Path
import re
import runpy
import shutil
import sys
import tempfile
import tomllib
from urllib.request import Request, urlopen
import zipfile

import build
from plan import ARCHES, OS, ROOT, closure, git, origin_file, recipes


def inputs(name):
    # Compare source inputs across build layouts. The old jobs used different
    # absolute paths and did not always export their local version stamps.
    ports = runpy.run_path(str(OS / "scripts/ci-select.py"))["load_ports"]()
    deps = closure({n: p["deps"] for n, p in ports.items()}, [name])
    paths = [ports[n]["dir"] for n in sorted(deps)]
    index = git(OS, "ls-files", "--stage", "--", *paths, "Dockerfile", "rust-toolchain.toml",
                "toolchain", "targets", "scripts/myos-c-userspace-lib.sh", "scripts/ports.sh",
                "scripts/outputs-hash.py", ":!packages/*/prebuilt.toml")
    return hashlib.sha256(index.encode()).hexdigest()


def download(artifact, dest):
    url = f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/actions/artifacts/{int(artifact)}/zip"
    req = Request(url)
    req.add_unredirected_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urlopen(req, timeout=120) as response, dest.open("wb") as stream:
        shutil.copyfileobj(response, stream)


def restore(name, arch, key, pin):
    port = build.LOCAL[name]
    artifact = pin[arch]
    prefix = port["PORT_OUTPUTS"].replace("{arch}", arch)
    version = key.removeprefix(f"port-v1-{name}-{arch}-")
    if not re.fullmatch("[a-f0-9]{64}", version) or version == key:
        raise ValueError("invalid package key")
    if not re.fullmatch("[a-f0-9]{40}", pin["myos"]):
        raise ValueError("invalid build revision")
    if pin["inputs"] != inputs(name):
        raise ValueError(f"{name}: build inputs changed, refusing to reuse or automatically rebuild")
    if build.archive(name, arch).is_file():
        return  # build.py checks the cached stamp and outputs next.
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "artifact.zip"
        download(artifact["id"], path)
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != artifact["sha256"]:
                raise ValueError(f"{name}: artifact digest mismatch")
        # Only the declared prefix is imported. A stamp from another layout
        # would not describe the current checkout's dependency paths.
        with zipfile.ZipFile(path) as z:
            archive = Path(tmp) / "prefix.tar.zst"
            with z.open(f"{arch}-{name}.tar.zst") as src, archive.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            base = pin.get("base", "")
            if base not in ("", "target/"):
                raise ValueError("unexpected archive root")
            build.run("tar", "--zstd", "-xf", archive, "-C", "target",
                      f"--strip-components={base.count('/')}", base + prefix)
    ready = OS / "target" / port["PORT_READY"].replace("{arch}", arch)
    if not ready.is_file() or not ready.stat().st_size:
        raise ValueError(f"missing {ready}")
    stamp = Path("target") / f".myos-{name}-{arch}-version"
    (OS / stamp).write_text(version + "\n")
    origin = origin_file(name, arch, port)
    (OS / origin).parent.mkdir(exist_ok=True)
    (OS / origin).write_text(pin["myos"] + "\n")
    build.save(build.archive(name, arch), [f"target/{prefix}", str(stamp), str(origin)])
    print(f"Restored {name} ({arch}) from artifact {artifact['id']} built with myos {pin['myos']}")


if __name__ == "__main__":
    name, arch, *key = sys.argv[1:]
    build.LOCAL = recipes()
    if key:
        pin = ROOT / "packages" / name / "prebuilt.toml"
        restore(name, arch, key[0], tomllib.loads(pin.read_text()))
    else:
        # The ordinary dependency walker builds missing intermediate nodes.
        # A pinned dependency must always arrive from its own package job.
        graph = {n: set(p.get("PORT_DEPS", "").split()) & build.LOCAL.keys()
                 for n, p in build.LOCAL.items()}
        for dep in closure(graph, [name]) - {name}:
            if (ROOT / "packages" / dep / "prebuilt.toml").exists():
                for target in ARCHES if arch == "all" else [arch]:
                    if not build.archive(dep, target).is_file():
                        raise ValueError(f"missing prebuilt dependency {dep} ({target})")
