import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import mirror
import plan
import release


class Mirror(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.src = self.root / "target/packages"
        self.src.mkdir(parents=True)
        (self.root / "work").mkdir()
        (self.root / "THIRD_PARTY_NOTICES.md").write_text("licenses")
        self.rev = "a" * 40
        self.ports = plan.recipes()
        (self.root / "work/names").write_text(" ".join(self.ports))
        self.enterContext(patch.object(mirror, "ROOT", self.root))
        self.enterContext(patch.object(mirror, "OS", self.root))
        self.enterContext(patch.object(mirror, "git", return_value=self.rev))
        self.enterContext(patch.object(mirror, "recipes", return_value=self.ports))
        graph = {n: dict(rdeps=p.get("PORT_RDEPS", "").split()) for n, p in self.ports.items()}
        self.apps = {n for n, p in self.ports.items() if p.get("PORT_FILES")}
        for n, p in self.ports.items():
            self.apps.update(p.get("PORT_TEST_DEPS", "").split())
            self.apps.update(graph[n]["rdeps"])
        for name in self.apps:
            graph.setdefault(name, dict(rdeps=[]))
        self.graph = graph
        self.enterContext(patch.object(mirror, "graph", return_value=(graph, self.apps, set())))

    def fixture(self, arch, missing=None):
        lines = ["# myos release=1 commit=aaaaaaaa mlibc=1 modules=75 netfs=2 abi=96 per_package=1",
                 "unrelated 1234 0 abc irrelevant - abi=999"]
        for name, port in self.ports.items():
            origin = self.root / plan.origin_file(name, arch, port)
            origin.parent.mkdir(exist_ok=True)
            origin.write_text("c" * 40 if arch == "aarch64" else self.rev)
            if "PORT_EXPORT" in port:
                (self.root / "target" / port["PORT_EXPORT"].replace("{arch}", arch)).mkdir(exist_ok=True)
        for name in sorted(self.apps):
            path = self.src / f"{arch}-{name}.tar.gz"
            port = self.ports.get(name, {})
            needs = port.get("PORT_REQUIRES", "abi=96")
            with tarfile.open(path, "w:gz") as tar:
                for member in ["app", *port.get("PORT_CHECK_FILES", "").split()]:
                    if member == missing:
                        continue
                    item = tarfile.TarInfo(member.replace("{arch}", arch).replace("*", "79l"))
                    data = f"requires {needs}\n".encode() if member == "app" else b"x"
                    item.size = len(data)
                    tar.addfile(item, io.BytesIO(data))
            checksum = hashlib.sha256(path.read_bytes()).hexdigest()
            deps = ",".join(d + "@1234" for d in self.graph[name]["rdeps"]) or "-"
            lines.append(f"{name} 1234 {path.stat().st_size} {checksum} {path.name} {deps} {needs}")
        index = self.src / f"{arch}-index.txt"
        index.write_text("\n".join(lines) + "\n")
        return index

    def test_required_contents(self):
        for path in ("bin/custom/cargo", "lib/webkitgtk/icudt*.dat", "src/myos/scripts/self-host.sh"):
            with self.subTest(path=path):
                self.fixture("x86_64", path)
                with self.assertRaisesRegex(ValueError, "missing"):
                    mirror.export("x86_64")

    def test_wrong_protocol_in_image_or_manifest(self):
        index = self.fixture("aarch64")
        index.write_text(index.read_text().replace("netfs=2", "netfs=3", 1))
        with self.assertRaisesRegex(ValueError, "incompatible OS image"):
            mirror.export("aarch64")
        index.write_text(index.read_text().replace("netfs=2", "netfs=3"))
        for port in self.ports.values():
            port["PORT_REQUIRES"] = port["PORT_REQUIRES"].replace("netfs=2", "netfs=3")
        with self.assertRaisesRegex(ValueError, "manifest requirements"):
            mirror.export("aarch64")

    def test_corrupt_archive(self):
        self.fixture("riscv64")
        (self.src / "riscv64-surf.tar.gz").write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "digest"):
            mirror.export("riscv64")

    def test_wrong_dependency_and_abi(self):
        for bad, good, message in (("llvm@0000", "llvm@1234", "dependency"),
                                   ("mlibc=2", "mlibc=1", "requirements")):
            index = self.fixture("aarch64")
            index.write_text(index.read_text().replace(good, bad))
            with self.assertRaisesRegex(ValueError, message):
                mirror.export("aarch64")

    def parts(self):
        src = self.root / "mirrors"
        src.mkdir()
        for arch in plan.ARCHES:
            self.fixture(arch)
            mirror.export(arch)
            (self.root / "dist").rename(src / f"mirror-{self.rev}-{arch}")
        return src

    def test_release_all_architectures(self):
        dest = self.root / "result"
        release.assemble(self.parts(), dest, self.ports, True)
        metadata = json.loads((dest / "builds.json").read_text())
        self.assertEqual(metadata["rustc"]["myos"], self.rev)
        self.assertEqual(metadata["rustc"]["built_with"]["aarch64"], "c" * 40)
        self.assertEqual(metadata["rustc"]["built_with"]["x86_64"], self.rev)
        for arch in plan.ARCHES:
            self.assertEqual(set((dest / f"{arch}-packages.txt").read_text().split()), self.apps)
            self.assertTrue((dest / f"{arch}-webkitgtk.tar.zst").stat().st_size)
            self.assertNotIn("unrelated", (dest / f"{arch}-index.txt").read_text())

    def test_missing_architecture(self):
        src = self.parts()
        (src / f"mirror-{self.rev}-riscv64").rename(self.root / "absent")
        with self.assertRaisesRegex(ValueError, "incomplete"):
            release.assemble(src, self.root / "result", self.ports, True)

    def add_part(self, src, name, version):
        rev = "b" * 40
        for arch in plan.ARCHES:
            part = src / f"mirror-{rev}-{arch}"
            part.mkdir()
            archive = part / f"{arch}-{name}.tar.gz"
            archive.write_bytes(b"new")
            sha = hashlib.sha256(archive.read_bytes()).hexdigest()
            (part / f"myos-{rev}-notices.md").write_text("licenses")
            (part / "builds.json").write_text(json.dumps({
                name: dict(myos=rev, built_with=rev, requires={"abi": "101"}, build={})
            }))
            (part / f"{arch}-index.txt").write_text(
                "# myos release=2 commit=bbbbbbbb abi=101 per_package=1\n"
                f"{name} {version} 3 {sha} {archive.name} - abi=101\n")

    def test_multiple_os_commits(self):
        src = self.parts()
        self.add_part(src, "extra", "abc123")
        out = self.root / "result"
        release.assemble(src, out, self.ports, True)
        index = (out / "aarch64-index.txt").read_text()
        self.assertRegex(index, r"extra .* abi=101\n")
        self.assertRegex(index, r"surf .* abi=96 netfs=2\n")
        meta = json.loads((out / "builds.json").read_text())
        self.assertNotEqual(meta["extra"]["myos"], meta["surf"]["myos"])

    def test_conflicting_shared_dependency(self):
        src = self.parts()
        self.add_part(src, "x11-fonts", "abc123")
        with self.assertRaisesRegex(ValueError, "conflicting builds"):
            release.assemble(src, self.root / "result", self.ports, True)
