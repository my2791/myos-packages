"""Restore an exact build or guest pass from a successful, trusted Packages run."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import zipfile

import build
from plan import OS, ROOT, REPO, closure, git, migration, recipes, user_abis


def request(path):
    url = f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/{path}"
    req = Request(url)
    req.add_unredirected_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    return urlopen(req, timeout=120)


def api(path):
    with request(path) as response:
        return json.load(response)


def trusted(run):
    repo = os.environ["GITHUB_REPOSITORY"]
    if (run["conclusion"] != "success" or run["path"] != ".github/workflows/packages.yml"
            or (run["head_repository"] or {}).get("full_name") != repo):
        return False
    if run["event"] == "push":
        return run["head_branch"] == "main"
    if run["event"] != "pull_request":
        return False
    # The workflow run's pull_requests list can be empty after merge.
    sha = run["head_sha"]
    return any(pr["merged_at"] and pr["head"]["sha"] == sha and pr["base"]["ref"] == "main"
               and pr["base"]["repo"]["full_name"] == repo
               for pr in api(f"commits/{sha}/pulls"))


def candidates(name=None):
    page = 1
    while True:
        query = dict(per_page=100, page=page)
        if name:
            query["name"] = name
        data = api("actions/artifacts?" + urlencode(query))
        for item in data["artifacts"]:
            if not item["expired"] and item.get("workflow_run") and (not name or item["name"] == name):
                yield item
        if page * 100 >= data["total_count"] or not data["artifacts"]:
            return
        page += 1


def download(item, dest):
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        path = Path(tmp) / "download.zip"
        try:
            with request(f"actions/artifacts/{int(item['id'])}/zip") as response, path.open("wb") as out:
                shutil.copyfileobj(response, out)
        except HTTPError as exc:
            if exc.code in (404, 410):
                return False
            raise
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if item["digest"] != "sha256:" + digest:
            raise ValueError(f"artifact {item['id']} digest mismatch")
        temp = Path(tmp) / dest.name
        with zipfile.ZipFile(path) as archive:
            if archive.namelist() != [dest.name]:
                raise ValueError("unexpected artifact contents")
            with archive.open(dest.name) as src, temp.open("wb") as out:
                shutil.copyfileobj(src, out)
        temp.replace(dest)
    return True


def restore(key, dest):
    # Base artifacts also carry the resolved revision for intra-run routing.
    # Across runs the selected OS build inputs alone determine compatibility.
    base = key.startswith("base-") or key == "previous-base"
    for item in candidates(None if base else key):
        suffix = r"base-v[34]-[0-9a-f]{64}" if key == "previous-base" else re.escape(key)
        if base and not re.fullmatch(r"base-[0-9a-f]{40}-" + suffix, item["name"]):
            continue
        run = api(f"actions/runs/{item['workflow_run']['id']}")
        if trusted(run) and download(item, dest):
            print(f"Restored {key} from run {run['id']}")
            return True
    return False


def tree(repo, rev, paths):
    if not re.fullmatch("[0-9a-f]{40}", rev):
        raise ValueError("invalid build revision")
    if subprocess.run(["git", "-C", repo, "cat-file", "-e", rev], stderr=subprocess.DEVNULL).returncode:
        git(repo, "fetch", "--depth=1", "--no-tags", REPO if repo == OS else "origin", rev)
    return git(repo, "ls-tree", "-r", rev, "--", *paths)


def legacy_inputs(name, commit, rev):
    # Old archives predate keyed names. Without a declared build closure
    # require the entire checkout to match, including any staged recipes.
    ports, _, _ = build.mirror.graph()
    current = git(ROOT, "rev-parse", "HEAD")
    if not ports[name]["deps"]:
        return (tree(ROOT, commit, []) == tree(ROOT, current, [])
                and tree(OS, rev, []) == tree(OS, git(OS, "rev-parse", "HEAD"), []))
    deps = closure({n: p["deps"] for n, p in ports.items()}, [name])
    local = deps & build.LOCAL.keys()
    paths = ["packages/" + n for n in sorted(local)]
    old = tree(ROOT, commit, paths)
    # The discarded download pins were included in some local stamps.
    old = "\n".join(line for line in old.splitlines() if not line.endswith("/prebuilt.toml"))
    if old != tree(ROOT, current, paths):
        return False
    paths = [ports[n]["dir"] for n in sorted(deps - local)] + build.SHARED
    return tree(OS, rev, paths) == tree(OS, git(OS, "rev-parse", "HEAD"), paths)


def reviewed(name, arch, key, dest):
    """Import a reviewed build or fail the job before a source build can start."""
    spec = migration()
    if name not in spec.get("artifacts", {}):
        return False
    inputs = git(OS, "ls-tree", "HEAD", "--", *build.SHARED, "ports", "src/release.rs")
    if hashlib.sha256(inputs.encode()).hexdigest() != spec["inputs"]:
        raise ValueError(f"{name}: OS inputs changed since migration review")
    run = api(f"actions/runs/{spec['run']}")
    if not trusted(run) or run["event"] != "push" or run["head_sha"] != spec["source"]:
        raise ValueError("unexpected migration source")
    item = api(f"actions/artifacts/{spec['artifacts'][name][arch]}")
    if item["expired"] or item["workflow_run"]["id"] != run["id"]:
        raise ValueError(f"{name}: reviewed artifact unavailable")

    port = build.LOCAL[name]
    refresh = OS / "packages" / name / "refresh.sh"
    if user_abis(port) and not refresh.is_file():
        raise ValueError(f"{name}: cannot migrate an old protocol consumer unchanged")
    build.environment(arch)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        old = Path(tmp) / dest.name
        if not download(item, old):
            raise ValueError(f"{name}: reviewed artifact expired")
        build.restore(old)
    files = build.outputs(name, arch)
    stamp, = [OS / f for f in files if f.startswith("target/.myos-") and f.endswith("-version")]
    previous = stamp.read_text().strip()
    if not re.fullmatch("[0-9a-f]{64}", previous) or item["name"] != f"port-v1-{name}-{arch}-{previous}":
        raise ValueError(f"{name}: wrong archived build stamp")
    if refresh.is_file():
        build.run(refresh, arch)
    value = build.cache(name, "version_hash")
    if build.package_key(name, arch, value, port) != key:
        raise ValueError(f"{name}: inputs changed during migration")
    stamp.write_text(value + "\n")
    build.cache(name, "is_current")
    # Retain the compiler's original revision. Drop the previous output
    # digest and anything no longer declared, such as a split-off program.
    origin = build.origin_file(name, arch, port)
    build.save(dest, [f for f in files if not f.endswith("-outputs")] + [str(origin)])
    print(f"Migrated {name} ({arch}) from artifact {item['id']}")
    return True


def migrate(name, arch, key, dest):
    # This path disappears naturally when the unkeyed artifacts expire.
    for item in candidates(f"package-{name}-{arch}"):
        run = api(f"actions/runs/{item['workflow_run']['id']}")
        if not trusted(run):
            continue
        artifacts = api(f"actions/runs/{run['id']}/artifacts?per_page=100")
        bases = [a["name"][5:] for a in artifacts["artifacts"] if a["name"].startswith("base-")]
        if (artifacts["total_count"] > 100 or len(bases) != 1
                or not legacy_inputs(name, run["head_sha"], bases[0])):
            continue
        if not download(item, dest):
            continue
        build.environment(arch)
        # Keep the archived build origin. Recreate only the local stamp
        # after verifying sources, then check the recipe's own invariants.
        if (OS / "packages" / name / "cache.sh").exists():
            build.restore(dest)
            stamp = build.output("sh", "-eu", "-c", """
                ROOT=$PWD
                . scripts/ports.sh
                myos_port_load "$1"
                myos_port_stamp "$2"
            """, "stamp", name, arch)
            version = key.rsplit("-", 1)[1]
            if (OS / stamp).read_text().strip() != version:
                (OS / stamp).write_text(version + "\n")
                origin = build.origin_file(name, arch, build.LOCAL[name])
                build.save(dest, build.outputs(name, arch) + [str(origin)])
        print(f"Migrated {name} ({arch}) from run {run['id']}")
        return True
    return False


if __name__ == "__main__":
    key, filename, *package = sys.argv[1:]
    dest = ROOT / "work" / filename
    dest.parent.mkdir(exist_ok=True)
    hit = restore(key, dest)
    if not hit and package:
        ports = recipes()
        build.LOCAL = {n: ports[n] for n in (ROOT / "work/names").read_text().split()}
        if reviewed(*package, key, dest):
            build.report("hit", "true")
            sys.exit(0)
        if user_abis(ports[package[0]]):
            # Unversioned migration sources cannot prove protocol compatibility.
            build.report("hit", "false")
            sys.exit(0)
        if not (OS / "packages" / package[0] / "cache.sh").exists():
            from import_port import previous_key
            previous = previous_key(*package)
            hit = bool(previous and restore(previous, dest))
        if not hit:
            hit = migrate(*package, key, dest)
    build.report("hit", str(hit).lower())
