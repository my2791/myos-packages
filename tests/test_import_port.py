from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from import_port import sources


class FormerPort(unittest.TestCase):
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
