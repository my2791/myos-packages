import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class BaseArchive(unittest.TestCase):
    def test_host_imports_do_not_change_restored_dependencies(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "scripts").mkdir()
            (root / "work").mkdir()
            shutil.copy(Path(__file__).resolve().parents[1] / "scripts/base.sh", root / "scripts")
            # A later build runs a generator installed by an earlier port.
            builder = root / "scripts/build.py"
            builder.write_text("""
from pathlib import Path
import subprocess
import sys

host = Path("target/tool-host")
host.mkdir(parents=True, exist_ok=True)
(host / "generator.py").write_text("value = 42")
subprocess.run([sys.executable, "-c", "import generator"], cwd=host, check=True)
subprocess.run(["tar", "--zstd", "-cf", "work/base.tar.zst", "target"], check=True)
""")
            archive = root / "work/base.tar.zst"

            def prepare(hit):
                subprocess.run(["./scripts/base.sh"], cwd=root, check=True,
                               env=dict(os.environ, BASE_CACHE_HIT=hit))
                entries = subprocess.check_output(["tar", "--zstd", "-tf", archive], text=True)
                self.assertIn("target/tool-host/generator.py", entries.splitlines())
                self.assertNotIn("__pycache__", entries)

            prepare("false")
            cache = root / "target/tool-host/__pycache__"
            self.assertFalse(cache.exists())
            # A previously saved archive can already contain bytecode.
            cache.mkdir()
            (cache / "generator.pyc").write_bytes(b"stale")
            subprocess.run(["tar", "--zstd", "-cf", archive, "target"], cwd=root, check=True)
            builder.unlink()
            prepare("true")
            clean = archive.read_bytes()
            prepare("true")
            self.assertEqual(archive.read_bytes(), clean)
