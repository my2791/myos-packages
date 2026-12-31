"""Select the OS ports needed in a guest and verify the resulting mirror."""
import fnmatch
import hashlib
import json
import runpy
import shutil
import subprocess
import tarfile

from plan import ARCHES, OS, ROOT, closure, git, order, origin_file, recipes, requirements, user_abis


def graph():
    ports = runpy.run_path(str(OS / "scripts/ci-select.py"))["load_ports"]()
    local = recipes()
    selected = (ROOT / "work/names").read_text().split()
    for edge in ("deps", "rdeps"):
        order({n: p[edge] for n, p in ports.items()})
    apps = set()
    for n in selected:
        if local[n].get("PORT_FILES"):
            apps.add(n)
        for dep in local[n].get("PORT_TEST_DEPS", "").split():
            if dep not in ports:
                raise ValueError(f"{n}: unknown test dependency {dep}")
            apps.add(dep)
    runtime = closure({n: p["rdeps"] for n, p in ports.items()}, apps)
    image = {n for n, p in ports.items() if p["role"] == "image"}
    keep = closure({n: p["deps"] for n, p in ports.items()}, image | runtime | set(selected))
    return ports, runtime, keep


def select():
    ports, _, keep = graph()
    for n in ports.keys() - keep:
        path = OS / ports[n]["dir"] / "port.env"
        path.rename(path.with_suffix(".disabled"))


def check_archive(path, required, needs):
    missing = {"app", *required}
    with tarfile.open(path, "r|gz") as tar:
        for item in tar:
            if item.name == "app":
                if not item.isfile():
                    raise ValueError(f"{path.name}: expected a regular app manifest")
                lines = tar.extractfile(item).read().decode().splitlines()
                if [line for line in lines if line.startswith("requires ")] != ["requires " + " ".join(needs)]:
                    raise ValueError(f"{path.name}: manifest requirements disagree with index")
            if (item.isfile() and item.size) or item.issym() or item.islnk():
                missing -= {pattern for pattern in missing if fnmatch.fnmatchcase(item.name, pattern)}
            if not missing:
                break
    if missing:
        raise ValueError(f"{path.name} missing {sorted(missing)}")


def export(arch):
    if arch not in ARCHES:
        raise ValueError(arch)
    ports, names, _ = graph()
    local = recipes()
    rev = git(OS, "rev-parse", "HEAD")
    src = OS / "target/packages"
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    index = f"{arch}-index.txt"
    header, *rows = (src / index).read_text().splitlines()
    if not header.startswith("# myos ") or ("per_package=1" not in header.split() and names):
        raise ValueError("expected a per-package index")
    if "per_package=1" not in header.split():
        header += " per_package=1"
    fields = dict(w.split("=", 1) for w in header.split()[2:])
    if not rev.startswith(fields["commit"]):
        raise ValueError("different OS build")
    entries = {row.split()[0]: row for row in rows}
    for name in sorted(names):
        _, _, size, checksum, filename, deps, *needs = entries[name].split()
        if filename != f"{arch}-{name}.tar.gz":
            raise ValueError(filename)
        path = src / filename
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if path.stat().st_size != int(size) or digest != checksum:
            raise ValueError(f"incorrect size or digest for {name}")
        versions = [d + "@" + entries[d].split()[1] for d in ports[name]["rdeps"]]
        if deps != (",".join(versions) or "-"):
            raise ValueError(f"dependency version mismatch for {name}")
        p = local.get(name, {})
        expected = p.get("PORT_REQUIRES", "abi=" + fields["abi"]).split()
        if needs != expected:
            raise ValueError(f"bad ABI requirements for {name}")
        check_archive(path, p.get("PORT_CHECK_FILES", "").replace("{arch}", arch).split(), needs)
        shutil.copyfile(path, out / filename)
    (out / index).write_text(header + "\n" + "".join(entries[n] + "\n" for n in sorted(names)))
    builds = {}
    for name in sorted(names | set((ROOT / "work/names").read_text().split())):
        port = local.get(name, {"PORT_REQUIRES": "abi=" + fields["abi"]})
        for interface, version in user_abis(port).items():
            if fields.get(interface) != version:
                raise ValueError(f"{name} requires {interface}={version}, incompatible OS image")
        source = (OS / origin_file(name, arch, port)).read_text().strip() if name in local else rev
        builds[name] = dict(myos=rev, built_with=source, requires=requirements(port),
                            build=requirements(port, True))
        if source.startswith("verified:"):
            builds[name].update(built_with=None, verified_against=source.split(":")[1])
        if "PORT_EXPORT" in port:
            prefix = port["PORT_EXPORT"].replace("{arch}", arch)
            subprocess.run(["tar", "-C", OS / "target", "--zstd", "-cf",
                            out / f"{arch}-{name}.tar.zst", prefix], check=True)
    (out / "builds.json").write_text(json.dumps(builds, sort_keys=True, indent=2) + "\n")
    shutil.copyfile(OS / "THIRD_PARTY_NOTICES.md", out / f"myos-{rev}-notices.md")
