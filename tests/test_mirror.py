import hashlib
import io
from pathlib import Path
import runpy
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from scripts import mirror


class BrowserMirror(unittest.TestCase):
    def setUp(self):
        self.ports, self.names = mirror.packages()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.dest = root / "dist"
        self.src = root / "target/packages"
        self.src.mkdir(parents=True)
        self.enterContext(patch.object(mirror, "ROOT", root))
        self.enterContext(patch.object(mirror, "OS", root))
        self.enterContext(patch.object(mirror, "packages", return_value=(self.ports, self.names)))

    def fixture(self, arch, icu=True):
        lines = ["# myos release=1 commit=abcd1234 abi=1", "unrelated 1234 0 abc irrelevant -"]
        for name in self.names:
            path = self.src / f"{arch}-{name}.tar.gz"
            with tarfile.open(path, "w:gz") as tar:
                def add(filename):
                    info = tarfile.TarInfo(filename)
                    info.size = 1
                    tar.addfile(info, io.BytesIO(b"x"))
                add("bin/custom/" + name)
                if icu:
                    add("lib/webkitgtk/icudt79l.dat")
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            deps = ",".join(d + "@1234" for d in self.ports[name]["rdeps"]) or "-"
            lines.append(f"{name} 1234 {path.stat().st_size} {digest} {path.name} {deps}")
        index = self.src / f"{arch}-index.txt"
        index.write_text("\n".join(lines) + "\n")
        return index

    def test_dependencies_and_guest_tests(self):
        self.assertEqual(self.names, {"surf", "webkitgtk-smoke", "tinyx", "x11-libs",
                                      "x11-fonts", "x11-xft", "x11-apps", "dmenu"})
        planner = runpy.run_path(str(Path(__file__).resolve().parents[1] / "work/myos/scripts/ci-select.py"))
        tests = planner["load_tests"](self.ports)
        for name in ("webkitgtk", "surf"):
            self.assertIn("pkg", tests[name])
            self.assertIn("webkitgtk", tests[name])

    def test_all_arches(self):
        for arch in mirror.ARCHES:
            self.fixture(arch)
            mirror.export(arch)
            self.assertEqual(set((self.dest / f"{arch}-packages.txt").read_text().split()), self.names)
            lines = (self.dest / f"{arch}-index.txt").read_text().splitlines()
            self.assertEqual({line.split()[0] for line in lines[1:]}, self.names)
            self.assertEqual(len(list(self.dest.glob(f"{arch}-*.tar.gz"))), len(self.names))

    def test_corrupt_archive(self):
        self.fixture("x86_64")
        (self.src / "x86_64-surf.tar.gz").write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "digest"):
            mirror.export("x86_64")

    def test_missing_data(self):
        self.fixture("aarch64", icu=False)
        with self.assertRaisesRegex(ValueError, "ICU"):
            mirror.export("aarch64")

    def test_wrong_dependency(self):
        index = self.fixture("riscv64")
        index.write_text(index.read_text().replace("dmenu@1234", "dmenu@2222"))
        with self.assertRaisesRegex(ValueError, "dependency"):
            mirror.export("riscv64")
