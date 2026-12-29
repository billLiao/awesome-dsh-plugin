#!/usr/bin/env python3
"""D2: classification v2 dry-run (report + candidate rules only; never changes prod rules).

Compares current dsh_classify.categorize (with D1 category_overrides.json loaded) against
a candidate v2 category ruleset on all strong repos (score_plugin >= 3) in data/raw shards.
score_plugin, weakly-related threshold, and online classification code are untouched.

Usage: python3 scripts/classify_v2_dryrun.py
Outputs:
  - console summary
  - JSON stats: /tmp/dsh_classify_v2_stats.json
  - Markdown reports:
      workspace/dsh-classification-v2-dryrun.md
      docs/classification-v2/dryrun-report.md
"""
import ast
import collections
import glob
import json
import os
import re
import sys
from datetime import datetime, timezone, timedelta

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, SCRIPT_DIR)

import dsh_classify as dc  # noqa: E402

RAW_DIR = os.path.join(ROOT, "data", "raw")
CAND_PATH = os.path.join(ROOT, "docs", "classification-v2", "v2-rules.candidate.json")
STATS_OUT = "/tmp/dsh_classify_v2_stats.json"
REPORT_WORKSPACE = "/root/.nanobot/workspace/dsh-classification-v2-dryrun.md"
REPORT_REPO = os.path.join(ROOT, "docs", "classification-v2", "dryrun-report.md")
TZ = timezone(timedelta(hours=8))

ALL_CATS = [
    "ui-enhancements", "themes-appearance", "sessions-messages", "memory",
    "tools-capabilities", "workflow-automation", "notifications-integrations",
    "models-providers", "development-runtime", "security-privacy",
    "fun", "awesome-lists", "uncategorized",
]
ZH_NAMES = {
    "ui-enhancements": "UI 增强", "themes-appearance": "主题外观",
    "sessions-messages": "会话消息", "memory": "记忆",
    "tools-capabilities": "工具能力", "workflow-automation": "工作流自动化",
    "notifications-integrations": "通知集成", "models-providers": "模型接入",
    "development-runtime": "开发运行时", "security-privacy": "安全隐私",
    "fun": "趣味", "awesome-lists": "清单合集", "uncategorized": "未分类",
}
CJK_RE = re.compile(r"[一-鿿]")


def extract_base_keywords():
    """Parse categorize() AST to read its literal keyword lists per category slug."""
    src_path = os.path.join(SCRIPT_DIR, "dsh_classify.py")
    tree = ast.parse(open(src_path, encoding="utf-8").read(), filename=src_path)
    base = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "categorize":
            for stmt in node.body:
                if not isinstance(stmt, ast.If) or len(stmt.body) != 1:
                    continue
                ret = stmt.body[0]
                if not (isinstance(ret, ast.Return) and isinstance(ret.value, ast.Constant)):
                    continue
                test = stmt.test
                if not (isinstance(test, ast.Call) and isinstance(test.func, ast.Name) and test.func.id == "any"):
                    continue
                gen = test.args[0]
                if not isinstance(gen, ast.GeneratorExp):
                    continue
                lst = gen.generators[0].iter
                if isinstance(lst, ast.List):
                    base[ret.value.value] = [e.value for e in lst.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
    assert len(base) == 11, f"expected 11 keyword categories, got {sorted(base)}"
    return base


class KeywordMatcher:
    def __init__(self, boundary=True):
        self.boundary = boundary
        self._cache = {}

    def match(self, kw, text):
        if not kw:
            return False
        if not self.boundary or CJK_RE.search(kw) or not re.search(r"[a-z0-9]", kw):
            return kw in text
        cre = self._cache.get(kw)
        if cre is None:
            cre = re.compile(r"(?<![a-z0-9])" + re.escape(kw) + r"(?![a-z0-9])")
            self._cache[kw] = cre
        return cre.search(text) is not None

    def matched_kws(self, kws, text):
        return [kw for kw in kws if self.match(kw, text)]


def build_v2_context(cfg, base):
    boundary = bool(cfg.get("latin_word_boundary", True))
    matcher = KeywordMatcher(boundary)
    remove = cfg.get("remove", {})
    add = cfg.get("add", {})
    kw_map = {}
    for slug in ALL_CATS:
        if slug == "uncategorized":
            continue
        b = base.get(slug, [])
        rm = set(remove.get(slug, []))
        kws = [k for k in b if k not in rm]
        for k in add.get(slug, []):
            if k not in kws:
                kws.append(k)
        # dedupe preserving order
        seen = set()
        kw_map[slug] = [k for k in kws if not (k in seen or seen.add(k))]
    order = list(cfg.get("order", []))
    expected = set(ALL_CATS) - {"awesome-lists", "uncategorized"}
    assert set(order) == expected and len(order) == len(expected), f"order must cover 11 slugs once: {order}"
    compiled = {}
    for slug, kws in kw_map.items():
        entries = []
        for kw in kws:
            cre = None
            if boundary and not CJK_RE.search(kw) and re.search(r"[a-z0-9]", kw):
                cre = re.compile(r"(?<![a-z0-9])" + re.escape(kw) + r"(?![a-z0-9])")
            entries.append((kw, cre))
        compiled[slug] = entries
    return {"cfg": cfg, "matcher": matcher, "kw_map": kw_map, "order": order, "compiled": compiled}


def pre_hits(entries, text, limit=None):
    out = []
    for kw, cre in entries:
        ok = (cre.search(text) is not None) if cre is not None else (kw in text)
        if ok:
            out.append(kw)
            if limit and len(out) >= limit:
                break
    return out


CUR_COMPILED = {}


def cur_all_hits(slug, text, name, topics):
    if slug in ("uncategorized", "awesome-lists"):
        if slug == "awesome-lists":
            t2 = text.replace("根目录", "")
            if any(k in t2 for k in ("awesome", "curated", "collection", "精选", "目录")) and ("plugin" in text or "dsh" in text):
                return ["awesome/curated"]
        return []
    entries = CUR_COMPILED.get(slug)
    if entries is None:
        base = extract_base_keywords()
        entries = [(k, None) for k in dict.fromkeys(base.get(slug, []))]
        CUR_COMPILED[slug] = entries
    hits = pre_hits(entries, text, None)
    rules = dc._RULES_PRE + (dc._RULES_PRE_TOOLS if slug == "tools-capabilities" else [])
    for r in rules:
        if r.get("category") == slug and dc._match_rule(r, name, text, topics):
            return ["override"] + hits[:3]
    return hits


def categorize_v2(repo, ctx, base):
    name = repo["full_name"].lower()
    desc = (repo.get("description") or "").lower()
    topics = [t.lower() for t in (repo.get("topics") or [])]
    text = f"{name} {desc} {' '.join(topics)}"
    m = ctx["matcher"]
    cfg = ctx["cfg"]

    if cfg.get("awesome_lists_first", True):
        text_list_check = text.replace("根目录", "")
        if m.matched_kws(["awesome", "curated", "collection", "精选", "目录"], text_list_check) and ("plugin" in text or "dsh" in text):
            return "awesome-lists", ["awesome/curated/collection"]

    if cfg.get("keep_overrides", True):
        cat = dc._first_rule_cat(dc._RULES_PRE, name, text, topics)
        if cat is not None:
            return cat, ["override:pre_rule"]

    for slug in ctx["order"]:
        if slug == "tools-capabilities" and cfg.get("keep_overrides", True):
            cat = dc._first_rule_cat(dc._RULES_PRE_TOOLS, name, text, topics)
            if cat is not None:
                return cat, ["override:pre_tools_rule"]
        hit = pre_hits(ctx["compiled"].get(slug, []), text, limit=4)
        if hit:
            return slug, hit
    return "uncategorized", []


def cur_trigger_kws(slug, text, name, topics, base):
    """Which keywords of the winning current category matched (for samples/metrics)."""
    if slug == "uncategorized":
        return []
    if slug == "awesome-lists":
        return [k for k in ("awesome", "curated", "collection", "精选", "目录") if k in text.replace("根目录", "")]
    for rule in dc._RULES_PRE:
        if dc._match_rule(rule, name, text, topics):
            if rule.get("name_contains"):
                nc = rule["name_contains"]
                return ["override:" + (nc if isinstance(nc, str) else "+".join(nc))]
            return ["override:rule"]
    # stop early categories from contributing false triggers: only return this slug's own hits
    # (callers use this for repos already categorized into `slug` by categorize()).
    return [k for k in dict.fromkeys(base.get(slug, [])) if k in text][:4]


UI_WORD_RE = re.compile(r"(?<![a-z0-9])ui(?![a-z0-9])")
LITE_CAND_PATH = os.path.join(ROOT, "docs", "classification-v2", "v2-rules.lite.candidate.json")


def load_strong_repos():
    by_fn = {}
    raw_rows = 0
    for p in sorted(glob.glob(os.path.join(RAW_DIR, "*", "*.json"))):
        with open(p, encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, list):
            continue
        for r in data:
            if not isinstance(r, dict) or not r.get("full_name"):
                continue
            raw_rows += 1
            key = r["full_name"].lower()
            prev = by_fn.get(key)
            if prev is None or (r.get("id") or 0) > (prev.get("id") or 0):
                by_fn[key] = r
    strong = []
    for r in by_fn.values():
        s, _ = dc.score_plugin(r)
        if s >= 3:
            strong.append(r)
    return raw_rows, len(by_fn), strong


def add_sample(bucket, stars, item, cap=5):
    bucket.append((stars, item))
    bucket.sort(key=lambda x: (-x[0], x[1]["full_name"]))
    if len(bucket) > cap:
        del bucket[cap:]


def empty_variant_metrics():
    return {"ui_bare_only": 0, "ui_no_word_ui": 0, "modelish_not_models": 0, "modelish_total": 0,
            "wechat_sessions": 0, "wechat_notif": 0, "wechat_total": 0,
            "tools_pi_hit": 0, "tools_pi_only": 0, "tools_pi_moved_out": 0}


def run_variant(vname, cfg, base, strong, cur_cache, is_v2=True):
    ctx = build_v2_context(cfg, base) if is_v2 else None
    counts = {c: 0 for c in ALL_CATS}
    matrix = {c: collections.Counter() for c in ALL_CATS}
    flow_samples = collections.defaultdict(list)
    m = empty_variant_metrics()
    unchanged = 0

    for idx, r in enumerate(strong):
        c_cat, c_kws, text = cur_cache[idx]
        name = r["full_name"].lower()
        topics = [t.lower() for t in (r.get("topics") or [])]
        if is_v2:
            cat, cat_kws = categorize_v2(r, ctx, base)
        else:
            cat, cat_kws = c_cat, c_kws
        stars = r.get("stargazers_count") or r.get("stars") or 0

        counts[cat] += 1
        if not is_v2:
            matrix[cat][cat] += 1
        if is_v2:
            matrix[c_cat][cat] += 1
            if c_cat == cat:
                unchanged += 1
            else:
                add_sample(flow_samples[(c_cat, cat)], stars, {
                    "full_name": r["full_name"], "stars": stars,
                    "cur_kws": c_kws[:4], "v2_kws": cat_kws[:4],
                })

        is_modelish = ("model" in text or "provider" in text or "llm" in text or "模型" in text)
        is_wechat = ("wechat" in text or "微信" in text)

        if cat == "ui-enhancements":
            has_override = bool(cat_kws and cat_kws[0].startswith("override"))
            clean = [k for k in cat_kws if not k.startswith("override")]
            if not has_override and clean == ["ui"]:
                m["ui_bare_only"] += 1
            if not UI_WORD_RE.search(text):
                m["ui_no_word_ui"] += 1
        if is_modelish:
            m["modelish_total"] += 1
            if cat != "models-providers":
                m["modelish_not_models"] += 1
        if is_wechat:
            m["wechat_total"] += 1
            if cat == "sessions-messages":
                m["wechat_sessions"] += 1
            elif cat == "notifications-integrations":
                m["wechat_notif"] += 1
        if not is_v2:
            if cat == "tools-capabilities" and c_kws and c_kws[0] != "override" and "pi" in c_kws:
                m["tools_pi_hit"] += 1
                if [k for k in c_kws if k != "override"] == ["pi"]:
                    m["tools_pi_only"] += 1

    # cross: for cur tools pi-only repos, how many moved out under this variant
    if is_v2:
        for idx, r in enumerate(strong):
            c_cat, c_kws, _ = cur_cache[idx]
            if c_cat == "tools-capabilities" and c_kws and c_kws[0] != "override" and "pi" in c_kws:
                if [k for k in c_kws if k != "override"] == ["pi"]:
                    cat, _ = categorize_v2(r, ctx, base)
                    if cat != "tools-capabilities":
                        m["tools_pi_moved_out"] += 1

    flows = []
    if is_v2:
        for (c, v), items in flow_samples.items():
            if c != v:
                flows.append({"from": c, "to": v, "count": matrix[c][v],
                              "samples": [it for _, it in items]})
        flows.sort(key=lambda f: (-f["count"], f["from"], f["to"]))

    cats_table = [{"slug": c, "zh": ZH_NAMES[c], "cur": counts[c]} for c in ALL_CATS]
    n = len(strong)
    return {
        "name": vname,
        "unchanged": (unchanged if is_v2 else n),
        "moved": (n - unchanged if is_v2 else 0),
        "unchanged_pct": (round(100.0 * unchanged / max(1, n), 2) if is_v2 else 100.0),
        "cats": cats_table,
        "metrics": m,
        "top_flows": flows[:30],
        "flows_total": len(flows),
        "order": cfg.get("order", []) if cfg else [],
    }


def main():
    from mem_guard import acquire
    _mem_guard = acquire("classify_v2_dryrun")
    t0 = datetime.now()
    full_cfg = json.load(open(CAND_PATH, encoding="utf-8"))
    lite_cfg = json.load(open(LITE_CAND_PATH, encoding="utf-8"))
    base = extract_base_keywords()
    raw_rows, uniq_rows, strong = load_strong_repos()

    cur_cache = []
    for r in strong:
        name = r["full_name"].lower()
        desc = (r.get("description") or "").lower()
        topics = [t.lower() for t in (r.get("topics") or [])]
        text = f"{name} {desc} {' '.join(topics)}"
        cur = dc.categorize(r)
        cur_cache.append((cur, cur_all_hits(cur, text, name, topics), text))

    v_cur = run_variant("cur", None, base, strong, cur_cache, is_v2=False)
    v_lite = run_variant("lite", lite_cfg, base, strong, cur_cache, is_v2=True)
    v_full = run_variant("full", full_cfg, base, strong, cur_cache, is_v2=True)

    stats = {
        "generated_at": datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S UTC+8"),
        "elapsed_sec": round((datetime.now() - t0).total_seconds(), 1),
        "raw_rows": raw_rows,
        "unique_full_names": uniq_rows,
        "strong_total": len(strong),
        "variants": {"cur": v_cur, "lite": v_lite, "full": v_full},
    }
    with open(STATS_OUT, "w", encoding="utf-8") as fh:
        json.dump(stats, fh, ensure_ascii=False, indent=2)
    md = render_markdown(stats)
    for out in (REPORT_WORKSPACE, REPORT_REPO):
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(md)
    for k, v in stats["variants"].items():
        print(f"{k}: unchanged={v['unchanged']} ({v['unchanged_pct']}%) moved={v['moved']}")
    print(f"strong={len(strong)} elapsed={stats['elapsed_sec']}s")
    print(f"wrote {STATS_OUT}, {REPORT_WORKSPACE}, {REPORT_REPO}")


def render_markdown(s):
    vc, vl, vf = s["variants"]["cur"], s["variants"]["lite"], s["variants"]["full"]
    L = []
    L.append("# 分类 v2 dry-run 报告（D2：仅候选方案对比，未上线）")
    L.append("")
    L.append(f"生成时间：{s['generated_at']}（计算耗时 {s['elapsed_sec']}s）")
    L.append("")
    L.append("## 0. 结论速览与边界")
    L.append("")
    L.append("- **D1（窄规则抽取）已上线、零行为变化**：`scripts/category_overrides.json`（score_bonuses 1 + pre_rules 11 + pre_tools_rules 1）由 `dsh_classify.py` 加载；抽取前后基线复算分类 diffs = 0。")
    L.append("- **D2 未应用**：本报告只是 dry-run。`dsh_classify.py`、`score_plugin()`、强弱相关阈值（≥3 强相关）与线上分类**均未改动**。")
    L.append(f"- 样本量：`data/raw` 行 {s['raw_rows']:,} → 按 `full_name.lower()` 去重后 {s['unique_full_names']:,} → 强相关 **{s['strong_total']:,}** 条。")
    L.append("")
    L.append("| 方案 | 定位 | 迁移仓库数 | 分类不变比例 |")
    L.append("| --- | --- | ---: | ---: |")
    L.append(f"| 现网（含 D1） | 基线 | 0 | 100.0% |")
    L.append(f"| **D2-lite** | 词边界 + 微信通知优先级修正 + 仅删 2 个非专属词 | {vl['moved']:,}（{round(100-vl['unchanged_pct'],2)}%） | {vl['unchanged_pct']}% |")
    L.append(f"| D2 全量版 | 词边界 + 11 类大重排 + 6 类删词 | {vf['moved']:,}（{round(100-vf['unchanged_pct'],2)}%） | {vf['unchanged_pct']}% |")
    L.append("")
    L.append("- **一句话建议**：D2 全量版一次性改动太猛（`uncategorized` 暴涨、`models/security/dev` 把小提及词放大成大类），**不建议直接上线**；想改就优先拍 **D2-lite**，或继续基于 D2-lite 微调后再跑本报告。")
    L.append("")
    L.append("## 1. 两个候选方案具体改了什么")
    L.append("")
    L.append("共同前提：`score_plugin` 与 `weakly-related` 边界完全不动；`keep_overrides=true`（保留 D1 的 pre_rules / pre_tools_rules）；`awesome_lists_first=true`；`add={}`（不新增关键词，便于归因）。")
    L.append("")
    L.append("### D2-lite（`docs/classification-v2/v2-rules.lite.candidate.json`）")
    L.append("1. **拉丁词按词边界匹配**（`(?<![a-z0-9])kw(?![a-z0-9])`，`_`/`-` 算边界，中文词仍按子串）：消灭 `pi` 误伤 `api`/`pinterest`、`ui` 误伤 `guidelines`/`buildui` 等子串假命中。")
    L.append("2. **优先级只挪一格**：把 `notifications-integrations` 从 `workflow-automation` 之后挪到 `sessions-messages` 之前，其余顺序与线上一模一样。原因：通知类关键词表里本来就有 `wechat`/`微信`/`telegram`，但排在前面的 `sessions-messages` 用 `chat` 先把微信类仓库抢走了。")
    L.append("3. **只删 2 个非专属词**：`ui-enhancements` 去掉 `background`（把后台任务守护进程误拉进 UI）、`tools-capabilities` 去掉 `easy`（匹配「easy to use」）。保留 `harness`/`git`/`config`/`导入`/`usage` 等所有其他词，避免仓库掉出所有类别进 `uncategorized`。")
    L.append("")
    L.append("### D2 全量版（`docs/classification-v2/v2-rules.candidate.json`）")
    L.append("1. 拉丁词词边界匹配（同 lite）。")
    L.append("2. **11 类大重排**：`security → notifications → themes → models → memory → dev → workflow → sessions → ui → tools → fun`（把 models/security/dev/notifications 全提到 ui/sessions/workflow/tools 前面）。")
    L.append("3. **6 类删词**：`ui` 去 `usage/quota/spend/billing/账单/background`；`workflow` 去 `harness`；`tools` 去 `easy/git`；`sessions` 去 `导入`；`dev` 去 `config/配置/安装`；`models` 去 `proxy`。")
    L.append("")
    L.append("**D2-lite 也要提前知道的两个副作用**（看表不踩坑）：")
    L.append("- `notifications-integrations` 从 80 → 1,963（+1,883）里，`wechat` 只贡献约 +279；其余约 1,600 个来自它词表里的 `bridge`/`integration`/`vscode`/`notify`/`telegram` 等词，在提前后从 workflow/tools 抢到了原本归那些类的插件。若你希望 notifications 只收「通知/IM 推送」，拍板时可以说「lite 同时精简 notifications 的 `bridge`/`vscode`/`integration` 泛词」，迁移数会小很多。")
    L.append("- `tools` 被 `pi` 词边界释放出的插件，很多落到了后面的 `workflow-automation` 的 `harness` 词（Top1 流向 tools→workflow 1,818 个主要是这个原因），所以 `uncategorized` 只小幅 +437 而没有暴涨。")
    L.append("")
    L.append("## 2. 13 类数量对比")
    L.append("")
    L.append("| 分类 | 现网 | D2-lite | lite 净变化 | v2 全量 | 全量净变化 |")
    L.append("| --- | ---: | ---: | ---: | ---: | ---: |")
    for c_row, l_row, f_row in zip(vc["cats"], vl["cats"], vf["cats"]):
        def fmt_d(d):
            return f"+{d:,}" if d > 0 else (f"{d:,}" if d < 0 else "0")
        L.append(f"| {c_row['zh']}（`{c_row['slug']}`） | {c_row['cur']:,} | {l_row['cur']:,} | {fmt_d(l_row['cur']-c_row['cur'])} | {f_row['cur']:,} | {fmt_d(f_row['cur']-c_row['cur'])} |")
    L.append("")
    L.append("## 3. 关键基线指标对比（强相关仓库内）")
    L.append("")
    mc, ml, mf = vc["metrics"], vl["metrics"], vf["metrics"]
    def row3(label, a, b, c, extra_a="", extra_b="", extra_c=""):
        L.append(f"| {label} | {a:,}{extra_a} | {b:,}{extra_b} | {c:,}{extra_c} |")
    L.append("| 指标 | 现网 | D2-lite | v2 全量 |")
    L.append("| --- | ---: | ---: | ---: |")
    row3("ui-enhancements 中「仅裸 ui 命中」（无 override）", mc["ui_bare_only"], ml["ui_bare_only"], mf["ui_bare_only"])
    row3("ui-enhancements 中「文本无独立 ui 词」", mc["ui_no_word_ui"], ml["ui_no_word_ui"], mf["ui_no_word_ui"])
    row3("文本含 `model/provider/llm` 或「模型」的仓库总数", mc["modelish_total"], ml["modelish_total"], mf["modelish_total"])
    L.append(f"| 上述仓库中不在 `models-providers` 的比例 | {round(100.0*mc['modelish_not_models']/max(1,mc['modelish_total']),2)}% | {round(100.0*ml['modelish_not_models']/max(1,ml['modelish_total']),2)}% | {round(100.0*mf['modelish_not_models']/max(1,mf['modelish_total']),2)}% |")
    L.append(f"| 文本含 `wechat` 或「微信」的仓库总数 | {mc['wechat_total']:,} | {ml['wechat_total']:,} | {mf['wechat_total']:,} |")
    row3("　其中落在 `sessions-messages`（会话消息）", mc["wechat_sessions"], ml["wechat_sessions"], mf["wechat_sessions"])
    row3("　其中落在 `notifications-integrations`（通知集成）", mc["wechat_notif"], ml["wechat_notif"], mf["wechat_notif"])
    L.append(f"| `tools-capabilities` 中命中关键词 `pi` 的数量（现网口径） | {mc['tools_pi_hit']:,} | 见下方迁出数 | 见下方迁出数 |")
    L.append(f"| `tools-capabilities` 中仅靠 `pi` 命中的数量（现网口径） | {mc['tools_pi_only']:,} | 见下方迁出数 | 见下方迁出数 |")
    L.append("")
    L.append(f"- 现网仅靠 `pi` 进 tools 的 {mc['tools_pi_only']:,} 个仓库中，D2-lite 把 **{ml['tools_pi_moved_out']:,}** 个迁出 tools，v2 全量把 **{mf['tools_pi_moved_out']:,}** 个迁出 tools（绝大多数是因为 `api`/`pinterest` 等词里的 `pi` 子串被词边界排除）。")
    L.append("- 说明「文本含模型词却不在 models-providers」：单纯提到 `llm`/`模型`/`codex` 不等于主类就是模型接入（很多 UI 插件支持切换模型、很多工具带模型参数）。D2-lite 保持 models 原位置所以该比例基本不变；v2 全量靠把 models 提前强行压低了比例，但代价是把大量非模型插件塞进 models。这是分类口径选择问题，不是 bug。")
    L.append("")
    L.append("## 4. D2-lite Top 迁移流向（各附 5 个高星样例）")
    L.append("")
    L.append("完整 Top 30 流向（lite 与 full 各一份，含 `cur_kws`/`v2_kws`）与完整矩阵见 `/tmp/dsh_classify_v2_stats.json`。")
    L.append("")
    cat_cur = {c["slug"]: c["cur"] for c in vc["cats"]}
    for i, f in enumerate(vl["top_flows"][:15], 1):
        pct_of_src = round(100.0 * f["count"] / max(1, cat_cur.get(f["from"], 1)), 1)
        L.append(f"### {i}. `{f['from']}` → `{f['to']}`：{f['count']:,} 个（占源类 {pct_of_src}%）")
        L.append("")
        for it in f["samples"]:
            ck = ", ".join(f"`{k}`" for k in it["cur_kws"]) or "—"
            vk = ", ".join(f"`{k}`" for k in it["v2_kws"]) or "—"
            L.append(f"- `{it['full_name']}`（★{it['stars']:,}）：现网命中 {ck} → lite 命中 {vk}")
        L.append("")
    L.append("## 5. v2 全量 Top 迁移流向速览（各附 3 个样例，供对比风险）")
    L.append("")
    for i, f in enumerate(vf["top_flows"][:8], 1):
        L.append(f"{i}. `{f['from']}` → `{f['to']}`：**{f['count']:,}** 个 — 样例：" + "、".join(f"`{it['full_name']}`" for it in f["samples"][:3]))
    L.append("")
    L.append("从全量版 Top 流向能直接看到风险来源：删掉 `harness` 后，`workflow-automation` 大批仓库直接掉进 `uncategorized`；而 `models` 提前后，`codex`/`llm`/`模型` 把原本只顺带提到这些词的 UI / 工具插件大批吸进 `models-providers`。")
    L.append("")
    L.append("## 6. 复现与拍板选项")
    L.append("")
    L.append("复现（在仓库根目录执行，纯本地只读 `data/raw`，约 1 分钟，不触碰线上规则）：")
    L.append("")
    L.append("```bash")
    L.append("python3 scripts/classify_v2_dryrun.py")
    L.append("```")
    L.append("")
    L.append("候选规则文件：`docs/classification-v2/v2-rules.lite.candidate.json`（低争议版）、`docs/classification-v2/v2-rules.candidate.json`（全量版）。改其中 `order`/`remove`/`add` 后重跑即可看新数字。")
    L.append("")
    L.append("拍板选项：")
    L.append("1. **维持现状**：只保留已上线的 D1 窄规则，D2 两版都不上线。")
    L.append("2. **上线 D2-lite**：把 lite 规则写进 `dsh_classify.categorize`（词边界 + notifications 前移 + 删 `background`/`easy`），下轮同步全量重分类生效；分类页和 README 会出现上表规模的归属调整（预期内 diff）。")
    L.append("3. **上线 v2 全量**（不推荐）：接受约 67.7% 仓库迁移、`uncategorized` 与 `models` 大幅膨胀的口径后果。")
    L.append("4. **继续调候选**：告诉我你想保哪几条（例如「只要词边界」「词边界 + 微信修正，别删 background/easy」「models 也想提前但只限名称/topic 含模型词」），我改候选配置重跑出精确迁移数再拍板。")
    L.append("")
    return "\n".join(L)


if __name__ == "__main__":
    main()
