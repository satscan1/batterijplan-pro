#!/usr/bin/env python3
"""Builds the installation package from a commit, and compares a package with a tag.

build  <commit> <tag> <output>   builds twice; stops when the two are not identical
verify <tag> <package>           compares version, file list and contents with the tag
"""
import hashlib
import io
import json
import subprocess
import sys
import time
import zipfile

STANDARD = "1.0.0"


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, check=True).stdout


def source(commit):
    """Every file of the app at this commit, straight from git: {name: contents}."""
    folder = json.loads(git("show", f"{commit}:repo-standard.json"))["package"]["folder"]
    names = git("ls-tree", "-r", "-z", "--name-only", f"{commit}:{folder}").decode().split("\0")
    return {n: git("show", f"{commit}:{folder}/{n}") for n in sorted(names) if n}


def build(commit):
    stamp = time.gmtime(int(git("log", "-1", "--format=%ct", commit)))[:6]
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as package:
        for name, data in source(commit).items():
            entry = zipfile.ZipInfo(name, stamp)
            entry.create_system, entry.external_attr, entry.compress_type = 3, 0o100644 << 16, zipfile.ZIP_DEFLATED
            package.writestr(entry, data, compresslevel=9)
    return out.getvalue()


def compare(commit, tag, data):
    problems, want = [], source(commit)
    with zipfile.ZipFile(io.BytesIO(data)) as package:
        names = [n for n in package.namelist() if not n.endswith("/")]
        have = {n: package.read(n) for n in names}
    if len(names) != len(have):
        problems.append("a file is in the package twice")
    problems += [f"missing in the package: {n}" for n in sorted(want.keys() - have.keys())]
    problems += [f"not in the source: {n}" for n in sorted(have.keys() - want.keys())]
    problems += [f"contents differ: {n}" for n in sorted(want.keys() & have.keys()) if want[n] != have[n]]
    version = json.loads(want["manifest.json"])["version"]
    if tag != "v" + version:
        problems.append(f"tag {tag} and version {version} differ")
    return problems, len(want)


def main(args):
    if len(args) == 4 and args[0] == "build":
        _, commit, tag, path = args
        data = build(commit)
        problems, count = compare(commit, tag, data)
        if data != build(commit):
            problems.append("two builds are not identical")
        if not problems:
            with open(path, "wb") as handle:
                handle.write(data)
    elif len(args) == 3 and args[0] == "verify":
        _, tag, path = args
        with open(path, "rb") as handle:
            data = handle.read()
        problems, count = compare("refs/tags/" + tag, tag, data)
    else:
        sys.exit(__doc__)
    for problem in problems:
        print("FIX      " + problem)
    print(f"{count} files, sha256 {hashlib.sha256(data).hexdigest()}: " + ("NOT equal to the source" if problems else "equal to the source"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
