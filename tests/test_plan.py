import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import plan


class Planner(unittest.TestCase):
    def test_each_package_owns_requirements(self):
        ports = plan.recipes()
        for name, port in ports.items():
            with self.subTest(name=name):
                self.assertIn("abi", plan.requirements(port))
                plan.requirements(port, True)
        self.assertNotIn("mlibc", plan.requirements(ports["surf"]))
        self.assertIn("mlibc", plan.requirements(ports["rustc"]))
        self.assertIn("modules", plan.requirements(ports["myos-src"]))

    def test_latest_matching_tree_and_independent_components(self):
        ports = {
            "a": {"PORT_REQUIRES": "abi=90", "PORT_BUILD_REQUIRES": "rust=nightly-1"},
            "b": {"PORT_DEPS": "a", "PORT_REQUIRES": "abi=95 mlibc=1"},
            "c": {"PORT_REQUIRES": "abi=96 modules=74"},
        }
        history = [("new", dict(abi="98", modules="74", mlibc="2", rust="nightly-2")),
                   ("old", dict(abi="95", modules="73", mlibc="1", rust="nightly-1"))]
        self.assertEqual(plan.resolve(ports, history), {"old": ["a", "b"], "new": ["c"]})
        with self.assertRaisesRegex(ValueError, "no compatible"):
            plan.resolve(ports, history[:1])
        ports["c"]["PORT_REQUIRES"] = "abi=97 mystery=1"
        with self.assertRaisesRegex(ValueError, "bad PORT_REQUIRES"):
            plan.resolve(ports, history)

    def test_cycles_and_unknown_dependencies(self):
        with self.assertRaisesRegex(ValueError, "cycle"):
            plan.order({"a": ["b"], "b": ["a"]})
        with self.assertRaisesRegex(ValueError, "missing"):
            plan.order({"a": ["b"]})

    def test_new_package_and_transitive_build(self):
        ports = {"a": {}, "b": {"PORT_DEPS": "a"}, "c": {"PORT_DEPS": "b", "PORT_ARCH_JOBS": "1"},
                 "d": {"PORT_RDEPS": "c"}, "other": {}}
        jobs = plan.matrices(ports, {"rev": list(ports)}, {"b"})
        self.assertEqual({j["name"] for j in jobs["roots"]}, {"a", "d"})
        self.assertEqual({j["arch"] for j in jobs["rest"] if j["name"] == "c"}, set(plan.ARCHES))
        self.assertEqual(plan.order({"a": [], "c": ["b"], "b": ["a"]}), ["a", "b", "c"])

    def test_scope_and_long_boot_policy(self):
        ports = plan.recipes()
        builds = {"rev": list(ports)}
        jobs = plan.matrices(ports, builds, {"surf"})
        self.assertEqual({j["name"] for j in jobs["roots"]}, {"webkitgtk"})
        self.assertEqual(jobs["extended"], [])
        jobs = plan.matrices(ports, builds, long=True)
        self.assertEqual({j["tag"] for j in jobs["extended"] if j["name"] == "myos-src"},
                         {"self-host", "toolchain", "toolchain-rust"})
        self.assertEqual({j["arch"] for j in jobs["guest"]}, set(plan.ARCHES))
        self.assertEqual([j["arch"] for j in jobs["roots"] if j["name"] == "myos-src"], ["all"])
