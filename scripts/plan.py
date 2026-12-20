"""Resolve package requirements against myos history and derive CI matrices."""
import json
import os
from pathlib import Path
import re
import subprocess
import tomllib

ROOT = Path(__file__).resolve().parents[1]
OS = ROOT / "work/myos"
ARCHES = ("x86_64", "aarch64", "riscv64")
REPO = os.getenv("MYOS_REPO", "https://github.com/davide-matasci/myos.git")


def descriptor(path):
    # port.env uses the same single-line assignments as myos's CI planner.
    return {
        key: value.strip().strip('"').strip("'")
        for key, value in re.findall(r'^([A-Z_]+)=(.*)$', path.read_text(), re.M)
    }


def recipes():
    result = {}
    for path in sorted((ROOT / "packages").glob("*/port.env")):
        name = path.parent.name
        port = descriptor(path)
        if not re.fullmatch(r"[a-z0-9][a-z0-9.+-]*", name) or port.get("PORT_NAME", name) != name:
            raise ValueError(f"invalid package name {name}")
        if not (path.parent / port["PORT_BUILD"]).is_file():
            raise ValueError(f"{name}: missing build script")
        result[name] = port
    return result


def requirements(port, build=False):
    key = "PORT_BUILD_REQUIRES" if build else "PORT_REQUIRES"
    allowed = {"rust", "llvm"} if build else {"abi", "mlibc", "modules"}
    result = {}
    for item in port.get(key, "").split():
        name, _, value = item.partition("=")
        if name not in allowed or not value or name in result:
            raise ValueError(f"bad {key}: {item}")
        if not build and not re.fullmatch("[1-9][0-9]{0,8}", value):
            raise ValueError(f"bad ABI: {value}")
        result[name] = value
    if not build and "abi" not in result:
        raise ValueError("PORT_REQUIRES needs abi=<minimum syscall count>")
    return result


def compatible(port, caps):
    needs = requirements(port) | requirements(port, True)
    return all(int(caps[k]) >= int(v) if k == "abi" else caps[k] == v
               for k, v in needs.items())


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True).strip()


def candidates(repo, ref):
    # Only inspect the last commit of each distinct interface era.
    paths = ["src/release.rs", "kernel/src/user/syscall.rs", "modules/abi/src/lib.rs",
             "toolchain/libcxx/versions.env", "rust-toolchain.toml"]
    rev = git(repo, "rev-parse", ref)
    while rev:
        release, syscalls, modules, llvm, rust = (git(repo, "show", f"{rev}:{p}") for p in paths)
        mlibc = re.search(r"pub const MLIBC_ABI: u32 = (\d+);", release)
        if not mlibc:
            break
        yield rev, {
            "abi": str(1 + max(map(int, re.findall(r"^\s*const SYS_\w+: usize = (\d+);", syscalls, re.M)))),
            "mlibc": mlibc[1],
            "modules": re.search(r"pub const ABI_VERSION: u32 = (\d+);", modules)[1],
            "llvm": re.search(r"^LLVM_TAG=(\S+)", llvm, re.M)[1],
            "rust": tomllib.loads(rust)["toolchain"]["channel"],
        }
        last = git(repo, "log", "-1", "--first-parent", "--format=%P", rev, "--", *paths)
        rev = last.split()[0] if last else None


def order(graph):
    done = []

    def visit(name, stack):
        if name in stack:
            raise ValueError(f"cycle: {' -> '.join(stack + [name])}")
        if name not in graph:
            raise ValueError(f"missing dependency {name} of {stack[-1]}")
        if name not in done:
            for dep in sorted(graph[name]):
                visit(dep, stack + [name])
            done.append(name)

    for name in sorted(graph):
        visit(name, [])
    return done


def closure(graph, names):
    found = set()
    todo = list(names)
    while todo:
        name = todo.pop()
        if name not in found:
            found.add(name)
            todo.extend(graph[name])
    return found


def components(graph):
    # Packages linked or tested together need one compatible build tree.
    links = {n: set(deps) for n, deps in graph.items()}
    for n, deps in graph.items():
        for dep in deps:
            links[dep].add(n)
    pending = set(links)
    while pending:
        group = closure(links, [min(pending)])
        pending -= group
        yield sorted(group)


def links(ports):
    keys = ("PORT_DEPS", "PORT_RDEPS", "PORT_TEST_DEPS")
    return {n: {dep for k in keys for dep in p.get(k, "").split() if dep in ports}
            for n, p in ports.items()}


def resolve(ports, history):
    pending = list(components(links(ports)))
    builds = {}
    for rev, caps in history:
        for group in pending.copy():
            if all(compatible(ports[n], caps) for n in group):
                builds.setdefault(rev, []).extend(group)
                pending.remove(group)
        if not pending:
            return builds
    raise ValueError(f"no compatible myos build for {pending}")


def origin_file(name, arch, port):
    target = arch if port.get("PORT_ARCH_JOBS") == "1" else "all"
    return Path("target/.myos-builds") / f"{target}-{name}"


def extended(name):
    path = ROOT / "packages" / name / "extended.toml"
    return tomllib.loads(path.read_text()) if path.exists() else {}


def matrices(ports, builds, changed=None, long=False):
    result = {k: [] for k in ("base", "roots", "rest", "guest", "extended")}
    graph = {n: set(p.get("PORT_DEPS", "").split()) & ports.keys() for n, p in ports.items()}
    sequence = order(graph)
    order({n: set(p.get("PORT_RDEPS", "").split()) & ports.keys() for n, p in ports.items()})
    for rev, names in builds.items():
        if changed is not None:
            groups = components(links({n: ports[n] for n in names}))
            names = [n for group in groups if changed.intersection(group) for n in group]
        if not names:
            continue
        base = dict(rev=rev, names=" ".join(sorted(names)))
        result["base"].append(base)
        for name in sequence:
            if name not in names:
                continue
            port = ports[name]
            arches = ARCHES if port.get("PORT_ARCH_JOBS") == "1" else ("all",)
            for arch in arches:
                job = dict(**base, name=name, arch=arch)
                result["rest" if graph[name] else "roots"].append(job)
            if long:
                for tag, spec in extended(name).items():
                    result["extended"].append(dict(**base, name=name, tag=tag, arch=spec["arch"]))
        result["guest"].extend(dict(**base, arch=a) for a in ARCHES)
    return result


if __name__ == "__main__":
    ports = recipes()
    repo = ROOT / "work/history"
    subprocess.run(["git", "clone", "--filter=blob:none", "--no-checkout", "--single-branch",
                    "--branch", "master", REPO, repo], check=True)
    ref = "HEAD"
    # A paired OS PR may provide new interfaces before they land on master.
    # Published builds always resolve exclusively from master.
    branch = os.getenv("GITHUB_HEAD_REF")
    if os.getenv("GITHUB_EVENT_NAME") == "pull_request" and branch:
        refname = "refs/heads/" + branch
        if git(repo, "ls-remote", "--heads", "origin", refname):
            git(repo, "fetch", "--no-tags", "origin", refname)
            ref = "FETCH_HEAD"
    builds = resolve(ports, candidates(repo, ref))
    changed = None
    base = os.getenv("PR_BASE")
    if base:
        paths = git(ROOT, "diff", "--name-only", base + "...HEAD").splitlines()
        if paths and all(p.startswith("packages/") and p.split("/")[1] in ports for p in paths):
            changed = {p.split("/")[1] for p in paths}
    plan = matrices(ports, builds, changed, os.getenv("EXTENDED") == "true")
    print(json.dumps(plan, indent=2))
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            for key, value in plan.items():
                print(f"{key}={json.dumps(value)}", file=out)
