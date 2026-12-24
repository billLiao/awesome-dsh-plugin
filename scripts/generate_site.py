#!/usr/bin/env python3
"""generate_site.py — Generate landing-page data and static SEO pages.

Inputs:
  data/plugins.json  (categorized plugin DB from generate_project.py)
  site/index.json    (optional — DSH market index, used to flag installable plugins)

Outputs (regenerated locally and in CI by scripts/generate_site.py):
  site/data/catalog.json         {meta, rows} — all non-weak plugins in one compact fetch
  site/data/weakly-related.json  compact rows for weakly-related, loaded lazily on demand
  site/data/meta.json            meta only (back-compat / quick inspection)
  site/categories/<slug>/index.html + site/sitemap.xml  (non-weak SEO landing pages)

Compact row layout (array positions fixed, decoded in site/assets/js/app.js):
  [0]=full_name  [1]=description  [2]=stars  [3]=updated epoch seconds (int)
  [4]=category index into meta.categories  [5]=topics (<=6)
  [6]=flags bitmask: 1=archived, 2=in DSH market index (installable), 4=custom url
  [7]=custom url (only present when flag 4 set and differs from github.com/<full_name>)
"""
import datetime
import json
import os
from datetime import date

from seo_pages import write_seo_pages

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "plugins.json")
MARKET_SRC = os.path.join(ROOT, "site", "index.json")
OUT = os.path.join(ROOT, "site", "data")
SITE_DIR = os.path.join(ROOT, "site")

MAX_TOPICS = 6
FLAG_ARCHIVED = 1
FLAG_INSTALLABLE = 2
FLAG_CUSTOM_URL = 4
WEAK_SLUG = "weakly-related"
KEEP_DATA_FILES = {"meta.json", "catalog.json", "weakly-related.json"}

# slug, zh name, en name, icon, zh description, en description
CATEGORIES = [
    ("ui-enhancements", "UI 增强", "UI Enhancements", "🎨",
     "增强 DSH 网页与终端界面。", "Enhance the DSH web/terminal interface."),
    ("themes-appearance", "主题外观", "Themes & Appearance", "🎭",
     "皮肤、主题与外观定制。", "Skins, themes, and appearance customization."),
    ("sessions-messages", "会话消息", "Sessions & Messages", "💬",
     "会话管理、消息编辑与分享。", "Session management, message editing, and sharing."),
    ("memory", "记忆", "Memory", "🧠",
     "持久记忆、知识库与上下文保留。", "Persistent memory, knowledge bases, and context retention."),
    ("tools-capabilities", "工具能力", "Tools & Capabilities", "🛠️",
     "视觉、浏览器、终端、SSH 等能力扩展。", "Vision, browser, terminal, SSH, and other capability extensions."),
    ("workflow-automation", "工作流自动化", "Workflow & Automation", "🔁",
     "自动化循环、定时任务与多智能体协作。", "Automation loops, scheduled tasks, and multi-agent teams."),
    ("notifications-integrations", "通知集成", "Notifications & Integrations", "🔔",
     "微信、Telegram、IM 桥接与外部集成。", "WeChat, Telegram, IM bridges, and external integrations."),
    ("models-providers", "模型接入", "Models & Providers", "🔌",
     "多模型支持与 Provider 桥接。", "Multi-model support and provider bridges."),
    ("development-runtime", "开发运行时", "Development & Runtime", "🧑‍💻",
     "插件管理器、SDK、CLI 与开发工具。", "Plugin managers, SDKs, CLIs, and developer tooling."),
    ("security-privacy", "安全隐私", "Security & Privacy", "🔒",
     "凭证管理、加密与审计工具。", "Credential management, encryption, and audit tooling."),
    ("fun", "趣味", "Just for Fun", "🎮",
     "游戏、宠物与娱乐插件。", "Games, pets, and playful plugins."),
    ("awesome-lists", "清单合集", "Awesome Lists", "📋",
     "DSH 插件精选清单与合集。", "Curated collections and awesome lists of DSH plugins."),
    ("uncategorized", "未分类", "Uncategorized", "📦",
     "尚未归类的插件。", "Plugins not yet categorized."),
    (WEAK_SLUG, "弱相关", "Weakly Related", "⚠️",
     "关联信号较弱的仓库，可能仅使用 DeepSeek API。", "Repos with weak relevance signals — may use the DeepSeek API."),
]


def _epoch(iso_str):
    if not iso_str or not isinstance(iso_str, str):
        return 0
    try:
        dt = datetime.datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return int(dt.timestamp())
    except Exception:
        return 0


def load_market_index():
    """Return (market_plugins_count, repo_keys_set) from site/index.json if present.

    repo_keys_set holds lowercase full_name values matched from title.en and
    repository.url so card full_name/url can be matched without fetching index.json.
    """
    if not os.path.exists(MARKET_SRC):
        return None, set()
    try:
        with open(MARKET_SRC, encoding="utf-8") as fh:
            data = json.load(fh)
        plugins = data.get("plugins") or []
        keys = set()
        for p in plugins:
            if not isinstance(p, dict):
                continue
            t = p.get("title")
            if isinstance(t, dict) and isinstance(t.get("en"), str):
                v = t["en"].strip().lower()
                if "/" in v:
                    keys.add(v)
            repo = p.get("repository")
            if isinstance(repo, dict) and isinstance(repo.get("url"), str):
                u = repo["url"].strip().lower().rstrip("/")
                prefix = "https://github.com/"
                if u.startswith(prefix) and u[len(prefix):].count("/") == 1:
                    keys.add(u[len(prefix):])
        return len(plugins), keys
    except Exception as exc:
        print(f"warning: could not read market index {MARKET_SRC}: {exc}")
        return None, set()


def main() -> int:
    if not os.path.exists(SRC):
        print(f"error: {SRC} not found — run fetch_plugins.py first")
        return 1

    with open(SRC, encoding="utf-8") as f:
        db = json.load(f)
    cats = db.get("categories", {})

    market_plugins, market_keys = load_market_index()

    os.makedirs(OUT, exist_ok=True)
    meta_cats = []
    cats_data = {}
    nonweak_rows = []
    weak_rows = []
    installable_count = 0
    total = 0

    for ci, (slug, zh, en, icon, desc_zh, desc_en) in enumerate(CATEGORIES):
        items = cats.get(slug, []) or []
        items = sorted(items, key=lambda x: (-int(x.get("stars") or 0), (x.get("full_name") or "").lower()))
        cats_data[slug] = items
        meta_cats.append({
            "slug": slug, "zh": zh, "en": en, "icon": icon,
            "desc_zh": desc_zh, "desc_en": desc_en, "count": len(items),
        })
        total += len(items)
        for it in items:
            fn = it.get("full_name", "")
            url = it.get("url") or ("https://github.com/" + fn)
            flags = 0
            if it.get("archived"):
                flags |= FLAG_ARCHIVED
            if fn.lower() in market_keys or url.lower().rstrip("/").replace("https://github.com/", "") in market_keys:
                flags |= FLAG_INSTALLABLE
                if slug != WEAK_SLUG:
                    installable_count += 1
            row = [
                fn,
                it.get("description") or "",
                int(it.get("stars") or 0),
                _epoch(it.get("updated_at") or ""),
                ci,
                (it.get("topics") or [])[:MAX_TOPICS],
                flags,
            ]
            if url != "https://github.com/" + fn:
                flags |= FLAG_CUSTOM_URL
                row[6] = flags
                row.append(url)
            if slug == WEAK_SLUG:
                weak_rows.append(row)
            else:
                nonweak_rows.append(row)

    generated_at = db.get("meta", {}).get("generated_at") or str(date.today())
    meta = {
        "total": total,
        "total_non_weak": len(nonweak_rows),
        "market_plugins": market_plugins,
        "installable_count": installable_count,
        "generated_at": generated_at,
        "categories": meta_cats,
    }

    with open(os.path.join(OUT, "catalog.json"), "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "rows": nonweak_rows}, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(OUT, "weakly-related.json"), "w", encoding="utf-8") as f:
        json.dump(weak_rows, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(OUT, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, separators=(",", ":"))

    # Remove legacy per-category shard files so site/data stays tidy.
    for fname in os.listdir(OUT):
        if fname.endswith(".json") and fname not in KEEP_DATA_FILES:
            os.remove(os.path.join(OUT, fname))

    seo_pages = write_seo_pages(SITE_DIR, meta_cats, cats_data, generated_at)

    print(f"site data written: {total} plugins across {len(meta_cats)} categories "
          f"(non-weak {len(nonweak_rows)} in catalog.json, installable {installable_count}, "
          f"market_plugins {market_plugins}, seo_pages {seo_pages})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
