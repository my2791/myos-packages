from pathlib import Path
import shutil
import subprocess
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
        self.local = {"lib": {}, "app": {"PORT_REQUIRES": "abi=96", "PORT_ARCH_JOBS": "1", "PORT_TEST": "test.sh",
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

    def test_custom_key_splits_only_declared_protocols(self):
        def key(needs):
            return build.package_key("app", "all", "original", {"PORT_REQUIRES": needs})
        self.assertEqual(key("abi=96"), "port-v1-app-all-original")
        self.assertNotEqual(key("abi=96"), key("abi=96 netfs=2"))
        self.assertNotEqual(key("abi=96 netfs=2"), key("abi=96 netfs=3"))

    def test_archive_transport_does_not_invalidate_generic_keys(self):
        with patch.object(build, "restore"), patch.object(build, "build"), \
             patch.object(build, "git", return_value="shared"), patch.object(build, "output") as output:
            output.return_value = "1" * 64
            initial = build.key("app", "aarch64")
            self.assertEqual(output.call_args.args[-1], "")
            build.archive("lib", "all").write_bytes(b"same outputs, other origin")
            self.assertEqual(initial, build.key("app", "aarch64"))
            output.return_value = "2" * 64
            self.assertNotEqual(initial, build.key("app", "aarch64"))
            self.local["app"]["PORT_LIBRARY"] = "1"
            build.key("app", "aarch64")
            self.assertEqual(output.call_args.args[-1], "compile")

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

    def test_base_only_rebuilds_changed_port_and_its_consumers(self):
        ports = {n: dict(dir="ports/" + n, deps=deps)
                 for n, deps in [("libc", []), ("consumer", ["libc"]), ("other", [])]}
        scripts = self.root / "scripts"
        scripts.mkdir()
        listing = scripts / "ports.sh"
        listing.write_text("""#!/bin/sh
if [ "$1" = --build-list ]; then
    for name in libc consumer other; do echo "$name ports/$name/build.sh"; done
else
    echo target/$2
fi
""")
        listing.chmod(0o755)
        # The independent port also reads a source outside its directory,
        # like the OS's two C smoke builds.
        shared = self.root / "ports/shared.c"
        shared.parent.mkdir()
        shared.write_text("first")
        for n in ports:
            path = self.root / "ports" / n
            path.mkdir(parents=True)
            script = path / "build.sh"
            source = {"libc": "ports/libc/input", "consumer": "target/libc", "other": "ports/shared.c"}[n]
            script.write_text(f"""#!/bin/sh
mkdir -p target
cmp -s {source} target/{n} && exit 0
echo {n} >> built
cp {source} target/{n}
""")
            script.chmod(0o755)
        (self.root / "ports/libc/input").write_text("initial")

        def git(*args):
            subprocess.run(["git", *args], cwd=self.root, check=True)

        git("init", "-q")
        git("add", "ports", "scripts")
        git("-c", "user.name=Test", "-c", "user.email=test@example.org", "commit", "-qm", "fixture")
        with patch.object(build.mirror, "graph", return_value=(ports, set(), set(ports))), \
             patch.object(build.mirror, "select"), patch.dict(build.os.environ, LEGACY_EXACT="false"):
            build.base()
            self.assertEqual((self.root / "built").read_text().splitlines(), list(ports))
            shutil.rmtree(self.root / "target")
            (self.root / "built").write_text("")
            (self.root / "ports/libc/input").write_text("changed")
            git("add", "ports")
            git("-c", "user.name=Test", "-c", "user.email=test@example.org", "commit", "-qm", "libc")
            build.base()
            self.assertEqual((self.root / "built").read_text().splitlines(), ["libc", "consumer"])
            self.assertEqual((self.root / "target/other").read_text(), "first")

            shutil.rmtree(self.root / "target")
            (self.root / "built").write_text("")
            before = build.base_inputs(ports)
            shared.write_text("second")
            git("add", "ports")
            git("-c", "user.name=Test", "-c", "user.email=test@example.org", "commit", "-qm", "shared")
            self.assertNotEqual(before, build.base_inputs(ports))
            build.base()
            self.assertEqual((self.root / "built").read_text().splitlines(), ["other"])
            self.assertEqual((self.root / "target/other").read_text(), "second")

            # A formerly bundled port must be handed off, never restored
            # over an output produced by an independent package job.
            self.local["other"] = {}
            shutil.rmtree(self.root / "target")
            (self.root / "built").write_text("")
            build.base()
            self.assertFalse((self.root / "target/other").exists())
            self.assertEqual((self.root / "prior/target/other").read_text(), "second")
            self.assertEqual((self.root / "built").read_text(), "")

    def test_consumer_can_match_before_and_after_library_moves(self):
        lib = self.local.pop("lib")
        with patch.object(build, "restore"), patch.object(build, "output", return_value="outputs:lib:abc"), \
             patch.object(build, "git", return_value="old helper"):
            old = build.key("app", "aarch64")
        self.local["lib"] = lib
        with patch.object(build, "git", return_value="new helper"), \
             patch.object(build, "output", return_value="outputs:lib:abc") as outputs:
            def replay():
                return build.key("app", "aarch64", former=["lib"], library=("new", "old"))
            self.assertEqual(replay(), old)
            outputs.return_value = "outputs:lib:changed"
            self.assertNotEqual(replay(), old)

    def test_host_changes_invalidate_guest_pass(self):
        self.local["app"].update(PORT_HOST="host.sh", PORT_TEST_INPUTS="server.py")
        for filename in ("host.sh", "server.py"):
            (self.test_script.parent / filename).write_text("initial")
        for filename in ("host.sh", "server.py"):
            old = build.test_key("app", "aarch64", "", "rev")
            (self.test_script.parent / filename).write_text("changed")
            self.assertNotEqual(build.test_key("app", "aarch64", "", "rev"), old)
