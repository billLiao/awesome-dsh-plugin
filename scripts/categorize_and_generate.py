#!/usr/bin/env python3
"""
Categorize dsh-plugin repos and generate awesome-dsh-plugin structure.
Loads the persistent store from data/raw/<category>/part-NNN.json shards.
"""
import glob
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsh_classify import score_plugin, categorize  # noqa: E402
from category_defs import NON_WEAK_SLUGS, CAT_INFO, WEAK_SLUG  # noqa: E402
from fetch_plugins import dedupe_by_full_name, compact_repo  # noqa: E402

PROJECT_DIR = '/root/.nanobot/workspace/awesome-dsh-plugin'
RAW_DIR = os.environ.get('DSH_RAW_DIR') or f'{PROJECT_DIR}/data/raw'
OUT_JSON = os.environ.get('DSH_CATEGORIZED_JSON') or f'{PROJECT_DIR}/data/.cache/plugins_categorized.json'

# Load data from shards (fall back to /tmp/all_dsh_plugins.json if shards missing).
# Compact each shard row on load so peak RSS stays ~140MB instead of ~540MB.
repos = []
if os.path.isdir(RAW_DIR) and glob.glob(f'{RAW_DIR}/*/*.json'):
    for path in sorted(glob.glob(f'{RAW_DIR}/*/*.json')):
        with open(path, encoding='utf-8') as f:
            rows = json.load(f)
        repos.extend(compact_repo(r) for r in rows)
        del rows
    print(f"Loaded {len(repos)} repos from {RAW_DIR}")
elif os.path.exists('/tmp/all_dsh_plugins.json'):
    with open('/tmp/all_dsh_plugins.json', encoding='utf-8') as f:
        rows = json.load(f)
    repos = [compact_repo(r) for r in rows]
    del rows
    print(f"Loaded {len(repos)} repos from /tmp/all_dsh_plugins.json")
else:
    print("No data found (neither data/raw shards nor /tmp/all_dsh_plugins.json)")
    exit(1)

# Defensive B5 dedup by case-insensitive full_name (keep largest numeric repo id).
repos, _fn_dedup_removed = dedupe_by_full_name(repos)
if _fn_dedup_removed:
    print(f"Deduped by full_name: removed {_fn_dedup_removed} duplicate rows")

# Filter: exclude repos that are clearly NOT dsh plugins
# (e.g., unrelated projects that just tagged dsh-plugin)
EXCLUDE_KEYWORDS = [
    'open-design', 'claude design', 'claude-art', 'design alternative',
    'iPivotWork', 'Devina-AXIS',
]

# Score and classify all repos
scored = []
for r in repos:
    s, reasons = score_plugin(r)
    scored.append((s, reasons, r))

# Separate into strong, weak, excluded
strong_plugins = []  # score >= 3
weak_plugins = []    # score 1-2
excluded = []        # score <= 0

for s, reasons, r in scored:
    if s >= 3:
        strong_plugins.append(r)
    elif s >= 1:
        weak_plugins.append(r)
    else:
        excluded.append(r)

print(f"Total repos: {len(repos)}")
print(f"Strong plugins (score >= 3): {len(strong_plugins)}")
print(f"Weakly-related (score 1-2): {len(weak_plugins)}")
print(f"Excluded (score <= 0): {len(excluded)}")

# Use strong plugins for categorization
plugins = strong_plugins

# Categorize all plugins
categories = defaultdict(list)
for p in plugins:
    cat = categorize(p)
    categories[cat].append(p)

# Sort each category by stars descending
for cat in categories:
    categories[cat].sort(key=lambda r: -r['stargazers_count'])

print("\n=== Category Distribution ===")
cat_order = list(NON_WEAK_SLUGS)
cat_names = {k: v['name'] for k, v in CAT_INFO.items()}
cat_icons = {k: v['icon'] for k, v in CAT_INFO.items()}

for cat in cat_order:
    if cat in categories:
        print(f"  {cat_icons[cat]} {cat_names[cat]}: {len(categories[cat])} plugins")

# Add weakly-related plugins as a separate category
if weak_plugins:
    categories[WEAK_SLUG] = weak_plugins
    print(f"  {cat_icons[WEAK_SLUG]} {cat_names[WEAK_SLUG]}: {len(weak_plugins)} plugins")

total_plugins = sum(len(v) for v in categories.values())
print(f"\nTotal categorized: {total_plugins}")

# Save categorized data
output = {
    'meta': {
        'total_repos': len(repos),
        'total_plugins': total_plugins,
        'deduped_full_name': _fn_dedup_removed,
        'generated_at': __import__('datetime').datetime.now().strftime('%Y-%m-%d'),
    },
    'categories': {}
}
_out_order = list(cat_order) + [WEAK_SLUG]
_unknown_cats = [c for c in categories if c not in _out_order]
if _unknown_cats:
    raise RuntimeError(f"Uncategorized slug(s) missing from category_defs.py: {_unknown_cats}")

for cat in _out_order:
    if cat in categories and categories[cat]:
        output['categories'][cat] = [
            {
                'full_name': r['full_name'],
                'url': r['html_url'],
                'description': r.get('description') or '',
                'stars': r['stargazers_count'],
                'topics': r.get('topics', []),
                'updated_at': r.get('updated_at', ''),
                **({'archived': True} if r.get('archived') else {}),
            }
            for r in categories[cat]
        ]

# Write to disk cache (not /tmp tmpfs RAM disk) and atomically replace.
os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
tmp_out = OUT_JSON + '.tmp'
with open(tmp_out, 'w', encoding='utf-8') as f:
    json.dump(output, f, ensure_ascii=False, separators=(",", ":"))
os.replace(tmp_out, OUT_JSON)
print(f"\nSaved to {OUT_JSON}")

# Clean up legacy tmpfs intermediate once the canonical cache is written.
legacy_tmp = '/tmp/plugins_categorized.json'
if OUT_JSON != legacy_tmp and os.path.exists(legacy_tmp):
    try:
        os.remove(legacy_tmp)
    except OSError:
        pass