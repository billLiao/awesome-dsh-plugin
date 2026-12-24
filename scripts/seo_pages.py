#!/usr/bin/env python3
"""Static, crawlable category landing pages + sitemap.xml for SEO.

Writes site/categories/<slug>/index.html (non-weak categories only) and
site/sitemap.xml. Generated deterministically from data/plugins.json by
generate_site.py (locally and in CI before uploading the Pages artifact).
Does not change the homepage design.
"""
import html
import os

BASE_URL = "https://billliao.github.io/awesome-dsh-plugin"
TOP_N = 80


def _esc(s):
    return html.escape(str(s or ""), quote=True)


def _page_html(slug, zh, en, icon, desc_zh, desc_en, items, all_cats, generated_at, total_non_weak):
    canonical = f"{BASE_URL}/categories/{slug}/"
    title = f"{zh} {en} — DeepSeek Harness 插件分类 ({len(items)}) | Awesome DSH Plugins"
    meta_desc = (f"{desc_zh} {desc_en} 本分类共收录 {len(items)} 个 DeepSeek Harness 社区插件，"
                 f"含 Star 数、简介与话题标签，可在 DSH 插件市场或 GitHub 中进一步了解。")
    cards = []
    for it in items[:TOP_N]:
        fn = it.get("full_name", "")
        url = it.get("url") or f"https://github.com/{fn}"
        stars = int(it.get("stars") or 0)
        date = (it.get("updated_at") or "")[:10]
        desc = it.get("description") or ""
        topics = (it.get("topics") or [])[:4]
        topics_html = "".join(f'<span class="topic">{_esc(t)}</span>' for t in topics)
        arch = ' <span class="topic">已归档</span>' if it.get("archived") else ""
        cards.append(
            '<article class="card">'
            f'<div class="card-top"><span class="card-name">{_esc(fn)}</span>'
            f'<span class="card-stars">★ {stars}</span></div>'
            f'<p class="card-desc">{_esc(desc)}</p>'
            + (f'<div class="card-topics">{topics_html}</div>' if topics_html else "")
            + f'<div class="card-foot"><span class="card-date">{_esc(date)}{arch}</span></div></article>'
        )
    sibling = "".join(
        f'<a class="seo-cat-link{" active" if s == slug else ""}" href="../{s}/">{_esc(z)}</a>'
        for s, z, _e in all_cats if s != "weakly-related"
    )
    return f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(title)}</title>
<meta name="description" content="{_esc(meta_desc)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website">
<meta property="og:title" content="{_esc(zh)} {en} — Awesome DSH Plugins">
<meta property="og:description" content="{_esc(desc_zh)} {_esc(desc_en)}">
<meta property="og:url" content="{canonical}">
<link rel="stylesheet" href="../../assets/css/style.css">
<style>
body {{ background: var(--bg-page); color: var(--text-primary); font-family: var(--font-body); }}
a {{ color: inherit; }}
.seo-wrap {{ max-width: var(--max-w); margin: 0 auto; padding: 28px 24px 64px; }}
.seo-crumb {{ font-size: 13px; color: var(--text-tertiary); margin-bottom: 18px; }}
.seo-crumb a {{ color: var(--text-secondary); text-decoration: none; }}
.seo-crumb a:hover {{ color: var(--brand); }}
.seo-h1 {{ font-family: var(--font-display); font-size: 30px; margin-bottom: 10px; }}
.seo-sub {{ color: var(--text-secondary); font-size: 14.5px; line-height: 1.7; max-width: 860px; }}
.seo-cta {{ display: inline-block; margin-top: 16px; padding: 9px 20px; border-radius: var(--radius-pill); background: var(--brand-soft); color: var(--brand); border: 1px solid var(--brand-border); text-decoration: none; font-size: 13.5px; font-weight: 500; }}
.seo-cats {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 28px 0 22px; }}
.seo-cat-link {{ padding: 6px 14px; border-radius: var(--radius-pill); border: 1px solid var(--border-default); background: var(--bg-surface); color: var(--text-secondary); text-decoration: none; font-size: 13px; }}
.seo-cat-link.active {{ background: var(--brand-soft); border-color: var(--brand-border); color: var(--brand); }}
.seo-note {{ color: var(--text-tertiary); font-size: 13px; margin: 22px 0 14px; }}
.seo-foot {{ margin-top: 48px; padding-top: 20px; border-top: 1px solid var(--border-subtle); color: var(--text-tertiary); font-size: 12.5px; }}
.seo-foot a {{ color: var(--text-secondary); text-decoration: none; margin-right: 14px; }}
</style>
</head>
<body>
<div class="seo-wrap">
  <nav class="seo-crumb" aria-label="Breadcrumb"><a href="../../">Awesome DSH Plugins</a> / {icon} {_esc(zh)}</nav>
  <h1 class="seo-h1">{icon} {_esc(zh)} · {_esc(en)}</h1>
  <p class="seo-sub">{_esc(desc_zh)} {_esc(desc_en)}<br>本分类共 <b>{len(items)}</b> 个插件（全站非弱相关共 {total_non_weak:,} 个，数据每 12 小时自动同步，最近更新 {_esc(generated_at)}）。下方按 Star 数列出前 {min(TOP_N, len(items))} 个插件。</p>
  <a class="seo-cta" href="../../?cat={slug}">进入交互目录浏览全部 {len(items):,} 个插件（支持搜索、排序与筛选）→</a>
  <nav class="seo-cats" aria-label="Categories">{sibling}</nav>
  <p class="seo-note">以下为本分类 Star 数最高的 {min(TOP_N, len(items))} 个 DeepSeek Harness 社区插件：</p>
  <div class="grid">{''.join(cards)}</div>
  <footer class="seo-foot">
    <a href="../../">Awesome DSH Plugins 首页</a>
    <a href="{BASE_URL}/index.json">DSH 插件市场索引源 (index.json)</a>
    <a href="https://github.com/billLiao/awesome-dsh-plugin">GitHub 仓库</a>
    <span>· CC0 1.0 · 社区项目，与 DeepSeek 官方无关</span>
  </footer>
</div>
</body>
</html>
"""


def write_seo_pages(site_dir, categories_meta, cats_data, generated_at):
    """categories_meta: list of category dicts (slug/zh/en/icon/desc_zh/desc_en);
    cats_data: dict slug -> sorted items list."""
    non_weak = [c for c in categories_meta if c["slug"] != "weakly-related"]
    total_non_weak = sum(len(cats_data.get(c["slug"], [])) for c in non_weak)
    all_cats_tuples = [(c["slug"], c["zh"], c["en"]) for c in categories_meta]
    cat_root = os.path.join(site_dir, "categories")
    os.makedirs(cat_root, exist_ok=True)
    for c in non_weak:
        d = os.path.join(cat_root, c["slug"])
        os.makedirs(d, exist_ok=True)
        items = cats_data.get(c["slug"], [])
        page = _page_html(c["slug"], c["zh"], c["en"], c["icon"], c["desc_zh"], c["desc_en"],
                          items, all_cats_tuples, generated_at, total_non_weak)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as fh:
            fh.write(page)
    urls = [f"  <url>\n    <loc>{BASE_URL}/</loc>\n    <changefreq>hourly</changefreq>\n    <priority>1.0</priority>\n  </url>"]
    for c in non_weak:
        urls.append(
            f"  <url>\n    <loc>{BASE_URL}/categories/{c['slug']}/</loc>\n"
            "    <changefreq>daily</changefreq>\n    <priority>0.8</priority>\n  </url>"
        )
    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n"
    with open(os.path.join(site_dir, "sitemap.xml"), "w", encoding="utf-8") as fh:
        fh.write(sitemap)
    return len(non_weak)
