import hashlib
import io
from pathlib import Path
import runpy
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from compilers import mirror


class Compilers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        planner = runpy.run_path(str(mirror.OS / "scripts/ci-select.py"))
        cls.ports = planner["load_ports"]()
        cls.tests = planner["load_tests"](cls.ports)
        cls.apps = mirror.closure(cls.ports, mirror.APPS, "rdeps")

    def test_install_graph(self):
        self.assertEqual(self.apps, {"llvm", "llvm-dev", "rustc", "myos-src", "cmake", "patch",
                                    "awk", "make", "python", "meson", "samurai"})
        self.assertEqual(mirror.closure(self.ports, {"rustc"}, "rdeps"), {"rustc", "llvm"})
        self.assertIn("llvm", self.ports["rustc"]["deps"])
        self.assertNotIn("webkitgtk", self.ports)
        self.assertIn("rust", self.ports)  # OS's Alpine app

    def test_source_tree_includes_overlay(self):
        paths = subprocess.check_output(["git", "ls-files"], cwd=mirror.OS, text=True).splitlines()
        for name in mirror.REQUIRED["myos-src"]:
            self.assertIn(name.removeprefix("src/myos/"), paths)
        self.assertIn("packages/myos-src/selfbuilt.sh", paths)
        self.assertIn("file:selfbuilt.sh:lib/myos-tests/selfbuilt.sh",
                      (mirror.OS / "packages/myos-src/port.env").read_text())

    def test_guest_selection(self):
        groups = {"self-host": {"self_sources", "self_kernel", "self_libcxx"},
                  "toolchain": {"self_llvm"}, "toolchain-rust": {"self_rustc"}}
        normal = {"llvm_c", "llvm_cxx", "llvm_cross", "llvm_ld", "llvm_cmake",
                  "llvm_dev_link", "rustc_hello", "rustc_cargo", "self_module"}
        for group, expected in groups.items():
            self.assertEqual({n for n, tags in self.tests.items() if group in tags}, expected)
            for name in expected:
                self.assertIn("disk", self.tests[name])
        self.assertEqual({n for n, tags in self.tests.items()
                          if "disk" in tags and "pkg" in tags and not tags.intersection(groups)},
                         normal | {"cmake_build"})

    def test_selection_keeps_build_dependencies(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(mirror, "OS", Path(tmp)):
            for port in self.ports.values():
                path = mirror.OS / port["dir"]
                path.mkdir(parents=True)
                (path / "port.env").touch()
            mirror.select(self.ports)
            remaining = {n for n, p in self.ports.items() if (mirror.OS / p["dir"] / "port.env").exists()}
            self.assertTrue(self.apps <= remaining)
            self.assertNotIn("rust", remaining)
            self.assertTrue({"mlibc", "libcxx", "libressl", "libedit", "sqlite", "pcre2"} <= remaining)
            for name in remaining:
                self.assertTrue(set(self.ports[name]["deps"]) <= remaining)

    def fixture(self, arch, missing=None):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(mirror, "OS", root))
        self.enterContext(patch.object(mirror, "ROOT", root))
        src = root / "target/packages"
        src.mkdir(parents=True)
        rows = ["# myos release=1 commit=abc12345 abi=1", "kernel 123 0 abc ignored -"]
        for name in self.apps:
            archive = src / f"{arch}-{name}.tar.gz"
            files = {"app"} | mirror.REQUIRED.get(name, set())
            if name == "rustc":
                files.add(f"lib/rustlib/{arch}-unknown-myos-mlibc/bin/rust-lld")
            files.discard(missing)
            with tarfile.open(archive, "w:gz") as tar:
                for filename in files:
                    item = tarfile.TarInfo(filename)
                    item.size = 1
                    tar.addfile(item, io.BytesIO(b"x"))
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            deps = ",".join(d + "@123" for d in self.ports[name]["rdeps"]) or "-"
            rows.append(f"{name} 123 {archive.stat().st_size} {digest} {archive.name} {deps}")
        index = src / f"{arch}-index.txt"
        index.write_text("\n".join(rows) + "\n")
        return index

    def test_export_only_compiler_suite(self):
        for arch in mirror.ARCHES:
            self.fixture(arch)
            mirror.export(self.ports, arch)
            out = mirror.ROOT / "dist"
            self.assertEqual(set((out / f"{arch}-packages.txt").read_text().split()), self.apps)
            self.assertEqual(len(list(out.glob("*.tar.gz"))), len(self.apps))
            self.assertNotIn("kernel", (out / f"{arch}-index.txt").read_text())

    def test_missing_cargo(self):
        self.fixture("aarch64", "bin/custom/cargo")
        with self.assertRaisesRegex(ValueError, "cargo"):
            mirror.export(self.ports, "aarch64")

    def test_bad_dependency(self):
        index = self.fixture("riscv64")
        index.write_text(index.read_text().replace("llvm@123", "llvm@456"))
        with self.assertRaisesRegex(ValueError, "version mismatch"):
            mirror.export(self.ports, "riscv64")

    def test_corruption(self):
        index = self.fixture("x86_64")
        (index.parent / "x86_64-llvm.tar.gz").write_bytes(b"truncated")
        with self.assertRaisesRegex(ValueError, "digest"):
            mirror.export(self.ports, "x86_64")
