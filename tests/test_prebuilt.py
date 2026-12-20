import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build
import prebuilt
import plan


class Prebuilt(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "target").mkdir()
        self.ports = prebuilt.recipes()
        self.enterContext(patch.multiple(build, LOCAL=self.ports, WORK=self.root,
                                         OS=self.root, create=True))
        self.enterContext(patch.object(prebuilt, "OS", self.root))
        self.pin = {"myos": "c" * 40, "inputs": "verified", "aarch64": {"id": 123}}
        self.enterContext(patch.object(prebuilt, "inputs", return_value="verified"))
        self.download = self.enterContext(patch.object(prebuilt, "download"))

    def test_import_preserves_origin_and_only_declared_prefix(self):
        for name, base in [("rustc", "target/"), ("webkitgtk", "")]:
            with self.subTest(package=name):
                port = self.ports[name]
                ready = port["PORT_READY"].replace("{arch}", "aarch64")
                prefix = port["PORT_OUTPUTS"].replace("{arch}", "aarch64")
                stage = self.root / "old"
                binary = stage / base / ready
                binary.parent.mkdir(parents=True)
                binary.write_bytes(b"original")
                (stage / "unrelated").touch()
                tar = subprocess.check_output(["tar", "--zstd", "-cf", "-", base + prefix,
                                               "unrelated"], cwd=stage)
                path = self.root / "artifact.zip"
                with zipfile.ZipFile(path, "w") as z:
                    z.writestr(f"aarch64-{name}.tar.zst", tar)
                self.pin["base"] = base
                self.pin["aarch64"]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
                self.download.side_effect = lambda _, dest: dest.write_bytes(path.read_bytes())
                key = f"port-v1-{name}-aarch64-" + "b" * 64
                prebuilt.restore(name, "aarch64", key, self.pin)
                archive = build.archive(name, "aarch64")
                out = self.root / name
                out.mkdir()
                subprocess.run(["tar", "--zstd", "-xf", archive], cwd=out, check=True)
                self.assertEqual((out / "target" / ready).read_bytes(), b"original")
                self.assertEqual((out / prebuilt.origin_file(name, "aarch64", port)).read_text().strip(),
                                 self.pin["myos"])
                self.assertFalse((self.root / "target/unrelated").exists())
                self.download.reset_mock()
                prebuilt.restore(name, "aarch64", key, self.pin)
                self.download.assert_not_called()

    def test_changed_or_expired_build_falls_back_to_source(self):
        key = "port-v1-webkitgtk-aarch64-" + "a" * 64
        prebuilt.restore("webkitgtk", "aarch64", key, dict(self.pin, inputs="changed"))
        self.download.assert_not_called()
        for code in (404, 410):
            self.download.side_effect = HTTPError("url", code, "expired", {}, None)
            prebuilt.restore("webkitgtk", "aarch64", key, self.pin)
            self.assertFalse(build.archive("webkitgtk", "aarch64").exists())
        self.download.side_effect = HTTPError("url", 503, "outage", {}, None)
        with self.assertRaises(HTTPError):
            prebuilt.restore("webkitgtk", "aarch64", key, self.pin)

    def test_reject_corruption_before_unpacking(self):
        key = "port-v1-webkitgtk-aarch64-" + "a" * 64
        self.download.side_effect = lambda _, dest: dest.write_bytes(b"bad")
        self.pin["aarch64"]["sha256"] = "f" * 64
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            prebuilt.restore("webkitgtk", "aarch64", key, self.pin)
        self.assertFalse(build.archive("webkitgtk", "aarch64").exists())

    def test_pins_cover_all_targets(self):
        for path in prebuilt.ROOT.glob("packages/*/prebuilt.toml"):
            pin = tomllib.loads(path.read_text())
            for arch in plan.ARCHES:
                self.assertRegex(pin[arch]["sha256"], r"^[a-f0-9]{64}$")
                self.assertGreater(pin[arch]["id"], 0)
