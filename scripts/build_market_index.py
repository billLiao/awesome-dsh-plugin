#!/usr/bin/env python3
"""build_market_index.py — build site/index.json in DSH plugin market index format 1.

Input: data/plugins.json (the repo-level catalog maintained by the sync pipeline).
For every repo we probe the npm registry for a package of the same name (lowercased),
keep it only when the manifest declares `dsh.bundle.patch` and `repository` points
back at the repo, then emit that version's `publishTimestamp` (from the packument
`time` map) and `engines.dsh` (manifest engines.dsh / dsh.engines.dsh /
peerDependencies["@deepseek-ai/dsh"], whichever exists and looks like a semver range).

When the bare name is absent or unrelated, a bounded pass also checks @owner/repo.
Both the repository's root package.json and the npm metadata must agree.

Incremental: data/market-index-cache.json is keyed by repo full_name + GitHub
`updated_at`, so a daily run only re-probes repos whose metadata changed.
First full run ≈ 35–45 min (≈38k /latest probes + ≈8k packuments at 16/8 workers);
incremental run usually < 2 min.

Output is validated with scripts/validate_market_index.mjs (official validator
package) when node + the package are available; entries the validator rejects are
dropped (and remembered in the cache) instead of publishing an invalid index.

Usage:
  python3 scripts/build_market_index.py                # full / incremental build
  python3 scripts/build_market_index.py --limit 200    # sample probe (no write)
  python3 scripts/build_market_index.py --refresh-all  # ignore cache
  python3 scripts/build_market_index.py --workers 16 --packument-workers 8
"""
import argparse
import concurrent.futures
import gzip
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone, timedelta
from itertools import islice

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, SCRIPT_DIR)

from generate_site import CATEGORIES  # noqa: E402  (slug, zh, en, icon, desc_zh, desc_en)

SRC = os.path.join(ROOT, "data", "plugins.json")
OUT = os.path.join(ROOT, "site", "index.json")
CACHE = os.path.join(ROOT, "data", "market-index-cache.json")
VALIDATOR = os.path.join(ROOT, "scripts", "validate_market_index.mjs")
PREPARER = os.path.join(SCRIPT_DIR, "prepare_market_versions.mjs")
DSH_PEER_RE = re.compile(r"^@deepseek-ai/dsh(?:-|$)")
PMV_OK = shutil.which("node") is not None and os.path.exists(PREPARER)
STATS = "/tmp/market_index_build.json"

REGISTRY = "https://registry.npmjs.org"
INDEX_URL = "https://billliao.github.io/awesome-dsh-plugin/index.json"
UA = "awesome-dsh-plugin-index/1.0 (+https://github.com/billLiao/awesome-dsh-plugin)"
TZ = timezone(timedelta(hours=8))

# Categories declared in the index (weakly-related repos are not published).
DECLARED_CATEGORIES = [c for c in CATEGORIES if c[0] != "weakly-related"]
SKIP_CATEGORIES = {"weakly-related"}

# Same grammar the official validator enforces for plugin `name`.
PACKAGE_NAME = re.compile(r"^(?:@[a-z0-9][a-z0-9._~-]*/)?[a-z0-9][a-z0-9._~-]*$")
SEMVER = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(?:\+[0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*)?$"
)
PATH_SEGMENT = re.compile(r"^[A-Za-z0-9._@+-]+$")
RANGE_CHARS = re.compile(r"^[0-9A-Za-z.\-^~<>=|*+xX\s]+$")
GH_URL = re.compile(r"github\.com[/:]([^/#?]+)/([^/#?\s]+)", re.I)
SHORTHAND = re.compile(r"^([A-Za-z0-9._-]+)/([A-Za-z0-9._-]+)$")
CJK = re.compile(r"[\u3400-\u9fff]")

MAX_DESCRIPTION = 320
MAX_KEYWORDS = 8


# ------------------------------------------------------------------ http

_throttle_lock = threading.Lock()
_penalty_until = 0.0


def _note_429():
    """Global brake: after a 429 every worker waits a bit before its next request."""
    global _penalty_until
    with _throttle_lock:
        _penalty_until = max(_penalty_until, time.time() + 3.0)


def _wait_throttle():
    delay = _penalty_until - time.time()
    if delay > 0:
        time.sleep(min(delay, 5.0))


def fetch_json(url, attempts=4):
    """GET a JSON document. Returns (data, why); data is None on failure."""
    why = "unknown"
    for attempt in range(attempts):
        _wait_throttle()
        try:
            req = urllib.request.Request(url, headers={
                "Accept": "application/json",
                "Accept-Encoding": "gzip",
                "User-Agent": UA,
            })
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
                if resp.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                return json.loads(raw.decode("utf-8", "replace")), None
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return None, "404"
            why = "http %s" % exc.code
            if exc.code == 429:
                _note_429()
            if exc.code not in (408, 425, 429, 500, 502, 503, 504):
                return None, why
        except Exception as exc:  # timeouts, resets, bad JSON
            why = "%s: %s" % (type(exc).__name__, str(exc)[:100])
        time.sleep((1.5 * (attempt + 1)) + random.random())
    return None, why


# ------------------------------------------------------------------ manifest helpers

def bundle_patch(manifest):
    """Return the declared dsh.bundle.patch (file path or list) or None."""
    dsh = manifest.get("dsh")
    if not isinstance(dsh, dict):
        return None
    bundle = dsh.get("bundle")
    if not isinstance(bundle, dict):
        return None
    patch = bundle.get("patch")
    if isinstance(patch, str) and patch.strip():
        return [patch.strip()]
    if isinstance(patch, list) and patch and all(isinstance(p, str) and p.strip() for p in patch):
        return [p.strip() for p in patch]
    return None


def repo_slug(value):
    """Normalize a package.json `repository` value to (slug_lower, directory)."""
    directory = None
    text = ""
    if isinstance(value, dict):
        text = value.get("url") if isinstance(value.get("url"), str) else ""
        d = value.get("directory")
        if isinstance(d, str):
            directory = d.strip().strip("/") or None
    elif isinstance(value, str):
        text = value
    text = text.strip()
    if not text:
        return None, directory
    m = GH_URL.search(text)
    if m:
        slug = "%s/%s" % (m.group(1), m.group(2))
    elif text.lower().startswith("github:"):
        slug = text.split(":", 1)[1]
    else:
        m2 = SHORTHAND.match(text)
        if not m2:
            return None, directory
        slug = text
    slug = slug.strip().strip("/")
    if slug.endswith(".git"):
        slug = slug[:-4]
    if "/" not in slug:
        return None, directory
    return slug.lower(), directory


def valid_directory(directory):
    if not directory:
        return None
    parts = directory.split("/")
    if any(p in ("", ".", "..") or not PATH_SEGMENT.match(p) for p in parts):
        return None
    return directory


def semver_key(version):
    """Sort key for SemVer precedence (stable > prerelease, numeric ids numeric)."""
    m = SEMVER.match(version or "")
    if not m:
        return None
    major, minor, patch, pre = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4)
    if not pre:
        return ((major, minor, patch), (2,), ())
    parts = []
    for chunk in pre.split("."):
        if chunk.isdigit():
            parts.append((0, int(chunk), ""))
        else:
            parts.append((1, 0, chunk))
    return ((major, minor, patch), (0,), tuple(parts))


def pick_version(packument, latest_tag):
    """Newest non-deprecated version: dist-tags.latest when usable, else max SemVer."""
    versions = packument.get("versions")
    if not isinstance(versions, dict) or not versions:
        return None
    def usable(v):
        man = versions.get(v)
        return isinstance(man, dict) and not man.get("deprecated")
    if isinstance(latest_tag, str) and usable(latest_tag):
        return latest_tag
    best, best_key = None, None
    for v in versions:
        if not usable(v):
            continue
        key = semver_key(v)
        if key is None:
            continue
        if best_key is None or key > best_key:
            best, best_key = v, key
    return best


def valid_range(value):
    """Conservative SemVer-range sanity check (the official validator is the final gate)."""
    if not isinstance(value, str):
        return None
    text = " ".join(value.split())
    if not text or len(text) > 200:
        return None
    if "workspace:" in text or text.startswith(("file:", "link:", "npm:", "git", "http")):
        return None
    if not RANGE_CHARS.match(text) or not re.search(r"\d", text):
        return None
    for part in text.split("||"):
        if not part.strip():
            return None
    return text


def derive_dsh_range(manifest):
    """engines.dsh from the manifest: engines.dsh -> dsh.engines.dsh -> peer @deepseek-ai/dsh."""
    candidates = []
    engines = manifest.get("engines")
    if isinstance(engines, dict) and isinstance(engines.get("dsh"), str):
        candidates.append(engines["dsh"])
    dsh = manifest.get("dsh")
    if isinstance(dsh, dict) and isinstance(dsh.get("engines"), dict):
        inner = dsh["engines"].get("dsh")
        if isinstance(inner, str):
            candidates.append(inner)
    peers = manifest.get("peerDependencies")
    if isinstance(peers, dict):
        rng = peers.get("@deepseek-ai/dsh")
        if isinstance(rng, str):
            candidates.append(rng)
    for cand in candidates:
        if valid_range(cand):
            return " ".join(cand.split())
    return None


def _uri_like(text):
    if not isinstance(text, str):
        return None
    text = text.strip()
    if not text:
        return None
    low = text.lower()
    if low.startswith(("http://", "https://")):
        return text
    if low.startswith("git+"):
        return None
    return None


def _homepage(manifest):
    home = manifest.get("homepage")
    if isinstance(home, str):
        text = home.strip()
        if text.lower().startswith(("http://", "https://")) and " " not in text:
            return text
    return None


def _text_loc(value, fallback=None):
    text = value if isinstance(value, str) else ""
    text = " ".join(text.split())
    if not text and isinstance(fallback, str):
        text = " ".join(fallback.split())
    if not text:
        return None
    if len(text) > MAX_DESCRIPTION:
        text = text[: MAX_DESCRIPTION - 1].rstrip() + "…"
    if CJK.search(text):
        return {"en": text, "zh": text}
    return {"en": text}


def _parse_time(value):
    if not isinstance(value, str):
        return None
    try:
        stamp = value.strip().replace("Z", "+00:00")
        dt = datetime.fromisoformat(stamp)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        secs = int(dt.timestamp())
    except Exception:
        return None
    if 0 <= secs < 10 ** 11:
        return secs
    return None


def package_author(manifest, owner):
    """Author string: manifest author (string/object with name) when usable, else repo owner."""
    author = manifest.get("author")
    if isinstance(author, str) and author.strip() and len(author) <= 80:
        name = author.split("<")[0].strip()
        if name:
            return name
    if isinstance(author, dict) and isinstance(author.get("name"), str) and author["name"].strip():
        return author["name"].strip()[:80]
    return owner or None


# ------------------------------------------------------------------ probing

def probe_repo(entry):
    """Probe npm for one repo entry. Returns cache record (dict)."""
    full_name = entry["full_name"]
    owner, _, repo_name = full_name.partition("/")
    name = repo_name.lower()
    record = {"repo_updated": entry.get("updated_at", ""), "pkg": None, "why": ""}
    if not PACKAGE_NAME.match(name) or len(name) > 214:
        record["why"] = "name"
        return record
    manifest, why = fetch_json("%s/%s/latest" % (REGISTRY, name))
    if manifest is None:
        record["why"] = why or "error"
        return record
    if not isinstance(manifest, dict):
        record["why"] = "bad-manifest"
        return record
    if manifest.get("private") is True:
        record["why"] = "private"
        return record
    if bundle_patch(manifest) is None:
        record["why"] = "no-bundle"
        return record
    slug, _dir = repo_slug(manifest.get("repository"))
    if slug != full_name.lower():
        record["why"] = "repo-mismatch"
        return record
    record["pkg"] = {"stage": "latest", "name": name}
    return record


def _is_bundle_official(manifest):
    """Official isBundle(): dsh.bundle.patch is a string or an array of strings."""
    dsh = manifest.get("dsh")
    if not isinstance(dsh, dict):
        return False
    bundle = dsh.get("bundle")
    if not isinstance(bundle, dict):
        return False
    patch = bundle.get("patch")
    return isinstance(patch, str) or (isinstance(patch, list) and all(isinstance(p, str) for p in patch))


def extract_version_candidates(packument):
    """Compact per-version tuples for prepare_market_versions.mjs (official readNpm inputs)."""
    versions = packument.get("versions")
    if not isinstance(versions, dict):
        return []
    time_map = packument.get("time") if isinstance(packument.get("time"), dict) else {}
    out = []
    for ver, man in versions.items():
        if not isinstance(man, dict):
            continue
        ts = _parse_time(time_map.get(ver))
        priv = man.get("private") is True
        dep_val = man.get("deprecated")
        dep = isinstance(dep_val, str) and dep_val != ""
        bund = _is_bundle_official(man)
        eng = man.get("engines") if isinstance(man.get("engines"), dict) else {}
        ed = eng.get("dsh") if isinstance(eng.get("dsh"), str) else None
        peers = None
        if ed is None and isinstance(man.get("peerDependencies"), dict):
            peers = {k: v for k, v in man["peerDependencies"].items()
                     if isinstance(k, str) and DSH_PEER_RE.search(k) and isinstance(v, str)}
        out.append([ver, ts, priv, dep, bund, ed, peers])
    return out


def _has_full_pkg(rec):
    return bool(rec and isinstance(rec.get("pkg"), dict) and rec["pkg"].get("version"))


def resolve_scoped(entries, cache, workers, cap):
    """Backfill definitive misses incrementally, including pre-existing negative cache hits."""
    def eligible(entry):
        fn = entry["full_name"]
        rec = cache.get(fn) or {}
        return (not rec.get("pkg") and not rec.get("scoped_checked")
                and rec.get("why") in ("404", "repo-mismatch", "no-bundle", "private")
                and len(fn) < 214 and PACKAGE_NAME.fullmatch("@" + fn.lower()))

    def resolve(entry):
        fn = entry["full_name"]
        candidate = {"repo_updated": entry.get("updated_at", ""), "pkg": {"name": "@" + fn.lower()}}
        try:
            return finish_repo(entry, candidate)
        except Exception as exc:
            # As in phase 2, isolate bad inputs. Leave the miss eligible for retry.
            print("! scoped probe %s failed: %s" % (fn, type(exc).__name__), flush=True)
            return None

    pending = list(islice(filter(eligible, entries), max(0, cap)))
    if not pending:
        return
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        for entry, result in zip(pending, pool.map(resolve, pending)):
            if not result:
                continue
            fn = entry["full_name"]
            if result.get("pkg"):
                cache[fn] = result
            elif result["why"] == "packument-404" or not result["why"].startswith(("packument-", "root-")):
                # Preserve the original reason. Retry transport errors next sync.
                cache[fn]["scoped_checked"] = True


def finish_repo(entry, record):
    """Second phase: fetch packument, keep package gate identical, extract all versions."""
    full_name = entry["full_name"]
    owner = full_name.partition("/")[0]
    prev_pkg = record.get("pkg") if isinstance(record.get("pkg"), dict) else None
    prev_good = prev_pkg if prev_pkg and prev_pkg.get("version") else None
    name = prev_pkg["name"] if prev_pkg and prev_pkg.get("name") else entry["full_name"].partition("/")[2].lower()
    scoped = name.startswith("@")
    if scoped and (name != "@" + full_name.lower() or not PACKAGE_NAME.fullmatch(name)):
        return {"repo_updated": record["repo_updated"], "pkg": None, "why": "name"}
    packument, why = fetch_json("%s/%s" % (REGISTRY, name.replace("/", "%2f")), attempts=4)
    if packument is None:
        # On transient packument failure during a TTL refresh keep the previous good pkg.
        if prev_good is not None and (not scoped or why != "404"):
            return {"repo_updated": record.get("repo_updated", ""), "pkg": prev_good,
                    "why": record.get("why", "")}
        return {"repo_updated": record.get("repo_updated", ""), "pkg": None, "why": "packument-" + str(why)}
    if not isinstance(packument, dict) or (scoped and packument.get("name") != name):
        return {"repo_updated": record["repo_updated"], "pkg": None, "why": "bad-manifest"}
    dist = packument.get("dist-tags") if isinstance(packument.get("dist-tags"), dict) else {}
    version = pick_version(packument, dist.get("latest") if isinstance(dist, dict) else None)
    if not version:
        return {"repo_updated": record["repo_updated"], "pkg": None, "why": "no-version"}
    manifest = packument.get("versions", {}).get(version)
    if not isinstance(manifest, dict):
        return {"repo_updated": record["repo_updated"], "pkg": None, "why": "no-manifest"}
    if manifest.get("private") is True or manifest.get("deprecated"):
        return {"repo_updated": record["repo_updated"], "pkg": None, "why": "deprecated"}
    if bundle_patch(manifest) is None:
        return {"repo_updated": record["repo_updated"], "pkg": None, "why": "no-bundle@" + version}
    slug, directory = repo_slug(manifest.get("repository"))
    if slug != full_name.lower():
        return {"repo_updated": record["repo_updated"], "pkg": None, "why": "repo-mismatch"}
    if scoped:
        # A registry entry can claim any GitHub URL. Require the reverse link too.
        if manifest.get("name") != name or version != dist.get("latest"):
            return {"repo_updated": record["repo_updated"], "pkg": None, "why": "bad-latest"}
        root, why = fetch_json("https://raw.githubusercontent.com/%s/HEAD/package.json" % full_name)
        if root is None and why != "404":
            if prev_good:
                return record
            return {"repo_updated": record["repo_updated"], "pkg": None, "why": "root-" + str(why)}
        if (not isinstance(root, dict) or root.get("name") != name
                or root.get("private") is True or bundle_patch(root) is None):
            return {"repo_updated": record["repo_updated"], "pkg": None, "why": "repository-mismatch"}
        # Ignore historical versions belonging to a different repository.
        packument = dict(packument, versions={
            v: m for v, m in packument["versions"].items()
            if isinstance(m, dict) and m.get("name") == name and bundle_patch(m)
            and repo_slug(m.get("repository"))[0] == slug
        })
    time_map = packument.get("time") if isinstance(packument.get("time"), dict) else {}
    ts = _parse_time(time_map.get(version))
    if ts is None:
        ts = _parse_time(time_map.get("modified"))
    if ts is None:
        return {"repo_updated": record["repo_updated"], "pkg": None, "why": "no-time"}
    pkg = {
        "name": name,
        "version": version,
        "publishTimestamp": ts,
        "engines_dsh": derive_dsh_range(manifest),
        "homepage": _homepage(manifest),
        "description": _text_loc(manifest.get("description")),
        "author": package_author(manifest, owner),
        "directory": valid_directory(directory),
        "packument_at": int(time.time()),
    }
    cands = extract_version_candidates(packument)
    if cands and PMV_OK:
        pkg["_candidates"] = cands
    else:
        # Fallback single-version list (also used when node/preparer unavailable).
        v0 = {"version": version, "publishTimestamp": ts, "source": {"type": "npm"}}
        if pkg.get("engines_dsh"):
            v0["engines"] = {"dsh": pkg["engines_dsh"]}
        pkg["versions"] = [v0]
    return {"repo_updated": record["repo_updated"], "pkg": pkg, "why": ""}


def apply_prepared_versions(cache, entries, stats):
    """Run prepare_market_versions.mjs once for all records carrying `_candidates`."""
    jobs = []
    owners = {}
    for entry in entries:
        fn = entry["full_name"]
        rec = cache.get(fn)
        if not rec or not isinstance(rec.get("pkg"), dict):
            continue
        cands = rec["pkg"].get("_candidates")
        if cands is not None:
            jobs.append({"key": fn, "name": rec["pkg"]["name"], "candidates": cands})
            owners[fn] = rec
    if not jobs:
        return
    t0 = time.time()
    tmpdir = tempfile.mkdtemp(prefix="pmv_")
    prepared = {}
    batch_size = 1500
    try:
        for bi in range(0, len(jobs), batch_size):
            batch = jobs[bi:bi + batch_size]
            in_p = os.path.join(tmpdir, "in_%d.json" % bi)
            out_p = os.path.join(tmpdir, "out_%d.json" % bi)
            with open(in_p, "w", encoding="utf-8") as fh:
                json.dump(batch, fh, ensure_ascii=False, separators=(",", ":"))
            subprocess.run(["node", PREPARER, in_p, out_p], check=True, timeout=900,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            with open(out_p, encoding="utf-8") as fh:
                prepared.update(json.load(fh))
            os.remove(in_p)
            os.remove(out_p)
            print("  prepare versions batch %d/%d (%.0fs)"
                  % (min(bi + batch_size, len(jobs)), len(jobs), time.time() - t0), flush=True)
    except Exception as exc:
        print("! prepare_market_versions failed (%s) — falling back to single version" % exc, flush=True)
        stats["versions_fallback"] = str(exc)[:120]
        for job in jobs:
            rec = owners[job["key"]]
            pkg = rec["pkg"]
            pkg.pop("_candidates", None)
            v0 = {"version": pkg["version"], "publishTimestamp": pkg["publishTimestamp"], "source": {"type": "npm"}}
            if pkg.get("engines_dsh"):
                v0["engines"] = {"dsh": pkg["engines_dsh"]}
            pkg["versions"] = [v0]
        return
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    multi = 0
    total_v = 0
    for job in jobs:
        fn = job["key"]
        rec = owners[fn]
        pkg = rec["pkg"]
        pkg.pop("_candidates", None)
        versions = (prepared.get(fn) or {}).get("versions") or []
        if not versions:
            rec["pkg"] = None
            rec["why"] = "no-valid-version"
            continue
        pkg["versions"] = versions
        if len(versions) >= 2:
            multi += 1
        total_v += len(versions)
    stats["versions_total"] = total_v
    stats["plugins_multi_version"] = multi
    stats["version_prepare_secs"] = round(time.time() - t0, 1)
    print("versions prepared: %d plugins with >=2 versions, %d version items (%.1fs)"
          % (multi, total_v, time.time() - t0), flush=True)


# ------------------------------------------------------------------ assembly

def build_plugin(entry, pkg, owner):
    vlist = []
    for v in (pkg.get("versions") or []):
        item = {
            "version": v["version"],
            "publishTimestamp": v["publishTimestamp"],
            "source": {"type": "npm"},
        }
        eng = v.get("engines")
        if isinstance(eng, dict) and isinstance(eng.get("dsh"), str):
            item["engines"] = {"dsh": eng["dsh"]}
        vlist.append(item)
    if not vlist:
        item = {
            "version": pkg["version"],
            "publishTimestamp": pkg["publishTimestamp"],
            "source": {"type": "npm"},
        }
        if pkg.get("engines_dsh"):
            item["engines"] = {"dsh": pkg["engines_dsh"]}
        vlist = [item]
    plugin = {
        "name": pkg["name"],
        "title": {"en": entry["full_name"]},
        "versions": vlist,
    }
    desc = pkg.get("description") or _text_loc(None, entry.get("description"))
    if desc:
        plugin["description"] = desc
    if pkg.get("author"):
        plugin["author"] = pkg["author"]
    if pkg.get("homepage"):
        plugin["homepage"] = pkg["homepage"]
    repo = {"url": entry.get("url") or ("https://github.com/" + entry["full_name"])}
    if pkg.get("directory"):
        repo["directory"] = pkg["directory"]
    plugin["repository"] = repo
    meta = {
        "category": entry.get("category") or "uncategorized",
        "keywords": [t for t in (entry.get("topics") or []) if isinstance(t, str)][:MAX_KEYWORDS],
        "sortKeys": {"github-stars": int(entry.get("stars") or 0)},
    }
    plugin["metadata"] = meta
    return plugin


def index_skeleton():
    return {
        "format": 1,
        "title": {"en": "Awesome DSH Plugins", "zh": "Awesome DSH Plugins · DSH 插件精选"},
        "description": {
            "en": "Installable DeepSeek Harness (DSH) plugins collected from GitHub topic dsh-plugin, "
                  "mapped to their published npm packages. Rebuilt automatically every sync.",
            "zh": "收录自 GitHub 话题 dsh-plugin 的可安装 DeepSeek Harness（DSH）插件，"
                  "对应已发布的 npm 包，随同步自动重建。",
        },
        "metadata": {
            "categories": {slug: {"title": {"en": en, "zh": zh}}
                           for slug, zh, en, _icon, _dz, _de in DECLARED_CATEGORIES},
            "sortKeys": {"github-stars": {"title": {"en": "★ Most stars", "zh": "★ 星数最多"},
                                          "order": "desc"}},
        },
        "plugins": [],
    }


def run_validator(path):
    """Run the official validator. Returns (status, payload): status in ok/invalid/unavailable."""
    if not shutil.which("node") or not os.path.exists(VALIDATOR):
        return "unavailable", {"error": {"reason": "node or validator script missing"}}
    try:
        proc = subprocess.run(["node", VALIDATOR, path, INDEX_URL],
                              capture_output=True, text=True, timeout=300)
    except Exception as exc:
        return "unavailable", {"error": {"reason": "validator run failed: %s" % exc}}
    payload = None
    for line in reversed((proc.stdout or "").strip().splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                payload = json.loads(line)
                break
            except Exception:
                continue
    if payload is None:
        return "unavailable", {"error": {"reason": (proc.stderr or "").strip()[-200:] or "no output"}}
    if proc.returncode == 3 or payload.get("validator") is False:
        return "unavailable", payload
    return ("ok" if payload.get("ok") else "invalid"), payload


def write_and_validate(index, cache_entries, args, stats):
    """Write the index (temp file first) and iteratively drop entries the validator rejects."""
    tmp = OUT + ".tmp"
    dropped = []
    for _ in range(200):
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(index, fh, ensure_ascii=False, separators=(",", ":"))
        if args.no_validate:
            break
        status, payload = run_validator(tmp)
        if status == "ok":
            stats["validator"] = payload
            break
        if status == "unavailable":
            stats["validator"] = {"ok": None, "skipped": (payload or {}).get("error", {}).get("reason")}
            print("! validator unavailable, skipping gate: %s"
                  % (payload or {}).get("error", {}).get("reason"), flush=True)
            break
        err = (payload or {}).get("error") or {}
        path = err.get("path") or "$"
        reason = str(err.get("reason"))[:80]
        mv = re.match(r"^\$\.plugins\[(\d+)\]\.versions\[(\d+)\]", path)
        m = re.match(r"^\$\.plugins\[(\d+)\]", path)
        print("! validator rejected %s — %s (%s)"
              % (path, "dropping version" if mv else "dropping entry", reason), flush=True)
        if mv:
            pi, vi = int(mv.group(1)), int(mv.group(2))
            if pi >= len(index["plugins"]) or vi >= len(index["plugins"][pi]["versions"]):
                stats["validator"] = payload
                stats["validator"]["fatal"] = True
                os.remove(tmp)
                return False, dropped
            bad_ver = index["plugins"][pi]["versions"][vi]["version"]
            index["plugins"][pi]["versions"].pop(vi)
            pname = index["plugins"][pi]["name"]
            emptied = not index["plugins"][pi]["versions"]
            if emptied:
                dropped.append(pname)
                index["plugins"].pop(pi)
            for rec in cache_entries.values():
                p = rec.get("pkg")
                if p and p.get("name") == pname:
                    if isinstance(p.get("versions"), list):
                        p["versions"] = [x for x in p["versions"] if x.get("version") != bad_ver]
                    if emptied or not p.get("versions"):
                        rec["pkg"] = None
                        rec["why"] = "invalid:" + reason
                    break
            continue
        if not m:
            stats["validator"] = payload
            stats["validator"]["fatal"] = True
            os.remove(tmp)
            return False, dropped
        idx = int(m.group(1))
        if idx >= len(index["plugins"]):
            stats["validator"] = payload
            stats["validator"]["fatal"] = True
            os.remove(tmp)
            return False, dropped
        victim = index["plugins"].pop(idx)
        dropped.append(victim["name"])
        for rec in cache_entries.values():
            if rec.get("pkg") and rec["pkg"].get("name") == victim["name"]:
                rec["pkg"] = None
                rec["why"] = "invalid:" + reason
                break
    os.replace(tmp, OUT)
    return True, dropped


# ------------------------------------------------------------------ main

def load_cache(path):
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            blob = json.load(fh)
        entries = blob.get("entries") if isinstance(blob, dict) else None
        return entries if isinstance(entries, dict) else {}
    except Exception as exc:
        print("! cache unreadable, rebuilding: %s" % exc, flush=True)
        return {}


def save_cache(path, cache, stamp):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"version": 1, "updated_at": stamp, "entries": cache},
                  fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def main():
    from mem_guard import acquire
    _mem_guard = acquire("build_market_index")
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="only probe the first N stale repos (debug)")
    ap.add_argument("--workers", type=int, default=6, help="concurrency for /latest probes")
    ap.add_argument("--packument-workers", type=int, default=4, help="concurrency for packument fetches")
    ap.add_argument("--packument-ttl-hours", type=float, default=72.0,
                    help="refresh packuments of cached market plugins older than this TTL")
    ap.add_argument("--packument-refresh-cap", type=int, default=3000,
                    help="max TTL packument refreshes per run (oldest packument_at first)")
    ap.add_argument("--scoped-cap", type=int, default=1000,
                    help="max additional scoped package probes per run (0 disables discovery)")
    ap.add_argument("--refresh-all", action="store_true", help="ignore the cache")
    ap.add_argument("--no-validate", action="store_true", help="skip the official validator gate")
    ap.add_argument("--out", default=None)
    ap.add_argument("--cache", default=None)
    args = ap.parse_args()

    global OUT, CACHE
    if args.out:
        OUT = args.out
    if args.cache:
        CACHE = args.cache
    args.cache = CACHE
    started = time.time()

    with open(SRC, encoding="utf-8") as fh:
        db = json.load(fh)
    entries = []
    for slug, items in (db.get("categories") or {}).items():
        if slug in SKIP_CATEGORIES:
            continue
        for it in items:
            if not isinstance(it, dict) or not it.get("full_name"):
                continue
            row = dict(it)
            row["category"] = slug if slug in {c[0] for c in DECLARED_CATEGORIES} else "uncategorized"
            entries.append(row)
    entries.sort(key=lambda e: (-int(e.get("stars") or 0), e["full_name"]))
    # 同一仓库可能重复出现在多个分类（约 175 个）：只保留星光最高的那行，
    # 否则会重复探测，且两边 updated_at 不一致时缓存永远“失效”。
    dedup = {}
    for e in entries:
        dedup.setdefault(e["full_name"].lower(), e)
    entries = list(dedup.values())

    cache = load_cache(args.cache)
    stale = [e for e in entries
             if args.refresh_all
             or e["full_name"] not in cache
             or cache[e["full_name"]].get("repo_updated") != (e.get("updated_at") or "")]
    if args.limit:
        stale = stale[: args.limit]
    stale_names = {e["full_name"] for e in stale}

    # Packument TTL / one-off multi-version migration refresh for cached plugins that
    # do not need a fresh /latest probe (repo_updated unchanged and not stale).
    ttl_secs = max(0.0, args.packument_ttl_hours * 3600.0)
    now_ts = int(time.time())
    pack_refresh = []
    ttl_due = []
    if not args.limit and not args.refresh_all:
        for e in entries:
            fn = e["full_name"]
            if fn in stale_names:
                continue
            rec = cache.get(fn)
            pkg = (rec or {}).get("pkg")
            if not isinstance(pkg, dict) or not pkg.get("version"):
                continue
            if "versions" not in pkg or "packument_at" not in pkg:
                pack_refresh.append(e)  # migrate legacy cache entries immediately
            elif ttl_secs > 0 and (now_ts - int(pkg.get("packument_at") or 0)) > ttl_secs:
                ttl_due.append(e)
        ttl_due.sort(key=lambda e: int((cache[e["full_name"]]["pkg"].get("packument_at") or 0)))
        if args.packument_refresh_cap >= 0:
            ttl_due = ttl_due[: args.packument_refresh_cap]
        pack_refresh.extend(ttl_due)
    pack_refresh_map = {e["full_name"]: e for e in pack_refresh}
    pack_refresh = [pack_refresh_map[k] for k in sorted(pack_refresh_map)]
    pack_refresh_names = set(pack_refresh_map)

    print("repos=%d cached=%d stale=%d pack_refresh=%d (migr/ttl)" %
          (len(entries), len(cache), len(stale), len(pack_refresh)), flush=True)

    stats = {
        "repos": len(entries),
        "cached": len(entries) - len(stale),
        "stale": len(stale),
        "reasons": {},
        "dropped": [],
        "validator": None,
    }

    # phase 1: /latest probe (small documents, high concurrency)
    t1 = time.time()
    probes = {}
    phase1 = {}
    if stale:
        done = 0
        batch_size = max(20, args.workers * 20)
        with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
            for start in range(0, len(stale), batch_size):
                batch = stale[start:start + batch_size]
                futures = {pool.submit(probe_repo, e): e for e in batch}
                for fut in concurrent.futures.as_completed(futures):
                    entry = futures[fut]
                    try:
                        rec = fut.result()
                    except Exception as exc:
                        rec = {"repo_updated": entry.get("updated_at", ""), "pkg": None,
                               "why": "probe-error:" + type(exc).__name__}
                    probes[entry["full_name"]] = rec
                    cache[entry["full_name"]] = rec
                    if rec.get("pkg"):
                        phase1[entry["full_name"]] = entry
                    done += 1
                    if done % 2000 == 0:
                        print("  probe %d/%d (%.0fs)" % (done, len(stale), time.time() - t1), flush=True)
                        if not args.limit and done % 6000 == 0:
                            save_cache(args.cache, cache, datetime.now(TZ).strftime("%Y-%m-%dT%H:%M:%S%z"))
                del futures, batch  # cap pending Future objects to one batch
    print("phase1 /latest: %d candidates from %d repos (%.0fs)"
          % (len(phase1), len(stale), time.time() - t1), flush=True)

    # phase 2: packuments for phase-1 survivors + TTL/migration refreshes
    t2 = time.time()
    pending_map = {}
    for e in stale:
        if e["full_name"] in phase1:
            pending_map[e["full_name"]] = (e, probes[e["full_name"]])
    for e in pack_refresh:
        pending_map.setdefault(e["full_name"], (e, cache.get(e["full_name"]) or probes.get(e["full_name"])))
    pending = list(pending_map.values())
    if pending:
        done = 0
        batch_size = max(20, args.packument_workers * 20)
        with concurrent.futures.ThreadPoolExecutor(args.packument_workers) as pool:
            for start in range(0, len(pending), batch_size):
                batch = pending[start:start + batch_size]
                futures = {}
                for item in batch:
                    if item[0] is None or item[1] is None:
                        continue
                    futures[pool.submit(finish_repo, item[0], item[1])] = item[0]
                for fut in concurrent.futures.as_completed(futures):
                    entry = futures[fut]
                    try:
                        rec = fut.result()
                    except Exception as exc:
                        prev = cache.get(entry["full_name"])
                        if _has_full_pkg(prev):
                            rec = prev
                        else:
                            rec = {"repo_updated": entry.get("updated_at", ""), "pkg": None,
                                   "why": "finish-error:" + type(exc).__name__}
                    cache[entry["full_name"]] = rec
                    done += 1
                    if done % 1000 == 0:
                        print("  packument %d/%d (%.0fs)" % (done, len(pending), time.time() - t2), flush=True)
                        if not args.limit:
                            save_cache(args.cache, cache, datetime.now(TZ).strftime("%Y-%m-%dT%H:%M:%S%z"))
                del futures, batch
    print("phase2 packuments: %d candidates (%.0fs)" % (len(pending), time.time() - t2), flush=True)

    resolve_scoped(stale if args.limit else entries, cache, args.packument_workers, args.scoped_cap)
    if PMV_OK:
        apply_prepared_versions(cache, entries, stats)

    # assemble
    plugins = []
    seen_names = {}
    for entry in entries:
        rec = cache.get(entry["full_name"])
        if not rec or not rec.get("pkg"):
            why = (rec or {}).get("why") or "unknown"
            key = (why.split("@")[0] or "unknown")[:28]
            stats["reasons"][key] = stats["reasons"].get(key, 0) + 1
            continue
        owner = entry["full_name"].partition("/")[0]
        plugin = build_plugin(entry, rec["pkg"], owner)
        prev = seen_names.get(plugin["name"])
        if prev is not None:
            # two repos claim the same npm package: keep the first (higher stars)
            stats["reasons"]["duplicate-name"] = stats["reasons"].get("duplicate-name", 0) + 1
            continue
        seen_names[plugin["name"]] = plugin
        plugins.append(plugin)

    plugins.sort(key=lambda p: (-(p["metadata"]["sortKeys"]["github-stars"]), p["name"]))
    stats["candidates"] = len(plugins)

    index = index_skeleton()
    index["plugins"] = plugins

    ok, dropped = write_and_validate(index, cache, args, stats)
    stats["dropped"] = dropped
    stats["plugins"] = len(index["plugins"]) if ok else 0
    stats["elapsed"] = round(time.time() - started, 1)
    stats["ok"] = bool(ok)
    stats["built_at"] = datetime.now(TZ).strftime("%Y-%m-%dT%H:%M:%S%z")
    stats["bytes"] = os.path.getsize(OUT) if ok and os.path.exists(OUT) else 0

    # persist the cache only when the run was a real build (not a --limit sample)
    if not args.limit:
        save_cache(args.cache, cache, stats["built_at"])

    with open(STATS, "w", encoding="utf-8") as fh:
        json.dump(stats, fh, ensure_ascii=False)

    print("index: %d plugins, %.1f KB, validator=%s, dropped=%d, %.0fs"
          % (stats["plugins"], stats["bytes"] / 1024.0,
             (stats.get("validator") or {}).get("ok"), len(dropped), stats["elapsed"]), flush=True)
    print(json.dumps({k: stats[k] for k in ("ok", "plugins", "bytes", "dropped", "elapsed")},
                     ensure_ascii=False), flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
