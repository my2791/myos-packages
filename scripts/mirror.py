"""Limit the disposable checkout to this mirror and check its release assets."""

import hashlib
from pathlib import Path
import runpy
import shutil
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
OS = ROOT / "work/myos"
APPS = {"surf", "webkitgtk-smoke", "tinyx"}
ARCHES = ("x86_64", "aarch64", "riscv64")


def packages():
    # Reuse the same descriptor parser that selects the OS's boot tests.
    planner = runpy.run_path(str(OS / "scripts/ci-select.py"))
    ports = planner["load_ports"]()
    todo = list(APPS)
    runtime = set()
    while todo:
        name = todo.pop()
        if name not in runtime:
            runtime.add(name)
            todo.extend(ports[name]["rdeps"])
    return ports, runtime


def select():
    # The OS launcher packs every package it discovers. Leave the image
    # and all build prerequisites in place, including ripgrep's PCRE2.
    ports, runtime = packages()
    keep = runtime | {n for n, p in ports.items() if p["role"] == "image"}
    todo = list(keep)
    while todo:
        for dep in ports[todo.pop()]["deps"]:
            if dep not in keep:
                keep.add(dep)
                todo.append(dep)
    for name in ports.keys() - keep:
        descriptor = OS / ports[name]["dir"] / "port.env"
        descriptor.rename(descriptor.with_suffix(".disabled"))


def export(arch):
    if arch not in ARCHES:
        raise ValueError(arch)
    ports, runtime = packages()
    src = OS / "target/packages"
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    index = f"{arch}-index.txt"
    header, *rows = (src / index).read_text().splitlines()
    if not header.startswith("# myos release=") or " abi=" not in header:
        raise ValueError("missing release or ABI")
    # Drop the OS packer's image entries. No kernel, boot files or
    # unrelated packages should appear in this mirror.
    entries = {row.split()[0]: row for row in rows}
    for name in sorted(runtime):
        _, _, size, checksum, filename, deps = entries[name].split()
        if filename != f"{arch}-{name}.tar.gz":
            raise ValueError(filename)
        path = src / filename
        if path.stat().st_size != int(size) or hashlib.sha256(path.read_bytes()).hexdigest() != checksum:
            raise ValueError(f"incorrect size or digest for {name}")
        expected = [dep + "@" + entries[dep].split()[1] for dep in ports[name]["rdeps"]]
        if deps != (",".join(expected) or "-"):
            raise ValueError(f"dependency version mismatch for {name}")
        if name in ("surf", "webkitgtk-smoke"):
            with tarfile.open(path) as archive:
                if archive.getmember("bin/custom/" + name).size == 0 or not any(
                    f.name.startswith("lib/webkitgtk/icudt") and f.name.endswith(".dat") and f.size
                    for f in archive
                ):
                    raise ValueError(f"missing browser or ICU data for {name}")
        shutil.copyfile(path, out / filename)
    (out / index).write_text(header + "\n" + "".join(entries[n] + "\n" for n in sorted(runtime)))
    (out / f"{arch}-packages.txt").write_text("".join(n + "\n" for n in sorted(runtime)))


if __name__ == "__main__":
    if sys.argv[1:] == ["select"]:
        select()
    elif len(sys.argv) == 3 and sys.argv[1] == "export":
        export(sys.argv[2])
    else:
        sys.exit("usage: mirror.py select | export ARCH")
