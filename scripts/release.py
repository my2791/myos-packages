"""Combine tested mirrors. Each shared dependency must have one exact build."""
import hashlib
import json
import os
import shutil
import subprocess

from plan import ARCHES, ROOT, recipes


def assemble(source, dest, ports, full):
    dest.mkdir()
    previous = None
    origins = {}
    for arch in ARCHES:
        provenance = {}
        rows = {}
        headers = []
        for part in sorted(source.glob(f"mirror-*-{arch}")):
            rev = part.name.split("-")[1]
            metadata = json.loads((part / "builds.json").read_text())
            header, *entries = (part / f"{arch}-index.txt").read_text().splitlines()
            fields = dict(x.split("=", 1) for x in header.split()[2:])
            if fields.get("per_package") != "1" or not rev.startswith(fields["commit"]):
                raise ValueError("inconsistent mirror header")
            headers.append(fields)
            for name, info in metadata.items():
                if info["myos"] != rev:
                    raise ValueError(f"wrong build revision for {name}")
                if name in ports and ports[name].get("PORT_EXPORT"):
                    asset = part / f"{arch}-{name}.tar.zst"
                    if not asset.stat().st_size:
                        raise ValueError(f"empty export: {name}")
                    shutil.copyfile(asset, dest / asset.name)
            for row in entries:
                name, _, size, digest, filename, _, *needs = row.split()
                if filename != f"{arch}-{name}.tar.gz" or not needs:
                    raise ValueError(f"invalid row: {row}")
                if rows.setdefault(name, row) != row:
                    raise ValueError(f"conflicting builds of {name}")
                if dict(v.split("=") for v in needs) != metadata[name]["requires"]:
                    raise ValueError(f"wrong requirements for {name}")
                path = part / filename
                with path.open("rb") as f:
                    if path.stat().st_size != int(size) or hashlib.file_digest(f, "sha256").hexdigest() != digest:
                        raise ValueError(f"bad archive: {name}")
                shutil.copyfile(path, dest / filename)
            notice = part / f"myos-{rev}-notices.md"
            shutil.copyfile(notice, dest / notice.name)
            for name, info in metadata.items():
                if name in ports and ports[name].get("PORT_FILES") and name not in rows:
                    raise ValueError(f"missing package {name}")
                if name in ports and name in provenance and provenance[name] != info:
                    raise ValueError(f"inconsistent builds of {name}")
                provenance.setdefault(name, info)
        if not headers or (full and not ports.keys() <= provenance.keys()):
            raise ValueError(f"incomplete release for {arch}")
        for name, info in provenance.items():
            origins.setdefault(name, {})[arch] = info.pop("built_with")
        if previous is not None and provenance != previous:
            raise ValueError(f"inconsistent package set for {arch}")
        previous = provenance
        for row in rows.values():
            deps = row.split()[5]
            for dep in [] if deps == "-" else deps.split(","):
                name, version = dep.split("@")
                if name not in rows or rows[name].split()[1] != version:
                    raise ValueError(f"missing dependency {dep}")
        header = max(headers, key=lambda h: int(h["release"])).copy()
        header["abi"] = str(max(int(h["abi"]) for h in headers))
        head = "# myos " + " ".join(f"{k}={v}" for k, v in header.items())
        (dest / f"{arch}-index.txt").write_text(head + "\n" + "".join(rows[n] + "\n" for n in sorted(rows)))
        (dest / f"{arch}-packages.txt").write_text("".join(n + "\n" for n in sorted(rows)))
    for name, info in provenance.items():
        info["built_with"] = origins[name]
    (dest / "builds.json").write_text(json.dumps(provenance, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    dest = ROOT / "dist"
    assemble(ROOT / "work/mirrors", dest, recipes(), os.getenv("GITHUB_EVENT_NAME") != "pull_request")
    shutil.copyfile(ROOT / "THIRD_PARTY_NOTICES.md", dest / "THIRD_PARTY_NOTICES.md")
    subprocess.run(["tar", "-czf", dest / "licenses.tar.gz", "LICENSE-APACHE", "LICENSE-MIT", "licenses"],
                   cwd=ROOT, check=True)
    with (dest / "SHA256SUMS").open("w") as manifest:
        for path in sorted(dest.iterdir()):
            if path.name != "SHA256SUMS":
                with path.open("rb") as stream:
                    print(hashlib.file_digest(stream, "sha256").hexdigest(), " " + path.name, file=manifest)
