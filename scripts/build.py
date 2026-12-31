"""Build declared outputs using the staged OS, with a cache per package."""
import hashlib
import json
import os
import re
import runpy
import subprocess
import sys

import mirror
from plan import ARCHES, OS, ROOT, closure, extended, git, order, origin_file, recipes, user_abis

WORK = ROOT / "work"
SHARED = ["Dockerfile", "rust-toolchain.toml", "toolchain", "targets", "scripts", ".cargo"]


def base_inputs(names):
    # OS ports can compile sources outside their declared dependency graph.
    # Use the OS source trees (before staging local recipes) for exact hits.
    trees = git(OS, "ls-tree", "HEAD", "--", *SHARED, "ports", "user", "packages", "linux-compat")
    return dict.fromkeys(names, hashlib.sha256(trees.encode()).hexdigest())


def run(*args, **kwargs):
    subprocess.run(args, cwd=OS, check=True, **kwargs)


def output(*args):
    return subprocess.check_output(args, cwd=OS, text=True).strip()


def save(path, files):
    run("tar", "--sparse", "-I", "zstd -T0", "-cf", path, "-T", "-",
        input="".join(f + "\n" for f in sorted(set(files))), text=True)


def restore(path):
    run("tar", "--zstd", "-xf", path)


def base():
    _, _, keep = mirror.graph()
    inputs = base_inputs(keep - LOCAL.keys())
    mirror.select()
    previous = WORK / "base.tar.zst"
    manifest = "target/.base-inputs.json"
    legacy = previous.exists() and os.environ.get("LEGACY_EXACT") == "true"
    restored = {}
    if previous.exists():
        if legacy:
            # The previous format was cached by exact OS revision and port set.
            run("tar", "--zstd", "--exclude=__pycache__", "-xf", previous)
        else:
            old = json.loads(output("tar", "--zstd", "-xOf", previous, manifest))
            restored = {n: record for n, record in old.items() if n in inputs}
            paths = {path for record in restored.values() for path in record["files"]}
            if paths:
                run("tar", "--zstd", "-xf", previous, "-T", "-",
                    input="".join(f + "\n" for f in sorted(paths)), text=True)
            # Ports which became packages are checked separately by their
            # own jobs. Never overlay these files on the current OS base.
            moved = sorted(old.keys() & LOCAL.keys())
            if moved:
                prior = WORK / "prior"
                prior.mkdir(exist_ok=True)
                paths = sorted({f for n in moved for f in old[n]["files"]})
                run("tar", "--zstd", "-C", prior, "-xf", previous, "-T", "-",
                    input="".join(f + "\n" for f in paths), text=True)
    records = {}
    for entry in output("./scripts/ports.sh", "--build-list", "all").splitlines():
        name, script = entry.split()
        if name in LOCAL:
            continue
        # For a different OS tree, let the port check its own stamp against
        # its sources and the outputs of its already refreshed dependencies.
        if not legacy and (name not in restored or restored[name]["key"] != inputs[name]):
            run("./" + script)
        paths = output("./scripts/ports.sh", "--outputs", name).splitlines()
        files = [p for p in paths if not p.endswith("-outputs") and (OS / p).exists()]
        records[name] = dict(key=inputs[name], files=files)
    (OS / manifest).write_text(json.dumps(records))
    save(previous, [manifest] + [p for record in records.values() for p in record["files"]])


def outputs(name, arch):
    # Use the OS's path expansion and stamp rules for all output types.
    paths = output("sh", "-eu", "-c", """
        ROOT=$PWD
        . scripts/ports.sh
        myos_port_outputs "$1" "$2"
    """, "outputs", name, "" if arch == "all" else arch).splitlines()
    return [p for p in paths if "/.myos-" not in p or (OS / p).is_file()]


def cache(name, action):
    return output("sh", "-eu", "-c", """
        ROOT=$PWD
        . scripts/myos-c-userspace-lib.sh
        . "./packages/$1/cache.sh"
        fn=$(printf '%s' "$1" | tr - _)
        "myos_${fn}_$2"
    """, "cache", name, action)


def archive(name, arch):
    target = arch if LOCAL[name].get("PORT_ARCH_JOBS") == "1" else "all"
    return WORK / f"{target}-{name}.tar.zst"


def build(name, arch, *, verify=False):
    port = LOCAL[name]
    path = archive(name, arch)
    origin = origin_file(name, arch, port)
    if path.exists():
        restore(path)
        if not re.fullmatch("(?:verified:)?[a-f0-9]{40}", (OS / origin).read_text().strip()):
            raise ValueError(f"invalid cached build revision for {name}")
    elif verify:
        raise FileNotFoundError(f"missing package archive: {path}")
    else:
        tools = port.get("PORT_HOST_TOOLS", "").split()
        if tools:
            run("apt-get", "update", "-q")
            run("apt-get", "install", "-y", "--no-install-recommends", *tools)
        preflight = OS / "packages" / name / "preflight.sh"
        if preflight.exists():
            run(preflight, arch)
        run("./packages/" + name + "/" + port["PORT_BUILD"])
    if (OS / "packages" / name / "cache.sh").exists():
        cache(name, "is_current")
    files = outputs(name, arch)
    if not files or not all((OS / f).exists() for f in files):
        raise ValueError(f"incomplete outputs for {name} {arch}")
    if not path.exists():
        # The key may stay valid across OS commits. Preserve the checkout
        # which compiled these bytes when another run tests them again.
        (OS / origin).parent.mkdir(exist_ok=True)
        (OS / origin).write_text(git(OS, "rev-parse", "HEAD") + "\n")
        save(path, files + [str(origin)])


def package_key(name, arch, value, port):
    # A custom stamp need not hash port.env. Never relabel a binary from
    # another protocol generation, even when the file inputs are identical.
    protocols = user_abis(port)
    if protocols:
        value = hashlib.sha256((value + json.dumps(protocols, sort_keys=True)).encode()).hexdigest()
    return f"port-v1-{name}-{arch}-{value}"


def key(name, arch, *, former=(), library=None):
    # Replaying a pre-split key happens after the normal key step has
    # restored and checked every dependency in this directory.
    if library is None:
        restore(WORK / "base.tar.zst")
    local = LOCAL.keys() - set(former)
    deps = {n: set(p.get("PORT_DEPS", "").split()) & local for n, p in LOCAL.items()}
    inputs = closure(deps, [name])
    digest = hashlib.sha256()
    custom = (OS / "packages" / name / "cache.sh").exists()
    flavour = "compile" if LOCAL[name].get("PORT_LIBRARY") == "1" else ""
    for dep in order(deps):
        if dep not in inputs or dep == name:
            continue
        split = LOCAL[dep].get("PORT_ARCH_JOBS") == "1"
        targets = ARCHES if split and arch == "all" else [arch if split else "all"]
        for target in targets:
            environment(target)
            if library is None:
                build(dep, target, verify=True)
            if library is not None:
                # Replay the old archive key only when importing a pre-split build.
                with archive(dep, target).open("rb") as stream:
                    digest.update(hashlib.file_digest(stream, "sha256").digest())
            elif not custom:
                # Hash what a recipe consumes, excluding timestamps, the
                # build origin and stamps from the transport archive.
                piece = f"{dep}:{target}" if split else dep
                value = output("sh", "-eu", "-c", """
                    ROOT=$PWD
                    . scripts/myos-c-userspace-lib.sh
                    myos_outputs_hash_files "$1" "$2"
                """, "outputs", piece, flavour)
                if not re.fullmatch("[0-9a-f]{64}", value):
                    raise ValueError(f"{name}: missing outputs for {piece}")
                digest.update(f"{piece}:{value}\n".encode())
    environment(arch)
    if custom:
        value = cache(name, "version_hash")
        if not re.fullmatch("[0-9a-f]{64}", value):
            raise ValueError(f"{name}: undefined key {value}")
    else:
        # A new kernel commit alone doesn't change a userspace link.
        os_deps = sorted(set(LOCAL[name].get("PORT_DEPS", "").split()) - local)
        if os_deps:
            hashes = output("sh", "-eu", "-c", """
                ROOT=$PWD
                . scripts/myos-c-userspace-lib.sh
                flavour=$1; shift
                for dep do myos_dep_hash "$dep" "$flavour"; done
            """, "inputs", flavour, *os_deps)
            if not hashes or "dep-hash-unknown:" in hashes:
                raise ValueError(f"missing OS build inputs for {name}: {hashes}")
            digest.update(hashes.encode())
        shared = git(OS, "ls-files", "--stage", "--", "Dockerfile", "rust-toolchain.toml",
                     "scripts/myos-c-userspace-lib.sh", "toolchain/newlib/tool-wrappers.sh")
        if library:
            shared = shared.replace(*library)
        digest.update(shared.encode())
        for path in sorted((OS / "packages" / name).rglob("*")):
            if path.is_file() and path.name not in ("README.md", LOCAL[name].get("PORT_TEST"), "extended.toml"):
                digest.update(path.relative_to(OS).as_posix().encode() + b"\0")
                digest.update(hashlib.sha256(path.read_bytes()).digest())
        value = digest.hexdigest()
    return package_key(name, arch, value, LOCAL[name])


def environment(arch):
    if arch not in (*ARCHES, "all"):
        raise ValueError(arch)
    for n in LOCAL:
        var = "MYOS_" + re.sub("[^A-Z0-9]", "_", n.upper()) + "_ARCHES"
        os.environ[var] = arch if arch != "all" and LOCAL[n].get("PORT_ARCH_JOBS") == "1" else " ".join(ARCHES)


def tests(arch, owner="", group=""):
    planner = runpy.run_path(str(OS / "scripts/ci-select.py"))
    ports = planner["load_ports"]()
    tests = planner["load_tests"](ports)
    names = [owner] if owner else list(LOCAL)
    slow = {tag for name in LOCAL for tag in extended(name)}
    want = []
    for name in names:
        port = ports[name]
        if not group:
            # A test moved into a dependency already runs in its own job.
            want.extend(t for t in LOCAL[name].get("PORT_TEST_ALSO", "").split()
                        if "pkg" not in tests[t])
        if port["test"]:
            text = (OS / port["dir"] / port["test"]).read_text()
            for line in text.splitlines():
                match = planner["TEST_LINE"].match(line)
                if match:
                    test = match[2]
                    tags = tests[test]
                    if (group in tags if group else not tags.intersection(slow)):
                        want.append(test)
    return want


def test_key(name, arch, group, rev):
    # The same archive is used for every guest of an arch-independent package.
    # Include the entire local dependency closure, but no unrelated packages.
    digest = hashlib.sha256()
    for dep in sorted(LOCAL):
        digest.update(dep.encode() + b"\0")
        with archive(dep, arch).open("rb") as stream:
            digest.update(hashlib.file_digest(stream, "sha256").digest())
        digest.update((ROOT / "packages" / dep / "port.env").read_bytes())
    test = LOCAL[name].get("PORT_TEST")
    if test:
        digest.update((ROOT / "packages" / name / test).read_bytes())
    for dep, port in sorted(LOCAL.items()):
        for path in (port.get("PORT_HOST", "") + " " + port.get("PORT_TEST_INPUTS", "")).split():
            digest.update((ROOT / "packages" / dep / path).read_bytes())
    digest.update(str(extended(name)).encode())
    return f"passed-v1-{name}-{arch}-{group}-{rev}-{digest.hexdigest()}"


def stage(arch):
    environment(arch)
    restore(WORK / "base.tar.zst")
    for name in LOCAL:
        restore(archive(name, arch))
    mirror.select()
    # Missing inputs must never trigger another package's build while testing.
    os.environ["MYOS_CI_MIRRORS"] = arch


def guest(arch, owner, group=""):
    stage(arch)
    spec = extended(owner)[group] if group else {}
    os.environ["MYOS_TEST_FORWARD"] = LOCAL[owner].get("PORT_TEST_FORWARD", "")
    selected = tests(arch, owner, group)
    if not selected:
        raise ValueError(f"no tests selected for {owner} {group}")
    board = "uefi" if arch == "x86_64" else arch
    if arch == "x86_64":
        os.environ["MYOS_X86_ACCEL"] = "kvm"
    os.environ["MYOS_RISCV_IOMMU_BARE"] = "1"
    for k, var in (("memory", "MYOS_X86_MEM"), ("disk", "MYOS_SCRATCH_GIB")):
        if k in spec:
            os.environ[var] = str(spec[k])
    tags = ",".join(selected)
    run("sh", "-e", "-o", "pipefail", "-c",
        'cargo run -- "$1" test --tags "$2" --skip alpine-disk --budget "$3" 2>&1 | tee ../boot.log',
        "guest", board, tags, str(spec.get("budget", 110)))
    log = (WORK / "boot.log").read_text()
    for test in selected + spec.get("expect", []):
        if f"TEST {test} PASS" not in log:
            raise ValueError(f"missing guest result: {test}")
    (WORK / "passed").write_text("passed\n")


def report(field, value):
    with open(os.getenv("GITHUB_OUTPUT", "/dev/stdout"), "a") as out:
        print(f"{field}={value}", file=out)


if __name__ == "__main__":
    os.environ["MYOS_CI_REGISTRY_PUSH"] = "false"
    ports = recipes()
    mode, *args = sys.argv[1:]
    names = os.environ["NAMES"] if mode == "test-key" else (WORK / "names").read_text()
    LOCAL = {name: ports[name] for name in names.split()}
    if mode == "test-key":
        report("key", test_key(*args, os.environ["REV"]))
    elif mode == "check":
        _, _, keep = mirror.graph()
        keys = base_inputs(keep - LOCAL.keys())
        report("base", "base-v4-" + hashlib.sha256(json.dumps(keys, sort_keys=True).encode()).hexdigest())
        report("ports", hashlib.sha256(" ".join(sorted(keep - LOCAL.keys())).encode()).hexdigest())
        for arch in ARCHES:
            print(arch, tests(arch))
        for name in LOCAL:
            for tag, spec in extended(name).items():
                assert tests(spec["arch"], name, tag), f"empty group: {tag}"
    elif mode == "base":
        base()
    elif mode == "guest":
        guest(*args)
    elif mode == "pack":
        arch, = args
        stage(arch)
        run("cargo", "run", "--", "packages")
        mirror.export(arch)
    else:
        name, arch = args
        environment(arch)
        if mode == "key":
            report("key", key(name, arch))
        elif mode in ("package", "verify"):
            build(name, arch, verify=mode == "verify")
        else:
            raise ValueError(mode)
