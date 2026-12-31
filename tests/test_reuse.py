import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import reuse


class Reuse(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, GITHUB_REPOSITORY="owner/repo"))
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.dest = self.root / "all-demo.tar.zst"
        self.sha = "a" * 40
        self.run = dict(id=42, event="pull_request", head_sha=self.sha, head_branch="work",
                        path=".github/workflows/packages.yml", conclusion="success",
                        head_repository={"full_name": "owner/repo"})
        self.pr = dict(merged_at="now", head=dict(sha=self.sha),
                       base=dict(ref="main", repo={"full_name": "owner/repo"}))
        self.key = "port-v1-demo-all-" + "1" * 64
        self.item = dict(id=11, name=self.key, workflow_run=dict(id=42), expired=False)
        self.api = self.enterContext(patch.object(reuse, "api", side_effect=self.lookup))
        self.request = self.enterContext(patch.object(reuse, "request"))
        self.prepare(self.dest.name)

    def prepare(self, filename):
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as archive:
            archive.writestr(filename, b"built")
        self.item["digest"] = "sha256:" + hashlib.sha256(data.getvalue()).hexdigest()
        self.request.side_effect = lambda _: io.BytesIO(data.getvalue())

    def lookup(self, url):
        if url.startswith("actions/artifacts?"):
            return dict(total_count=1, artifacts=[self.item])
        if url == "actions/runs/42":
            return self.run
        if url == f"commits/{self.sha}/pulls":
            return [self.pr]
        raise AssertionError(url)

    def test_merged_pr_reused_from_main(self):
        self.assertTrue(reuse.restore(self.key, self.dest))
        self.assertEqual(self.dest.read_bytes(), b"built")
        self.assertFalse(reuse.restore(self.key + "changed", self.dest))
        self.assertEqual(self.request.call_count, 1)

    def test_base_can_cross_os_commits_and_pass_is_exact(self):
        self.run.update(event="push", head_branch="main")
        for key, filename in [("base-v3-key", "base.tar.zst"), ("passed-v1-demo-key", "passed")]:
            self.prepare(filename)
            self.item["name"] = f"base-{self.sha}-{key}" if filename == "base.tar.zst" else key
            self.assertFalse(reuse.restore(key + "other", self.root / filename))
            self.assertTrue(reuse.restore(key, self.root / filename))

    def test_ineligible_runs_never_download(self):
        for change in [dict(conclusion="failure"), dict(conclusion=None), dict(path="other"),
                       dict(head_repository={"full_name": "fork/repo"}), dict(event="push")]:
            with self.subTest(change=change), patch.dict(self.run, change):
                self.assertFalse(reuse.restore(self.key, self.dest))
        for change in [dict(merged_at=None), dict(head=dict(sha="b" * 40)),
                       dict(base=dict(ref="other"))]:
            with self.subTest(change=change), patch.dict(self.pr, change):
                self.assertFalse(reuse.restore(self.key, self.dest))
        self.request.assert_not_called()

    def test_expiry_is_a_miss_and_errors_never_trigger_compilation(self):
        with patch.dict(self.item, expired=True):
            self.assertFalse(reuse.restore(self.key, self.dest))
            self.request.assert_not_called()
        for code in (404, 410):
            self.request.side_effect = HTTPError("url", code, "gone", {}, None)
            self.assertFalse(reuse.restore(self.key, self.dest))
        self.request.side_effect = HTTPError("url", 503, "service", {}, None)
        with self.assertRaises(HTTPError):
            reuse.restore(self.key, self.dest)
        self.prepare("../other")
        with self.assertRaisesRegex(ValueError, "contents"):
            reuse.restore(self.key, self.dest)
        self.item["digest"] = "sha256:" + "0" * 64
        with self.assertRaisesRegex(ValueError, "digest"):
            reuse.restore(self.key, self.dest)
        self.assertFalse(self.dest.exists())

    def test_migration_checks_transitive_inputs(self):
        ports = {"demo": dict(deps=["lib"], dir="packages/demo"),
                 "lib": dict(deps=["os-lib"], dir="packages/lib"),
                 "os-lib": dict(deps=[], dir="ports/os-lib")}
        with patch.object(reuse.build, "LOCAL", {"demo": {}, "lib": {}}, create=True), \
             patch.object(reuse.build.mirror, "graph", return_value=(ports, {}, {})), \
             patch.object(reuse, "git", return_value="current"), patch.object(reuse, "tree") as tree:
            tree.side_effect = ["recipe\nold packages/demo/prebuilt.toml", "recipe", "os", "os"]
            self.assertTrue(reuse.legacy_inputs("demo", "prev", "rev"))
            self.assertIn("packages/lib", tree.call_args_list[0].args[2])
            self.assertIn("ports/os-lib", tree.call_args_list[-1].args[2])
            tree.side_effect = ["recipe", "recipe", "os", "changed"]
            self.assertFalse(reuse.legacy_inputs("demo", "prev", "rev"))
            tree.side_effect = ["old", "recipe"]
            self.assertFalse(reuse.legacy_inputs("demo", "prev", "rev"))

    def test_reviewed_import_fails_closed_and_preserves_compiler(self):
        build = reuse.build
        spec = dict(run=42, source=self.sha, artifacts={"demo": {"all": 11}},
                    inputs=hashlib.sha256(b"inputs").hexdigest())
        port = {"PORT_REQUIRES": "abi=96 netfs=2"}
        self.run.update(event="push", head_branch="main")
        self.api.side_effect = lambda url: self.run if url == "actions/runs/42" else self.item
        self.enterContext(patch.multiple(build, OS=self.root, LOCAL={"demo": port}, create=True))
        self.enterContext(patch.object(reuse, "OS", self.root))
        self.enterContext(patch.object(reuse, "migration", return_value=spec))
        self.enterContext(patch.object(reuse, "git", return_value="inputs"))
        value = "2" * 64
        key = build.package_key("demo", "all", value, port)

        def restore():
            return reuse.reviewed("demo", "all", key, self.dest)

        with patch.dict(spec, inputs="changed"), self.assertRaisesRegex(ValueError, "OS inputs"):
            restore()
        with patch.dict(self.item, expired=True), self.assertRaisesRegex(ValueError, "unavailable"):
            restore()
        with self.assertRaisesRegex(ValueError, "protocol consumer"):
            restore()
        self.request.assert_not_called()

        refresh = self.root / "packages/demo/refresh.sh"
        refresh.parent.mkdir(parents=True)
        refresh.write_text("#!/bin/sh\necho current >target/sdk\n")
        refresh.chmod(0o755)
        stamp = "target/.myos-demo-version"
        origin = str(build.origin_file("demo", "all", port))
        (self.root / origin).parent.mkdir(parents=True)
        for path, data in [(origin, self.sha), (stamp, "1" * 64), ("target/sdk", "stale"),
                           ("target/compiler", "original"), ("target/obsolete", "unused")]:
            (self.root / path).write_text(data)
        archive = subprocess.check_output(["tar", "--zstd", "-cf", "-", "target"], cwd=self.root)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr(self.dest.name, archive)
        self.item["digest"] = "sha256:" + hashlib.sha256(buf.getvalue()).hexdigest()
        self.request.side_effect = lambda _: io.BytesIO(buf.getvalue())
        outputs = [stamp, "target/compiler", "target/sdk"]
        with patch.object(build, "outputs", return_value=outputs), patch.object(build, "cache", return_value=value):
            with patch.dict(self.item, name=key), self.assertRaisesRegex(ValueError, "stamp"):
                restore()
            self.assertTrue(restore())
        contents = subprocess.check_output(["tar", "--zstd", "-tf", self.dest], text=True)
        self.assertEqual(set(contents.splitlines()), {*outputs, origin})
        for path, data in [(origin, self.sha), (stamp, value), ("target/sdk", "current"),
                           ("target/compiler", "original")]:
            result = subprocess.check_output(["tar", "--zstd", "-xOf", self.dest, path], text=True)
            self.assertEqual(result.strip(), data)

    def test_migration_checks_sources_before_download_and_preserves_origin(self):
        import build
        from plan import origin_file

        name, arch = "demo", "all"
        port = {"PORT_BUILD": "build.sh"}
        target = self.root / "target"
        target.mkdir()
        stamp = "target/.myos-demo-version"
        origin = origin_file(name, arch, port)
        (self.root / origin).parent.mkdir()
        (self.root / origin).write_text(self.sha)
        (self.root / stamp).write_text("old")
        package = self.root / "packages" / name
        package.mkdir(parents=True)
        (package / "cache.sh").touch()
        (target / name).write_bytes(b"original")
        self.item["name"] = "package-demo-all"
        run_artifacts = {"total_count": 1, "artifacts": [{"name": "base-" + self.sha}]}
        with patch.multiple(build, OS=self.root, WORK=self.root, LOCAL={name: port}, create=True), \
             patch.object(reuse, "OS", self.root), patch.object(reuse, "trusted", return_value=True), \
             patch.object(reuse, "api", side_effect=[self.run, run_artifacts] * 2), \
             patch.object(reuse, "candidates", return_value=[self.item]), \
             patch.object(reuse, "legacy_inputs", side_effect=[False, True]), \
             patch.object(build, "output", return_value=stamp), patch.dict(os.environ), \
             patch.object(build, "outputs", return_value=[stamp, "target/demo"]):
            self.assertFalse(reuse.migrate(name, arch, self.key, self.dest))
            self.request.assert_not_called()
            data = subprocess.check_output(["tar", "--zstd", "-cf", "-", "target"], cwd=self.root)
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as archive:
                archive.writestr(self.dest.name, data)
            self.item["digest"] = "sha256:" + hashlib.sha256(buf.getvalue()).hexdigest()
            self.request.side_effect = lambda _: io.BytesIO(buf.getvalue())
            self.assertTrue(reuse.migrate(name, arch, self.key, self.dest))
            for path, value in [(stamp, "1" * 64), (origin, self.sha), ("target/demo", "original")]:
                result = subprocess.check_output(["tar", "--zstd", "-xOf", self.dest, path], text=True)
                self.assertEqual(result.strip(), value)
