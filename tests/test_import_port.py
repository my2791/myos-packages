from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import import_port
from import_port import sources


class FormerPort(unittest.TestCase):
    def test_old_stamp_reads_current_os_port_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in ("user/source", "targets/spec", "Dockerfile", "rust-toolchain.toml",
                         "ports/sbase/trunctfdf2.c", "toolchain/std/lib.sh", "toolchain/newlib/tool-wrappers.sh",
                         "scripts/myos-c-userspace-lib.sh", "packages/app/cache.sh"):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).touch()
            pin = root / "ports/lib/versions.env"
            pin.parent.mkdir()
            pin.write_text("old")
            registry = root / "scripts/ci-registry.sh"
            registry.write_text("""#!/bin/sh
set -e
cat ports/lib/versions.env > "$CURRENT/seen"
echo 'no manifest'
""")
            registry.chmod(0o755)
            import_port.git(root, "init", "-q")
            import_port.git(root, "add", ".")
            reference = import_port.git(root, "write-tree")
            pin.write_text("new")
            with patch.multiple(import_port, OS=root, REFERENCE=reference), \
                 patch.multiple(import_port.build, WORK=root, outputs=lambda *_: []):
                self.assertFalse(import_port.import_port("app", "all", "key"))
            self.assertEqual((root / "seen").read_text(), "new")

    def test_only_build_inputs_must_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = root / "port.env"
            config.write_text('PORT_DEPS="library"\n')
            script = root / "build.sh"
            script.write_text("build")
            old = sources(root)
            config.write_text(config.read_text() + 'PORT_REQUIRES="abi=90"\nPORT_TEST_DEPS="test-tool"\n')
            (root / "test.sh").write_text("guest test")
            (root / "cache.sh").write_text("extracted stamp")
            self.assertEqual(old, sources(root))
            script.chmod(0o755)
            self.assertNotEqual(old, sources(root))
            script.chmod(0o644)
            script.write_text("new build")
            self.assertNotEqual(old, sources(root))
            script.write_text("build")
            config.write_text('PORT_DEPS="new-library"\n')
            self.assertNotEqual(old, sources(root))
