#!/usr/bin/env python3
"""Fetch all GitHub repos with topic dsh-plugin, paginated, and merge with persistent store.

The persistent store is split by category into data/raw/<category>/part-NNN.json.
Each shard is capped at MAX_FILE_BYTES; when a category exceeds the cap it is
split into multiple part files automatically.

B5/B6:
  - Merge also refreshes `archived` and `pushed_at` from Search results.
  - Dedupes by `full_name.lower()` (keeping the largest GitHub numeric `id` — repo
    ids grow monotonically, so a deleted-and-recreated repo's new id wins over the
    stale deleted id).
  - Rotates a bounded REST `/repos/{full_name}` refresh over the long tail so
    stars/archived/rename/404 status stay fresh (see refresh_metadata.py).
"""
import argparse
import glob
import json
import os
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsh_classify import bucket_of  # noqa: E402
from refresh_metadata import mark_search_verified, refresh_repos  # noqa: E402

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(PROJECT_DIR, 'data', 'raw')
MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB per shard — well under GitHub's 50 MB warning

# Explicit exclusion list — repos with the dsh-plugin topic that are not plugins.
# NOTE: do NOT use an owner==name heuristic here; several orgs name their real
# plugin repo after themselves (e.g. dsh-ssh/dsh-ssh, WhaleHarness/WhaleHarness).
EXCLUDE_FULL_NAMES = {'PerryLink/perrylink'}


def is_excluded(repo):
    return (repo.get('full_name') or '').lower() in EXCLUDE_FULL_NAMES


def dedupe_by_full_name(repos):
    """Dedupe case-insensitive `full_name`; keep larger `id` (newest repo incarnation).

    Returns (kept_list, removed_count). Rows missing `full_name` or `id` are kept
    (deduped by `id` when present) so bad rows never silently vanish.
    """
    best = {}
    order = []
    for r in repos:
        fn = (r.get('full_name') or '').strip().lower()
        if not fn:
            order.append(r)
            continue
        prev = best.get(fn)
        if prev is None:
            best[fn] = r
            order.append(r)
        else:
            rid = r.get('id') or 0
            pid = prev.get('id') or 0
            replace = rid > pid or (rid == pid and (r.get('stargazers_count') or 0) > (prev.get('stargazers_count') or 0))
            if replace:
                idx = order.index(prev)
                order[idx] = r
                best[fn] = r
    return order, len(repos) - len(order)


def search_topic(token, per_page=100, max_pages=10, log=print):
    all_items = []
    page = 1
    while page <= max_pages:
        url = f"https://api.github.com/search/repositories?q=topic:dsh-plugin&sort=updated&per_page={per_page}&page={page}"
        req = urllib.request.Request(url)
        req.add_header("Authorization", f"token {token}")
        req.add_header("Accept", "application/vnd.github+json")

        data = None
        last_err = None
        for attempt in range(1, 6):
            try:
                with urllib.request.urlopen(req, timeout=90) as resp:
                    data = json.loads(resp.read().decode())
                break
            except Exception as e:
                last_err = e
                # page 11 of the topic search always returns 422 (GitHub search cap);
                # other 4xx errors are not transient either — stop retrying
                if isinstance(e, urllib.error.HTTPError) and 400 <= e.code < 500:
                    log(f"Error on page {page}: HTTP {e.code} (no retry)")
                    break
                log(f"Retry page {page} (attempt {attempt}/5): {type(e).__name__}: {e}")
                time.sleep(3 * attempt)
        if data is None:
            log(f"Error on page {page} (giving up): {last_err}")
            break

        items = data.get('items', [])
        if not items:
            break

        all_items.extend(items)
        log(f"Page {page}: got {len(items)} items (total: {len(all_items)})")
        page += 1
        time.sleep(0.3)
    return all_items


def load_existing(raw_dir=RAW_DIR, legacy=None, log=print):
    existing_repos = {}
    if legacy is None:
        legacy = os.path.join(os.path.dirname(raw_dir), 'raw_plugins.json')
    if os.path.exists(legacy):
        with open(legacy) as f:
            for repo in json.load(f):
                existing_repos[repo['id']] = repo
        log(f"Loaded {len(existing_repos)} existing repos from legacy {legacy}")
    if os.path.isdir(raw_dir):
        for path in sorted(glob.glob(os.path.join(raw_dir, '*', '*.json'))):
            with open(path) as f:
                for repo in json.load(f):
                    existing_repos[repo['id']] = repo
        log(f"Loaded {len(existing_repos)} existing repos from persistent store (shards + legacy)")
    return existing_repos


def merge_items(existing_repos, all_items, now=None):
    now = now or time.time()
    new_count = updated_count = skipped_excluded = 0
    for repo in all_items:
        if is_excluded(repo):
            skipped_excluded += 1
            continue
        repo_id = repo['id']
        if repo_id in existing_repos:
            existing_repos[repo_id].update({
                'full_name': repo['full_name'],
                'name': repo['name'],
                'url': repo['url'],
                'description': repo.get('description'),
                'stargazers_count': repo['stargazers_count'],
                'updated_at': repo.get('updated_at'),
                'pushed_at': repo.get('pushed_at'),
                'archived': bool(repo.get('archived', False)),
                'topics': repo.get('topics', []),
                'html_url': repo['html_url'],
            })
            mark_search_verified(existing_repos[repo_id], repo, now)
            updated_count += 1
        else:
            repo['archived'] = bool(repo.get('archived', False))
            repo['_verified_at'] = int(now)
            existing_repos[repo_id] = repo
            new_count += 1

    for rid in [rid for rid, r in existing_repos.items() if is_excluded(r)]:
        del existing_repos[rid]

    # Reconcile stale names from html_url (repo renames)
    fixed_names = 0
    for r in existing_repos.values():
        html = r.get('html_url') or ''
        parts = html.rstrip('/').split('/')
        if len(parts) >= 3:
            owner, name = parts[-2], parts[-1]
            if r.get('full_name') != f'{owner}/{name}':
                r['full_name'] = f'{owner}/{name}'
                r['name'] = name
                r['url'] = f'https://api.github.com/repos/{owner}/{name}'
                fixed_names += 1

    merged_list = list(existing_repos.values())
    # Also merge full_name collisions that arrived via different ids: keep newest id,
    # union topics/description freshness by preferring the survivor's fields.
    merged_list, fn_removed = dedupe_by_full_name(merged_list)
    return merged_list, {
        'new': new_count, 'updated': updated_count,
        'skipped_excluded': skipped_excluded, 'fixed_names': fixed_names,
        'dedup_full_name_removed': fn_removed,
    }


def save_shards(merged_list, raw_dir=RAW_DIR, legacy=None, log=print):
    buckets = {}
    for repo in merged_list:
        buckets.setdefault(bucket_of(repo), []).append(repo)

    os.makedirs(raw_dir, exist_ok=True)
    new_paths = set()
    total_files = 0
    for cat in sorted(buckets):
        repos = buckets[cat]
        cat_dir = os.path.join(raw_dir, cat)
        os.makedirs(cat_dir, exist_ok=True)
        part, chunk, chunk_bytes = 1, [], 0
        for repo in repos:
            item_bytes = len(json.dumps(repo, ensure_ascii=False).encode('utf-8')) + 1
            if chunk and chunk_bytes + item_bytes > MAX_FILE_BYTES:
                path = os.path.join(cat_dir, f'part-{part:03d}.json')
                with open(path, 'w') as f:
                    json.dump(chunk, f, ensure_ascii=False)
                new_paths.add(path)
                total_files += 1
                part += 1
                chunk, chunk_bytes = [], 0
            chunk.append(repo)
            chunk_bytes += item_bytes
        if chunk:
            path = os.path.join(cat_dir, f'part-{part:03d}.json')
            with open(path, 'w') as f:
                json.dump(chunk, f, ensure_ascii=False)
            new_paths.add(path)
            total_files += 1

    for old in glob.glob(os.path.join(raw_dir, '*', '*.json')):
        if old not in new_paths:
            os.remove(old)

    if legacy is None:
        legacy = os.path.join(os.path.dirname(raw_dir), 'raw_plugins.json')
    if os.path.exists(legacy):
        with open(legacy) as f:
            legacy_count = len(json.load(f))
        if len(merged_list) >= legacy_count:
            os.remove(legacy)
    return total_files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--budget', type=int, default=int(os.environ.get('DSH_REFRESH_BUDGET', '3500')),
                    help='max REST repos to refresh for stale long-tail metadata (0 disables)')
    ap.add_argument('--no-refresh', action='store_true')
    ap.add_argument('--max-refresh-seconds', type=int, default=420)
    ap.add_argument('--raw-dir', default=RAW_DIR)
    args = ap.parse_args()

    token = os.environ.get('GITHUB_TOKEN')
    if not token:
        print("GITHUB_TOKEN not set")
        sys.exit(1)

    legacy = os.path.join(os.path.dirname(args.raw_dir), 'raw_plugins.json')
    existing_repos = load_existing(args.raw_dir, legacy=legacy)
    all_items = search_topic(token)
    print(f"\nFetched: {len(all_items)} repos from API")

    merged_list, info = merge_items(existing_repos, all_items)
    print(f"New: {info['new']}, Updated: {info['updated']}, Skipped excluded: {info['skipped_excluded']}, "
          f"Renames fixed: {info['fixed_names']}, Dedup full_name removed: {info['dedup_full_name_removed']}")

    if not args.no_refresh and args.budget > 0:
        removed, rstats = refresh_repos(
            merged_list, token=token, budget=args.budget,
            max_seconds=args.max_refresh_seconds, log=print,
        )
        if removed:
            removed_ids = {id(r) for r in removed}
            merged_list = [r for r in merged_list if id(r) not in removed_ids]
            print(f"Removed {len(removed)} confirmed-deleted (404 twice) repos")
        # REST rename self-heal can collide two rows onto one full_name; dedupe again.
        merged_list, fn2 = dedupe_by_full_name(merged_list)
        if fn2:
            print(f"Post-refresh full_name dedup removed: {fn2}")
    else:
        rstats = {"attempted": 0, "ok": 0}

    print(f"Total in persistent store: {len(merged_list)}")
    tmp_path = '/tmp/all_dsh_plugins.json'
    with open(tmp_path, 'w') as f:
        json.dump(merged_list, f, ensure_ascii=False)

    total_files = save_shards(merged_list, raw_dir=args.raw_dir, legacy=legacy)
    print(f"Saved {len(merged_list)} repos into {total_files} shard files under {args.raw_dir}")
    print(json.dumps({"ok": True, "fetched": len(all_items), "store": len(merged_list),
                      "refresh": rstats, "dedup_removed": info['dedup_full_name_removed']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
