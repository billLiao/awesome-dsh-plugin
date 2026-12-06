#!/usr/bin/env python3
"""Fetch all GitHub repos with topic dsh-plugin, paginated, and merge with persistent store.

The persistent store is split by category into data/raw/<category>/part-NNN.json.
Each shard is capped at MAX_FILE_BYTES; when a category exceeds the cap it is
split into multiple part files automatically.
"""
import glob
import json
import os
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsh_classify import bucket_of  # noqa: E402

TOKEN = os.environ.get('GITHUB_TOKEN')
if not TOKEN:
    print("GITHUB_TOKEN not set")
    exit(1)

PROJECT_DIR = '/root/.nanobot/workspace/awesome-dsh-plugin'
RAW_DIR = f'{PROJECT_DIR}/data/raw'
MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB per shard — well under GitHub's 50 MB warning

# Load existing persistent data from shards + legacy single file (if present)
existing_repos = {}
legacy = f'{PROJECT_DIR}/data/raw_plugins.json'

# Legacy file first (older data), shards second (newer data wins on conflicts)
if os.path.exists(legacy):
    with open(legacy) as f:
        for repo in json.load(f):
            existing_repos[repo['id']] = repo
    print(f"Loaded {len(existing_repos)} existing repos from legacy {legacy}")

if os.path.isdir(RAW_DIR):
    for path in sorted(glob.glob(f'{RAW_DIR}/*/*.json')):
        with open(path) as f:
            for repo in json.load(f):
                existing_repos[repo['id']] = repo
    print(f"Loaded {len(existing_repos)} existing repos from persistent store (shards + legacy)")

# Fetch from API
all_items = []
page = 1
per_page = 100

while True:
    url = f"https://api.github.com/search/repositories?q=topic:dsh-plugin&sort=updated&per_page={per_page}&page={page}"
    req = urllib.request.Request(url)
    req.add_header("Authorization", f"token {TOKEN}")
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
                print(f"Error on page {page}: HTTP {e.code} (no retry)")
                break
            # transient IncompleteRead / connection resets are common on this
            # endpoint (~500KB page-1 payload); retry before giving up
            print(f"Retry page {page} (attempt {attempt}/5): {type(e).__name__}: {e}")
            time.sleep(3 * attempt)
    if data is None:
        print(f"Error on page {page} (giving up): {last_err}")
        break

    items = data.get('items', [])
    if not items:
        break

    all_items.extend(items)
    print(f"Page {page}: got {len(items)} items (total: {len(all_items)})")
    page += 1
    time.sleep(0.3)

print(f"\nFetched: {len(all_items)} repos from API")

# Explicit exclusion list — repos with the dsh-plugin topic that are not plugins.
# NOTE: do NOT use an owner==name heuristic here; several orgs name their real
# plugin repo after themselves (e.g. dsh-ssh/dsh-ssh, WhaleHarness/WhaleHarness).
# PerryLink/perrylink is the org profile repo (README = ecosystem guide), reported
# via issue #12.
EXCLUDE_FULL_NAMES = {'PerryLink/perrylink'}


def is_excluded(repo):
    return (repo.get('full_name') or '').lower() in EXCLUDE_FULL_NAMES


# Merge: add new repos, update metadata for existing ones
new_count = 0
updated_count = 0
skipped_excluded = 0
for repo in all_items:
    if is_excluded(repo):
        skipped_excluded += 1
        continue
    repo_id = repo['id']
    if repo_id in existing_repos:
        # Update metadata for existing repo (stars, description, topics, etc.)
        # full_name/url included so GitHub repo renames self-heal
        existing_repos[repo_id].update({
            'full_name': repo['full_name'],
            'name': repo['name'],
            'url': repo['url'],
            'description': repo.get('description'),
            'stargazers_count': repo['stargazers_count'],
            'updated_at': repo.get('updated_at'),
            'topics': repo.get('topics', []),
            'html_url': repo['html_url'],
        })
        updated_count += 1
    else:
        # Add new repo
        existing_repos[repo_id] = repo
        new_count += 1

# Drop excluded repos that slipped into the persistent store earlier
for rid in [rid for rid, r in existing_repos.items() if is_excluded(r)]:
    print(f"Dropped excluded repo from store: {existing_repos[rid].get('full_name')}")
    del existing_repos[rid]

# Reconcile stale names: GitHub search can lag behind repo renames — html_url is
# authoritative, so re-derive full_name/name/url from it when they disagree.
fixed_names = 0
for r in existing_repos.values():
    html = r.get('html_url') or ''
    parts = html.rstrip('/').split('/')
    if len(parts) >= 3:
        owner, name = parts[-2], parts[-1]
        if r.get('full_name') != f'{owner}/{name}':
            print(f"Reconciled renamed repo: {r.get('full_name')} -> {owner}/{name}")
            r['full_name'] = f'{owner}/{name}'
            r['name'] = name
            r['url'] = f'https://api.github.com/repos/{owner}/{name}'
            fixed_names += 1

merged_list = list(existing_repos.values())
print(f"New: {new_count}, Updated: {updated_count}, Skipped excluded: {skipped_excluded}, Renames fixed: {fixed_names}")
print(f"Total in persistent store: {len(merged_list)}")

# Save merged data to temp file for downstream scripts
with open('/tmp/all_dsh_plugins.json', 'w') as f:
    json.dump(merged_list, f, ensure_ascii=False)
print("Saved to /tmp/all_dsh_plugins.json")

# --- Save persistent store split by category, sharded by size ---
buckets = {}
for repo in merged_list:
    buckets.setdefault(bucket_of(repo), []).append(repo)

os.makedirs(RAW_DIR, exist_ok=True)
new_paths = set()
total_files = 0
for cat in sorted(buckets):
    repos = buckets[cat]
    cat_dir = f'{RAW_DIR}/{cat}'
    os.makedirs(cat_dir, exist_ok=True)
    part = 1
    chunk = []
    chunk_bytes = 0
    for repo in repos:
        item_bytes = len(json.dumps(repo, ensure_ascii=False).encode('utf-8')) + 1  # +1 for comma
        if chunk and chunk_bytes + item_bytes > MAX_FILE_BYTES:
            path = f'{cat_dir}/part-{part:03d}.json'
            with open(path, 'w') as f:
                json.dump(chunk, f, ensure_ascii=False)
            print(f"Saved {path} ({len(chunk)} repos)")
            new_paths.add(path)
            total_files += 1
            part += 1
            chunk = []
            chunk_bytes = 0
        chunk.append(repo)
        chunk_bytes += item_bytes
    if chunk:
        path = f'{cat_dir}/part-{part:03d}.json'
        with open(path, 'w') as f:
            json.dump(chunk, f, ensure_ascii=False)
        print(f"Saved {path} ({len(chunk)} repos)")
        new_paths.add(path)
        total_files += 1

# Remove stale shards (category files that no longer exist in the new set)
for old in glob.glob(f'{RAW_DIR}/*/*.json'):
    if old not in new_paths:
        os.remove(old)
        print(f"Removed stale shard {old}")

# Remove legacy single-file store only when nothing was lost in the split
if os.path.exists(legacy):
    with open(legacy) as f:
        legacy_count = len(json.load(f))
    if len(merged_list) >= legacy_count:
        os.remove(legacy)
        print(f"Removed legacy {legacy} (all {legacy_count} repos preserved in shards)")
    else:
        print(f"WARNING: kept legacy {legacy} — shards have {len(merged_list)} repos < legacy {legacy_count}")

print(f"Saved {len(merged_list)} repos into {total_files} shard files under {RAW_DIR}")
