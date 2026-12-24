#!/usr/bin/env python3
"""Shared classification logic for dsh-plugin repos.

Used by fetch_plugins.py (to bucket the persistent store by category)
and categorize_and_generate.py (to build the categorized output).

Narrow per-repo / special-case rules live in `scripts/category_overrides.json`
(override via env `DSH_CATEGORY_OVERRIDES`); general keyword/weight tables live in
`scripts/dsh_category_spec.py`. Category metadata and display order live in
`scripts/category_defs.py`.
"""
import json
import os
import re

from dsh_category_spec import (
    CATEGORY_SPEC,
    FALLBACK_MIN,
    MIN_SCORE,
    NO_FB,
    TIE_BREAK_ORDER,
    UNC_FALLBACK_TO_TOOLS,
    WEIGHTS,
)

OVERRIDES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'category_overrides.json')


def _match_rule(rule, name, text, topics):
    nc = rule.get('name_contains')
    if nc:
        if isinstance(nc, str):
            if nc not in name:
                return False
        else:
            if not all(s in name for s in nc):
                return False
    ta = rule.get('topics_all')
    if ta is not None and not all(t in topics for t in ta):
        return False
    tc = rule.get('text_contains_all')
    if tc is not None and not all(s in text for s in tc):
        return False
    if not (nc or ta is not None or tc is not None):
        return False
    return True


def load_overrides(path=None):
    p = path or os.environ.get('DSH_CATEGORY_OVERRIDES') or OVERRIDES_PATH
    with open(p, encoding='utf-8') as fh:
        return json.load(fh)


def reload_overrides(path=None):
    global _OVERRIDES, _SCORE_BONUSES, _RULES_PRE, _RULES_PRE_TOOLS
    data = load_overrides(path)
    _OVERRIDES = data
    _SCORE_BONUSES = data.get('score_bonuses', [])
    _RULES_PRE = data.get('pre_rules', [])
    _RULES_PRE_TOOLS = data.get('pre_tools_rules', [])


_OVERRIDES = load_overrides()
_SCORE_BONUSES = _OVERRIDES.get('score_bonuses', [])
_RULES_PRE = _OVERRIDES.get('pre_rules', [])
_RULES_PRE_TOOLS = _OVERRIDES.get('pre_tools_rules', [])


def _first_rule_cat(rules, name, text, topics):
    for rule in rules:
        if _match_rule(rule, name, text, topics):
            return rule['category']
    return None


def score_plugin(repo):
    """Score a repo's relevance as a DSH plugin.

    Returns (score, reasons):
      score: int, higher = more likely a real DSH plugin
      reasons: list of str describing signals

    Thresholds:
      >= 3: Strong plugin — normal categorization
      1-2:  Weak relevance — goes to weakly-related category
      <= 0: Excluded
    """
    name = repo['full_name'].lower()
    desc = (repo.get('description') or '').lower()
    topics = [t.lower() for t in repo.get('topics', [])]

    score = 0
    reasons = []

    repo_short = name.split('/')[1] if '/' in name else name

    # --- Strong signals (+2) ---

    # dsh- prefix in repo name
    if repo_short.startswith('dsh-'):
        score += 2
        reasons.append('dsh- prefix')

    # Explicitly says "for DeepSeek Harness" or "DSH plugin"
    if 'for deepseek harness' in desc or 'deepseek harness plugin' in desc:
        score += 2
        reasons.append('explicit DSH plugin declaration')
    if re.search(r'\bdsh\b.*plugin|plugin.*\bdsh\b', desc):
        score += 2
        reasons.append('explicit dsh plugin mention')

    # Has dsh-plugin topic
    if 'dsh-plugin' in topics:
        score += 2
        reasons.append('dsh-plugin topic')

    # Narrow per-repo score bonuses (from category_overrides.json score_bonuses)
    text_for_bonus = f"{name} {desc} {' '.join(topics)}"
    for bonus in _SCORE_BONUSES:
        if _match_rule(bonus, name, text_for_bonus, topics):
            score += int(bonus.get('delta', 2))
            reasons.append(bonus.get('reason') or bonus.get('id') or 'override score bonus')

    # --- Weak signals (+1) ---

    # Description mentions dsh/deepseek/harness (but not explicitly as plugin)
    if 'dsh' in desc or 'deepseek' in desc or 'harness' in desc:
        score += 1
        reasons.append('mentions dsh/deepseek/harness')

    # Description mentions both plugin and deepseek/dsh
    if ('plugin' in desc or 'plugins' in desc) and ('deepseek' in desc or 'dsh' in desc):
        score += 1
        reasons.append('mentions plugin + deepseek/dsh')

    # Awesome list about dsh plugins
    if 'awesome' in name and ('dsh' in name or 'plugin' in name):
        score += 1
        reasons.append('awesome list about dsh')

    # --- Penalties (-2) ---

    PENALTY_KEYWORDS = [
        'open-interpreter', 'claude', 'open-design', 'claude-art',
        'langchain', 'crewai', 'autogen', 'llamaindex',
        'chatgpt-retrieval-plugin', 'chatgpt-plugin',
    ]
    for kw in PENALTY_KEYWORDS:
        if kw in name or kw in desc:
            score -= 2
            reasons.append(f'penalty: mentions {kw}')

    # Empty or very short description suggests low effort / not a real plugin
    if not desc or len(desc) < 10:
        score -= 1
        reasons.append('penalty: no/short description')

    return score, reasons


# --- B3 hybrid category engine (方案 B, 2026-12-25) ---
# Precompiled once at import time. Scoring/tie-break order comes from dsh_category_spec.TIE_BREAK_ORDER
# (NOT display order). score_plugin / bucket_of thresholds above are unchanged.
CJK_RE = re.compile(r"[一-鿿]")
GENERIC_TOPICS = frozenset({
    "dsh", "dsh-plugin", "dsh-plugins", "deepseek", "deepseek-harness", "plugin", "plugins",
    "cordis", "ai", "ai-agent", "ai-agents", "agent", "agents", "llm", "llms", "tool", "tools",
    "ui", "mcp", "skill", "skills", "agent-skills", "awesome", "awesome-list", "workflow",
    "typescript", "javascript", "python", "npm", "open-source", "opensource", "github",
})
BOILERPLATE = ("deepseek harness", "deepseek-harness", "deepseek-ai")


class _Matcher:
    __slots__ = ("kwset", "items")

    def __init__(self, kws):
        seen, ordered = set(), []
        for k in kws:
            kl = k.lower()
            if kl not in seen:
                seen.add(kl)
                ordered.append(kl)
        self.kwset = frozenset(ordered)
        self.items = []
        for kl in ordered:
            if kl.startswith("/") and kl.endswith("/"):
                body = kl[1:-1]
                rx = re.compile(r"(?<![a-z0-9])" + body + r"(?![a-z0-9])", re.I)
                clean = re.sub(r"\(\?[!:=][^)]*\)", " ", body)
                runs = re.findall(r"[a-z]{3,}", clean)
                probe = max(runs, key=len) if runs else None
            elif CJK_RE.search(kl):
                rx = re.compile(re.escape(kl), re.I)
                probe = kl
            else:
                segs = [re.escape(x) for x in re.split(r"[-\s]+", kl) if x]
                body = r"\s+".join(segs)
                if not kl.endswith("s"):
                    body += r"s?"
                rx = re.compile(r"(?<![a-z0-9])" + body + r"(?![a-z0-9])", re.I)
                probe = " ".join(re.split(r"[-\s]+", kl))
            self.items.append((kl, probe, rx))

    def find(self, text):
        kwset = self.kwset
        raw = {kl for kl, probe, rx in self.items if (probe is None or probe in text) and rx.search(text)}
        return {(kl[:-1] if (kl.endswith("s") and kl[:-1] in kwset) else kl) for kl in raw}


class _CategoryEngine:
    def __init__(self):
        self.order = list(TIE_BREAK_ORDER)
        self.engines = {}
        for slug in self.order:
            sp = CATEGORY_SPEC[slug]
            sm = _Matcher(sp.get("strong", []))
            mm = _Matcher(sp.get("med", []))
            nf = {x.lower() for x in NO_FB.get(slug, [])}
            nf_exp = set(nf)
            for w in nf:
                nf_exp.add(w[:-1] if w.endswith("s") else w + "s")
            self.engines[slug] = (sm, mm, nf_exp & mm.kwset)

    def classify(self, repo, rules_pre, rules_pre_tools):
        full = (repo.get("full_name") or "").lower()
        desc = (repo.get("description") or "").lower()
        tlist = [t.lower() for t in (repo.get("topics") or [])]
        raw_text = f"{full} {desc} {tlist}".lower()
        c = _first_rule_cat(rules_pre, full, raw_text, tlist)
        if c is None:
            c = _first_rule_cat(rules_pre_tools, full, raw_text, tlist)
        if c is not None:
            return c

        desc_nb = desc
        for bp in BOILERPLATE:
            desc_nb = desc_nb.replace(bp, " ")
        repo_short = full.split("/", 1)[1] if "/" in full else full  # repo name only, never owner
        name_t = repo_short.replace("-", " ").replace("_", " ")
        desc_t = desc_nb.replace("-", " ")
        tops_f = [t for t in tlist if t not in GENERIC_TOPICS]
        tops_t = " ".join(t.replace("-", " ") for t in tops_f)

        best, best_s = None, -1.0
        fb_best, fb_s = None, -1.0
        ms, fmin = MIN_SCORE, FALLBACK_MIN
        w = WEIGHTS
        w_ns, w_nm = w["name_strong"], w["name_med"]
        w_ds, w_dm = w["desc_strong"], w["desc_med"]
        w_ts, w_tm = w["topic_strong"], w["topic_med"]
        for slug in self.order:
            sm, mm, nf_set = self.engines[slug]
            ns_s, nm_s = sm.find(name_t), mm.find(name_t)
            ds_s, dm_s = sm.find(desc_t), mm.find(desc_t)
            ts_s, tm_s = sm.find(tops_t), mm.find(tops_t)
            ns, nm, ds, dm = len(ns_s), len(nm_s), len(ds_s), len(dm_s)
            ts, tm = len(ts_s), len(tm_s)
            s = w_ns * ns + w_nm * nm + w_ds * ds + w_dm * dm + w_ts * ts + w_tm * tm
            if (ns or nm or ds or dm) and s >= ms and s > best_s + 1e-9:
                best, best_s = slug, s
            sfb = (w_ns * ns + w_ds * ds + w_ts * ts + w_nm * len(nm_s - nf_set)
                   + w_dm * len(dm_s - nf_set) + w_tm * len(tm_s - nf_set))
            if sfb >= fmin and sfb > fb_s + 1e-9:
                fb_best, fb_s = slug, sfb

        if best is not None:
            return best
        if fb_best is not None:
            return fb_best
        if UNC_FALLBACK_TO_TOOLS and desc.strip():
            return "tools-capabilities"
        return "uncategorized"


_ENGINE = _CategoryEngine()


def categorize(repo):
    """Categorize a strong plugin into a non-weak category slug (B3 hybrid engine)."""
    return _ENGINE.classify(repo, _RULES_PRE, _RULES_PRE_TOOLS)


def bucket_of(repo):
    """Return the persistent-store bucket (category key) for a repo."""
    s, _ = score_plugin(repo)
    if s >= 3:
        return categorize(repo)
    elif s >= 1:
        return 'weakly-related'
    return 'excluded'
