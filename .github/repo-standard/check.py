#!/usr/bin/env python3
"""Checks a repository against the SatScan Repository Standard. Reads only, changes nothing.

Usage: check.py [repository folder]
The exit code is 0 when everything is in order and 1 when something has to be fixed.
"""
import datetime
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys

STANDARD = "1.0.0"
FILE = "repo-standard.json"
SUFFIX = {"en": "", "nl": ".nl", "de": ".de"}
TEXT = (".md", ".py", ".js", ".json", ".yml", ".yaml", ".sh", ".txt")
MOVED = "<!-- moved:"
PRIVATE = [
    ("private IP address", re.compile(r"\b(?:192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b")),
    ("e-mail address", re.compile(r"\b[\w.+-]+@(?!users\.noreply\.github\.com)[\w-]+(?:\.[\w-]+)*\.[a-z]{2,6}\b")),
    ("key or token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|eyJ[\w-]{20,}\.[\w-]{20,})")),
    ("webhook address", re.compile(r"discord(?:app)?\.com/api/webhooks/\d+")),
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Repo:
    def __init__(self, root):
        self.root = root
        out = subprocess.run(["git", "-C", root, "ls-files", "-z", "-co", "--exclude-standard"], capture_output=True, check=True).stdout
        self.files = sorted(f for f in out.decode().split("\0") if f and os.path.isfile(os.path.join(root, f)))
        self.known = set(self.files)

    def data(self, path):
        with open(os.path.join(self.root, path), "rb") as handle:
            return handle.read()

    def text(self, path):
        return self.data(path).decode("utf-8", "replace")


def is_date(value):
    try:
        return isinstance(value, str) and datetime.date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def is_text(value):
    return isinstance(value, str) and bool(value.strip()) and not re.search(r"<[^>]*>", value)


def check_standard_file(repo, rules, add):
    """Fields and values of repo-standard.json. Returns (settings, version) or (None, None)."""
    bad = lambda text: add("standard-file", text)
    if FILE not in repo.known:
        bad(FILE + " is missing")
        return None, None
    try:
        s = json.loads(repo.text(FILE))
    except ValueError as error:
        bad(f"{FILE} is not valid JSON: {error}")
        return None, None
    kind = s.get("type") if isinstance(s, dict) else None
    if kind not in ("app", "data"):
        bad('type must be "app" or "data"')
        return None, None
    fields = rules["fields"][kind]
    missing, unknown = [f for f in fields if f not in s], [f for f in s if f not in fields]
    for field in missing:
        bad(f"field {field} is missing")
    for field in unknown:
        bad(f"field {field} does not belong in type {kind}")
    if missing:
        return None, None
    if s["format"] != 1 or isinstance(s["format"], bool):
        bad("format must be 1")
    if not isinstance(s["standard"], str) or not re.fullmatch(r"\d+\.\d+\.\d+", s["standard"]):
        bad("standard must be a number like 1.0.0")
    for field in ("name", "repository"):
        if not is_text(s[field]):
            bad(f"{field} must be filled in")
    if s["required"] != rules["required"][kind]:
        bad(f"required must be exactly the list of type {kind}")
    docs = s["extra_docs"]
    if not isinstance(docs, list) or len(set(map(str, docs))) != len(docs) or any(not isinstance(d, str) or not re.fullmatch(r"(?:0[7-9]|[1-9]\d)-[a-z0-9]+(?:-[a-z0-9]+)*", d) for d in docs):
        bad("extra_docs must be a list of names like 07-tips, each one once")
        s["extra_docs"] = []
    if kind == "app":
        p = s["package"]
        if not isinstance(p, dict) or set(p) != {"folder", "file"} or not re.fullmatch(r"custom_components/[a-z0-9_]+", str(p["folder"])) or p["file"] != str(p["folder"]).split("/")[1] + ".zip":
            bad("package must have folder custom_components/<domain> and file <domain>.zip")
        elif s["version_source"] != {"file": p["folder"] + "/manifest.json", "key": "version"}:
            bad("version_source of an app must be the key version in its manifest.json")
    version, v = None, s["version_source"]
    if not isinstance(v, dict) or set(v) != {"file", "key"} or v["file"] not in repo.known:
        bad("version_source must name an existing file and a key")
    else:
        try:
            value = json.loads(repo.text(v["file"])).get(v["key"])
        except (ValueError, AttributeError):
            value = None
        good = isinstance(value, str) and re.fullmatch(r"\d+\.\d+\.\d+", value)
        if kind == "data":
            good = good or (type(value) is int and value > 0)
        if good:
            version = str(value)
        else:
            bad(f"{v['file']}: {v['key']} holds no valid version")
    check_names = {"part:" + part for part in rules["required"][kind]} | {"readme-order", "languages", "file-names", "own-files"}
    seen, valid = set(), []
    for number, d in enumerate(s["deviations"] if isinstance(s["deviations"], list) else [None], 1):
        where = f"deviation {number}"
        if not isinstance(d, dict) or set(d) != {"rule", "reason", "approved", "review"}:
            bad(where + " must have exactly rule, reason, approved and review")
        elif d["rule"] in rules["never_deviate"]:
            bad(f"{where}: no deviation is possible from {d['rule']}")
        elif d["rule"] not in check_names or d["rule"] in seen:
            bad(f"{where}: unknown or repeated rule {d['rule']}")
        elif not is_text(d["reason"]) or not is_date(d["approved"]) or not is_date(d["review"]) or d["review"] <= d["approved"]:
            bad(where + " needs a reason, an approval date and a later review date (yyyy-mm-dd)")
        else:
            seen.add(d["rule"])
            valid.append(d)
    s["deviations"] = valid
    return s, version


def check_fixed_files(repo, rules, s, add):
    """All fixed files belong to one version of the standard and are unchanged."""
    bad = lambda text: add("fixed-files", text)
    if not s["standard"] == rules["standard"] == STANDARD:
        bad(f"mixed versions: {FILE} {s['standard']}, rules.json {rules['standard']}, check.py {STANDARD}")
    want = rules["fixed_files"][s["type"]]
    have = s["files"] if isinstance(s["files"], dict) else {}
    if sorted(have) != sorted(want):
        bad("files must be exactly: " + ", ".join(want))
    for path in want:
        if path not in repo.known:
            bad(path + " is missing")
        elif have.get(path) != sha(repo.data(path)):
            bad(path + " differs from its checksum")


def plain(text):
    return re.sub(r"```.*?```", "", text, flags=re.S)


def links(text):
    return re.findall(r"\]\(<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\)", text) + re.findall(r"(?:src|href)=\"([^\"]+)\"", text)


def run(root):
    repo, found = Repo(root), []
    add = lambda rule, text: found.append((rule, text))
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "rules.json"), encoding="utf-8") as handle:
        rules = json.load(handle)
    s, version = check_standard_file(repo, rules, add)
    if s is None:
        return found, []
    check_fixed_files(repo, rules, s, add)
    kind, codes = s["type"], rules["languages"][s["type"]]
    moved = {f for f in repo.files if f.endswith(".md") and repo.text(f).startswith(MOVED)}

    for part in rules["required"][kind]:
        for pattern in rules["parts"][part]:
            per_language = "{lang}" in pattern or "{code}" in pattern
            for code in codes if per_language else ["en"]:
                options = pattern.replace("{lang}", SUFFIX[code]).replace("{code}", code).replace("{version}", version or "?").split("|")
                hits = [f for f in repo.files if f not in moved and any(fnmatch.fnmatchcase(f, o) and f.count("/") == o.count("/") for o in options)]
                if "why-*" in pattern and code == "en":
                    hits = [f for f in hits if not f.endswith((".nl.md", ".de.md"))]
                if not hits:
                    add("part:" + part, " or ".join(options) + " is missing")

    docs = [f for f in repo.files if re.fullmatch(r"docs/[^/]+\.md", f) and f not in moved and not f.startswith("docs/release-notes-")]
    bases = sorted({re.sub(r"(\.nl|\.de)?\.md$", "", f) for f in docs})
    fixed = {"docs/" + p for p in rules["required"]["app"] if p[:2].isdigit()}
    extra = {"docs/" + d for d in s["extra_docs"]}
    for base in bases:
        if base not in fixed | extra and not base.startswith("docs/why-"):
            add("file-names", base + ".md is not a fixed part and not in extra_docs")
    for base in sorted(extra - set(bases)):
        add("file-names", base + ".md is in extra_docs but does not exist")
    for base in ["README"] + bases:
        counts = {}
        for code in codes:
            path = base + SUFFIX[code] + ".md"
            if path in repo.known:
                text = plain(repo.text(path))
                counts[code] = tuple(len(re.findall(p, text, flags=re.M)) for p in (r"^#{1,4} ", r"^\d+\. ", r"<img |!\["))
            elif base in extra:
                add("languages", path + " is missing")
        if len(set(counts.values())) > 1:
            add("languages", f"{base}: headings, steps and pictures differ {counts}")
    shots = {}
    for path in repo.files:
        match = re.fullmatch(r"docs/screenshots/([a-z]{2})/(.+)", path)
        if match:
            shots.setdefault(match[2], set()).add(match[1])
            if not re.fullmatch(r"\d\d-[a-z0-9-]+\.webp", match[2]):
                add("file-names", path + " must look like 01-name.webp")
    for name, have in sorted(shots.items()):
        if have != set(codes):
            add("languages", f"screenshot {name} is missing in " + ", ".join(sorted(set(codes) - have)))

    for path in repo.files:
        if not path.endswith(".md"):
            continue
        for link in links(plain(repo.text(path))):
            if re.match(r"[a-z]+:|#", link):
                continue
            target = os.path.normpath(os.path.join(os.path.dirname(path), link.split("#")[0])).replace(os.sep, "/")
            if target not in repo.known and target != "." and not any(f.startswith(target + "/") for f in repo.files):
                add("links", f"{path}: {link} does not exist")
            elif target in moved and path not in moved:
                add("links", f"{path}: {link} is an old place")

    if kind == "app":
        for code in codes:
            path = "README" + SUFFIX[code] + ".md"
            if path not in repo.known:
                continue
            text = repo.text(path)
            want = [h.format(name=s["name"], version=version) for h in rules["readme_headings"][code]]
            if re.findall(r"^## (.+?)\s*$", plain(text), flags=re.M) != want:
                add("readme-order", path + ": the headings are not the fixed ones in the fixed order")
            if not re.search(r"^\*(?:Version|Versie) " + re.escape(version or "?") + r"\*$", text, flags=re.M):
                add("versions", f"{path} does not name version {version} at the top")
            if "GPL-3.0" not in text or "LICENSE-ICONS.md" not in text:
                add("license", path + " must name GPL-3.0 and LICENSE-ICONS.md")
        if "LICENSE" in repo.known and "GNU GENERAL PUBLIC LICENSE" not in repo.text("LICENSE"):
            add("license", "LICENSE is not the GPL")
        if "LICENSE-ICONS.md" in repo.known and not re.search(r"© 20\d\d SatScan", repo.text("LICENSE-ICONS.md")):
            add("license", "LICENSE-ICONS.md has no © year SatScan")
    if "CHANGELOG.md" in repo.known:
        first = re.search(r"^## .*?(\d+\.\d+\.\d+)", repo.text("CHANGELOG.md"), flags=re.M)
        if not first or first[1] != version:
            add("versions", f"CHANGELOG.md does not start with {version}")
    elif "changelog.json" in repo.known and kind == "data":
        entries = json.loads(repo.text("changelog.json")).get("entries") or [{}]
        if str(entries[-1].get(s["version_source"]["key"])) != version:
            add("versions", f"changelog.json does not end with {version}")

    for path in repo.files:
        if path.endswith(TEXT) or "." not in os.path.basename(path):
            for number, line in enumerate(repo.text(path).splitlines(), 1):
                for name, pattern in PRIVATE:
                    if pattern.search(line):
                        add("privacy", f"{path}:{number}: {name}")
                for other in re.findall(r"raw\.githubusercontent\.com/satscan1/([\w.-]+)", line):
                    if other != s["repository"]:
                        add("own-files", f"{path}:{number}: uses a file from {other}")

    today = datetime.date.today().isoformat()
    active = {d["rule"] for d in s["deviations"] if d["review"] >= today}
    for d in s["deviations"]:
        if d["review"] < today:
            add("standard-file", f"deviation from {d['rule']} expired on {d['review']}")
    return [f for f in found if f[0] not in active], [f for f in found if f[0] in active]


if __name__ == "__main__":
    problems, allowed = run(sys.argv[1] if len(sys.argv) > 1 else ".")
    for rule, text in allowed:
        print(f"allowed  {rule}: {text}")
    for rule, text in problems:
        print(f"FIX      {rule}: {text}")
    print(f"SatScan Repository Standard {STANDARD}: " + (f"{len(problems)} to fix" if problems else "everything in order"))
    sys.exit(1 if problems else 0)
