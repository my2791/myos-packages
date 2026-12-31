import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import plan
import workflow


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

    def test_protocol_is_exact_and_local_to_the_consumer(self):
        ports = plan.recipes()
        server = ports["tinyx"]
        version = plan.user_abis(server)["netfs"]
        # The rustc package also ships static Cargo, whose curl uses socketpair.
        self.assertEqual(plan.user_abis(ports["rustc"]), {"netfs": version})
        for n in ("dwm", "x11-libs", "x11-xft", "x11-fonts", "st", "dmenu"):
            self.assertEqual(plan.user_abis(ports[n]), {})
        for caps in ({"abi": "999"}, {"abi": "999", "netfs": str(int(version) + 1)}):
            self.assertFalse(plan.compatible(server, caps))
            self.assertTrue(plan.compatible(ports["dwm"], caps))
        self.assertTrue(plan.compatible(server, {"abi": "999", "netfs": version}))
        with self.assertRaises(ValueError):
            plan.requirements({"PORT_REQUIRES": "abi=1 netfs=2 netfs=2"})

    def test_cycles_and_unknown_dependencies(self):
        with self.assertRaisesRegex(ValueError, "cycle"):
            plan.order({"a": ["b"], "b": ["a"]})
        with self.assertRaisesRegex(ValueError, "missing"):
            plan.order({"a": ["b"]})

    def test_new_package_and_transitive_build(self):
        ports = {"a": {}, "b": {"PORT_DEPS": "a"}, "c": {"PORT_DEPS": "b", "PORT_ARCH_JOBS": "1"},
                 "d": {"PORT_RDEPS": "c"}, "other": {}}
        jobs = plan.matrices(ports, {"rev": list(ports)}, {"b"})
        self.assertEqual(set(jobs["packages"]), {"a", "b", "c", "d"})
        self.assertEqual({j["arch"] for j in jobs["packages"]["c"]["build"]}, set(plan.ARCHES))
        self.assertEqual(jobs["packages"]["c"]["build"][0]["pattern"], "port-v1-{a,b}-{x86_64,all}-*")
        self.assertEqual(jobs["packages"]["d"]["names"], "a b c d")
        self.assertEqual(jobs["packages"]["d"]["build"][0]["pattern"], "")

    def test_package_edges_and_generated_workflow(self):
        ports = plan.recipes()
        graph = plan.links(ports)
        self.assertTrue({"webkitgtk", "tinyx", "gtk3"} <= graph["surf"])
        self.assertEqual(graph["rustc"], {"llvm"})
        self.assertTrue({"rustc", "llvm-dev", "ripgrep"} <= graph["myos-src"])
        text = workflow.WORKFLOW.read_text()
        self.assertEqual(workflow.render(text, ports), text, "run python3 scripts/workflow.py")
        new = dict(ports, extra={"PORT_DEPS": "surf", "PORT_TEST_DEPS": "rustc"})
        self.assertIn("needs: [plan, base, pkg_rustc, pkg_surf]", workflow.render(text, new))
        with self.assertRaisesRegex(ValueError, "cycle"):
            plan.matrices({"a": {"PORT_DEPS": "b"}, "b": {"PORT_TEST_DEPS": "a"}}, {})

    def test_scope_and_long_boot_policy(self):
        ports = plan.recipes()
        builds = {"rev": list(ports)}
        jobs = plan.matrices(ports, builds, {"surf"})["packages"]
        graph = plan.links(ports)
        self.assertEqual(set(jobs), plan.closure(graph, ["surf"]))
        self.assertEqual(jobs["webkitgtk"]["test"], [])
        self.assertEqual({j["arch"] for j in jobs["surf"]["test"]}, set(plan.ARCHES))
        self.assertEqual(jobs["surf"]["test"][0]["pattern"], plan.pattern(set(jobs), "x86_64"))
        self.assertEqual(set(plan.matrices(ports, builds, {"llvm"}, tests_only=True)["packages"]),
                         plan.closure(graph, ["llvm"]))
        jobs = plan.matrices(ports, builds, {"webkitgtk"})["packages"]
        self.assertEqual(set(jobs), plan.closure(graph, ["surf", "webkitgtk", "webkitgtk-smoke"]))
        jobs = plan.matrices(ports, builds, long=True)["packages"]
        self.assertEqual({j["group"] for j in jobs["myos-src"]["test"]},
                         {"", "self-host", "toolchain", "toolchain-rust"})
        self.assertEqual([j["arch"] for j in jobs["myos-src"]["build"]], ["all"])
        self.assertEqual(set(jobs["myos-src"]["names"].split()), plan.closure(graph, ["myos-src"]))

    def test_combined_apps_have_distinct_command_paths(self):
        # run-myos binds a whole missing directory. Two apps providing
        # bin/coreutils would hide one another in the full heap smoke.
        ports = plan.recipes()
        self.assertIn(":bin/coreutils", ports["coreutils"]["PORT_FILES"])
        self.assertIn(":bin/custom/rg", ports["ripgrep"]["PORT_FILES"])
