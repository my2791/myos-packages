from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build


class PackageJobs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.local = {"lib": {}, "app": {"PORT_ARCH_JOBS": "1", "PORT_TEST": "test.sh",
                                          "PORT_DEPS": "lib"}}
        self.enterContext(patch.multiple(build, ROOT=self.root, OS=self.root, WORK=self.root,
                                         LOCAL=self.local, create=True))
        for name in self.local:
            path = self.root / "packages" / name
            path.mkdir(parents=True)
            (path / "port.env").write_text(name)
            build.archive(name, "aarch64").write_bytes(name.encode())
        self.test_script = self.root / "packages/app/test.sh"
        self.test_script.write_text("test 1")

    def test_success_key_tracks_only_the_test_and_its_inputs(self):
        def key(arch="aarch64", group="", rev="rev"):
            return build.test_key("app", arch, group, rev)

        original = key()
        (self.root / "unrelated.tar.zst").touch()
        self.assertEqual(key(), original)
        self.assertNotEqual(key(rev="next"), original)
        self.assertNotEqual(key(group="slow"), original)
        build.archive("app", "x86_64").write_bytes(b"app")
        self.assertNotEqual(key(arch="x86_64"), original)
        for path in (self.test_script, build.archive("app", "aarch64"), build.archive("lib", "all")):
            data = path.read_bytes()
            path.write_bytes(data + b"change")
            self.assertNotEqual(key(), original)
            path.write_bytes(data)

    def test_missing_prerequisite_never_builds_inside_consumer(self):
        build.archive("lib", "all").unlink()
        with patch.object(build, "restore"), patch.object(build, "run") as run:
            with self.assertRaisesRegex(FileNotFoundError, "all-lib"):
                build.key("app", "aarch64")
            run.assert_not_called()

    def test_no_pass_marker_if_a_guest_result_is_missing(self):
        with patch.object(build, "stage"), patch.object(build, "tests", return_value=["hello"]), \
             patch.object(build, "run"), patch.dict(build.os.environ):
            log = self.root / "boot.log"
            log.write_text("TEST other PASS")
            with self.assertRaisesRegex(ValueError, "missing guest result"):
                build.guest("aarch64", "app")
            self.assertFalse((self.root / "passed").exists())
            log.write_text("TEST hello PASS")
            build.guest("aarch64", "app")
            self.assertTrue((self.root / "passed").is_file())
