"""Select the compiler suite in a disposable myos checkout and export tested packages."""
import hashlib
import runpy
import shutil
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OS = ROOT / "work/myos"
ARCHES = ("x86_64", "aarch64", "riscv64")
# Extra tools for the online source, CMake and compiler self-hosting tests.
APPS = {"llvm", "llvm-dev", "rustc", "myos-src", "cmake", "patch"}
REQUIRED = {
    "llvm": {"bin/custom/clang", "bin/custom/clang++", "bin/custom/ld.lld", "lib/mlibc/lib/libc.a"},
    "llvm-dev": {"lib/llvm-dev/bin/llvm-config", "lib/llvm-dev/lib/libLLVMCore.a"},
    "rustc": {"bin/custom/rustc", "bin/custom/cargo"},
    "myos-src": {"src/myos/" + f for f in (
        ".cargo/config.toml", "Cargo.toml", "scripts/self-host.sh", "scripts/self-host-sources.sh",
        "scripts/self-host-toolchain.sh", "packages/llvm/build.sh", "packages/rustc/build.sh",
        "packages/llvm/cache.sh", "packages/rustc/cache.sh", "COMPILER_NOTICES.md")},
}


def closure(ports, names, edge):
    found = set()
    todo = list(names)
    while todo:
        name = todo.pop()
        if name not in found:
            found.add(name)
            todo.extend(ports[name][edge])
    return found


def select(ports):
    runtime = closure(ports, APPS, "rdeps")
    image = {n for n, port in ports.items() if port["role"] == "image"}
    keep = closure(ports, image | runtime, "deps")
    for name in ports.keys() - keep:
        desc = OS / ports[name]["dir"] / "port.env"
        desc.rename(desc.with_suffix(".disabled"))


def check_archive(path, arch, name):
    missing = {"app"} | REQUIRED.get(name, set())
    if name == "rustc":
        missing.add(f"lib/rustlib/{arch}-unknown-myos-mlibc/bin/rust-lld")
    with tarfile.open(path, "r|gz") as tar:
        for item in tar:
            if (item.isfile() and item.size) or item.issym() or item.islnk():
                missing.discard(item.name)
    if missing:
        raise ValueError(f"{path.name} missing {sorted(missing)}")


def export(ports, arch):
    if arch not in ARCHES:
        raise ValueError(arch)
    src = OS / "target/packages"
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    index = f"{arch}-index.txt"
    header, *rows = (src / index).read_text().splitlines()
    if not header.startswith("# myos release=") or " abi=" not in header:
        raise ValueError("missing OS release or ABI")
    entries = {row.split()[0]: row for row in rows}
    names = sorted(closure(ports, APPS, "rdeps"))
    for name in names:
        _, _, size, checksum, filename, deps = entries[name].split()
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
        check_archive(path, arch, name)
        shutil.copyfile(path, out / filename)
    (out / index).write_text(header + "\n" + "".join(entries[n] + "\n" for n in names))
    (out / f"{arch}-packages.txt").write_text("".join(n + "\n" for n in names))


if __name__ == "__main__":
    ports = runpy.run_path(str(OS / "scripts/ci-select.py"))["load_ports"]()
    if sys.argv[1:] == ["select"]:
        select(ports)
    elif len(sys.argv) == 3 and sys.argv[1] == "export":
        export(ports, sys.argv[2])
    else:
        sys.exit("usage: mirror.py select | export ARCH")
