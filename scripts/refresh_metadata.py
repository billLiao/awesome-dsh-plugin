#!/usr/bin/env python3
"""refresh_metadata.py — rotate-refresh long-tail GitHub repo metadata via REST.

Search API (fetch_plugins.py) only covers the ~1,000 most recently updated repos
and never updates `archived`/`pushed_at` for cached ids. This module refreshes
live `stargazers_count`, `archived`, `pushed_at` and renames via REST
`GET /repos/{full_name}` (core bucket, 5,000 req/h — GraphQL is unavailable for
the current fine-grained PAT).

Priority: repos with the oldest `_verified_at` (epoch seconds; 0 = never verified)
are refreshed first. Repos already refreshed by the current Search batch get
`_verified_at = now` and are skipped for `min_skip_age` seconds.

Deleted/renamed handling:
  - 200: update fields, reconcile `full_name`/`html_url` on rename, clear `_404_count`.
  - 404: increment `_404_count`; only drop the repo after 2 separate confirmations
         (first miss keeps the repo, second miss on a later run removes it).
  - 403/429 rate-limit: stop the batch cleanly and keep everything refreshed so far.

CLI standalone mode rewrites `data/raw/<cat>/part-NNN.json` shards (no extra files
are placed under data/raw so `*/*.json` globs never read non-shard files).
"""
import argparse
import concurrent.futures
import glob
import json
import os
import sys
import time
import urllib.error
import urllib.request

RAW_DIR_DEFAULT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "raw")
API = "https://api.github.com"


def _token(token=""):
    return token or os.environ.get("GITHUB_TOKEN") or ""


def _http_json(path, token, timeout=20):
    req = urllib.request.Request(API + path, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "awesome-dsh-plugin-metadata-refresh/1.0",
    })
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, dict(resp.headers), json.loads(resp.read().decode("utf-8"))


def core_remaining(token):
    try:
        _st, _hdrs, data = _http_json("/rate_limit", token, timeout=15)
        return int(data["resources"]["core"]["remaining"])
    except Exception:
        return None


def _fetch_one(full_name, token):
    """Return (kind, full_name, payload, headers). kind in ok/404/rate/ transient."""
    for attempt in range(2):
        try:
            st, hdrs, data = _http_json("/repos/" + full_name, token, timeout=20)
            if st == 200 and isinstance(data, dict):
                return "ok", full_name, data, hdrs
            return "transient", full_name, st, hdrs
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return "404", full_name, None, e.headers
            if e.code in (403, 429):
                return "rate", full_name, e.code, e.headers
            if e.code in (400, 422):
                return "transient", full_name, e.code, e.headers
            if attempt == 1:
                return "transient", full_name, e.code, e.headers
        except Exception:
            if attempt == 1:
                return "transient", full_name, "net", {}
        time.sleep(0.8)
    return "transient", full_name, "retry", {}


def _apply_ok(repo, data, now):
    repo["stargazers_count"] = data.get("stargazers_count", repo.get("stargazers_count", 0))
    if "archived" in data:
        repo["archived"] = bool(data["archived"])
    if data.get("pushed_at"):
        repo["pushed_at"] = data["pushed_at"]
    new_full = data.get("full_name")
    if new_full and "/" in new_full and new_full != repo.get("full_name"):
        repo["full_name"] = new_full
        repo["name"] = data.get("name") or new_full.split("/")[-1]
        repo["url"] = f"https://api.github.com/repos/{new_full}"
        repo["html_url"] = data.get("html_url") or f"https://github.com/{new_full}"
    elif data.get("html_url"):
        repo["html_url"] = data["html_url"]
    repo["_verified_at"] = int(now)
    repo["_404_count"] = 0
    # Keep archived repos' last-seen push time fresh for downstream consumers.


def mark_search_verified(repo, item, now):
    """Apply fields already present in a Search API result (saves REST calls)."""
    repo["stargazers_count"] = item.get("stargazers_count", repo.get("stargazers_count", 0))
    repo["archived"] = bool(item.get("archived", repo.get("archived", False)))
    if item.get("pushed_at"):
        repo["pushed_at"] = item["pushed_at"]
    repo["_verified_at"] = int(now)
    repo["_404_count"] = 0


def refresh_repos(repos, token="", budget=3500, max_seconds=240, workers=6,
                  min_skip_age=3600, now=None, log=print):
    """Refresh `repos` (list of dicts) in place; returns list of removed repos and stats."""
    tok = _token(token)
    now = now or time.time()
    stats = {"budget": budget, "attempted": 0, "ok": 0, "missing_first": 0,
             "removed_404": 0, "rate_stopped": False, "elapsed_s": 0.0}
    if not tok:
        log("metadata refresh skipped: GITHUB_TOKEN not set")
        return [], stats
    budget = int(budget)
    if budget <= 0:
        return [], stats
    rem = core_remaining(tok)
    if rem is not None:
        budget = max(0, min(budget, rem - 300))
        stats["budget"] = budget
        log(f"REST core remaining={rem} -> effective budget={budget}")
    candidates = [
        r for r in repos
        if r.get("full_name") and (now - float(r.get("_verified_at") or 0)) >= min_skip_age
    ]
    candidates.sort(key=lambda r: float(r.get("_verified_at") or 0))
    candidates = candidates[:budget]
    stats["attempted"] = len(candidates)
    if not candidates:
        return [], stats

    t0 = time.time()
    removed_ids = set()

    # Process in chunks so a rate-limit stop or time cap never loses earlier results.
    chunk_size = workers * 25
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        for start in range(0, len(candidates), chunk_size):
            if time.time() - t0 > max_seconds:
                log(f"metadata refresh time cap ({max_seconds}s) reached at {start}")
                break
            chunk = candidates[start:start + chunk_size]
            stop_for_rate = False
            futs = {pool.submit(_fetch_one, r["full_name"], tok): r for r in chunk}
            for fut in concurrent.futures.as_completed(futs):
                r = futs[fut]
                try:
                    kind, _fn, payload, hdrs = fut.result()
                except Exception:
                    continue
                if kind == "ok":
                    _apply_ok(r, payload, now)
                    stats["ok"] += 1
                elif kind == "404":
                    cnt = int(r.get("_404_count") or 0) + 1
                    r["_404_count"] = cnt
                    r["_verified_at"] = int(now)
                    stats["missing_first"] += 1
                    if cnt >= 2:
                        removed_ids.add(id(r))
                        stats["removed_404"] += 1
                elif kind == "rate":
                    retry_after = 60
                    try:
                        retry_after = int((hdrs or {}).get("Retry-After") or 60)
                    except Exception:
                        pass
                    remaining = (hdrs or {}).get("X-RateLimit-Remaining")
                    reset = (hdrs or {}).get("X-RateLimit-Reset")
                    log(f"metadata refresh rate-limited (remaining={remaining}, retry_after={retry_after}s, reset={reset}) — stopping batch")
                    stats["rate_stopped"] = True
                    stop_for_rate = True
            # 403 abuse-detection secondary limits can succeed for parallel items;
            # if any chunk item got rate-limited, abort remaining chunks.
            if stop_for_rate:
                for fut in futs:
                    if not fut.done():
                        fut.cancel()
                break
            del futs, chunk  # drop per-chunk futures/results before next batch

    removed = [r for r in repos if id(r) in removed_ids]
    stats["elapsed_s"] = round(time.time() - t0, 1)
    log(f"metadata refresh done: attempted={stats['attempted']} ok={stats['ok']} "
        f"404={stats['missing_first']} removed_404={stats['removed_404']} in {stats['elapsed_s']}s")
    return removed, stats


def main():
    ap = argparse.ArgumentParser(description="Rotate-refresh REST metadata in data/raw shards")
    ap.add_argument("--budget", type=int, default=3500)
    ap.add_argument("--max-seconds", type=int, default=240)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    raw_dir = RAW_DIR_DEFAULT
    repos = []
    shard_paths = sorted(glob.glob(os.path.join(raw_dir, "*", "*.json")))
    for p in shard_paths:
        with open(p, encoding="utf-8") as fh:
            repos.extend(json.load(fh))
    print(f"loaded {len(repos)} repos from {len(shard_paths)} shards")

    removed, stats = refresh_repos(repos, budget=args.budget, max_seconds=args.max_seconds,
                                  workers=args.workers)
    removed_ids = {id(r) for r in removed}
    kept = [r for r in repos if id(r) not in removed_ids]

    # Re-bucket by current shard directory assignment (bucket_of) so renamed/archived
    # rows still live under their canonical category bucket.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from dsh_classify import bucket_of  # noqa: E402

    buckets = {}
    for r in kept:
        buckets.setdefault(bucket_of(r), []).append(r)
    os.makedirs(raw_dir, exist_ok=True)
    new_paths = set()
    for cat in sorted(buckets):
        cat_dir = os.path.join(raw_dir, cat)
        os.makedirs(cat_dir, exist_ok=True)
        chunk, chunk_bytes, part = [], 0, 1
        for r in buckets[cat]:
            b = len(json.dumps(r, ensure_ascii=False).encode("utf-8")) + 1
            if chunk and chunk_bytes + b > 10 * 1024 * 1024:
                path = os.path.join(cat_dir, f"part-{part:03d}.json")
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump(chunk, fh, ensure_ascii=False)
                new_paths.add(path)
                part += 1
                chunk, chunk_bytes = [], 0
            chunk.append(r)
            chunk_bytes += b
        if chunk:
            path = os.path.join(cat_dir, f"part-{part:03d}.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(chunk, fh, ensure_ascii=False)
            new_paths.add(path)
    for old in glob.glob(os.path.join(raw_dir, "*", "*.json")):
        if old not in new_paths:
            os.remove(old)
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
