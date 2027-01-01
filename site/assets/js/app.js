/* Awesome DSH Plugins — landing page app
   Vanilla JS, no dependencies.
   Data: ./data/catalog.json (meta + non-weak compact rows, 1 request)
         ./data/weakly-related.json (compact rows, lazy-loaded only when needed). */
(function () {
  "use strict";

  var PAGE_SIZE = 48;
  /* Hidden from the "all" view (and its count) unless selected directly. */
  var EXCLUDE_FROM_ALL = "weakly-related";

  /* Compact row flags (must match scripts/generate_site.py). */
  var FLAG_ARCHIVED = 1;
  var FLAG_INSTALLABLE = 2;
  var FLAG_CUSTOM_URL = 4;
  var FLAG_SCOPED = 8;

  /* ---------- i18n ---------- */

  var I18N = {
    zh: {
      heroBadge: "社区目录 · 每日两次自动同步",
      heroTitle: '一切皆<span class="grad">插件</span>',
      heroSub: '发现并搜索 DeepSeek Harness 生态中的社区插件，全部收录自 GitHub topic <code>dsh-plugin</code>。',
      searchPlaceholder: "搜索插件、功能、话题…",
      statTotal: "插件", statCats: "分类", statUpdated: "最近同步",
      all: "全部", sortLabel: "排序",
      sortStars: "最多 Star", sortUpdated: "最近更新", sortName: "名称", sortRelevance: "相关度",
      installableOnly: "仅 DSH 可装",
      installableTip: "只显示已收录进 DSH 插件市场索引、可直接在 DSH 内安装的插件",
      badgeInstallable: "DSH 可装",
      badgeInstallableTip: "已收录进本页下方 DSH 市场索引源，添加索引后可直接在 DSH 内安装",
      badgeArchived: "已归档",
      badgeArchivedTip: "该 GitHub 仓库已被作者归档（只读）",
      resultInfo: function (n) { return "共 <b>" + fmt(n) + "</b> 个插件"; },
      emptyTitle: "没有找到匹配的插件",
      emptySub: "换个关键词试试，或清除筛选条件",
      clearBtn: "清除筛选",
      loadingMore: "加载中…",
      loadError: "数据加载失败",
      loadErrorSub: "网络异常或数据同步中，请稍后重试",
      retry: "重新加载",
      footerDesc: "DeepSeek Harness 社区插件精选，由 GitHub topic dsh-plugin 自动收录与分类。",
      footerRepo: "GitHub 仓库", footerHarness: "DeepSeek Harness", footerContrib: "参与收录",
      footerMeta: "数据每日两次自动同步 · CC0 1.0",
      footerAffil: "与 DeepSeek 官方无关的社区项目",
      marketBadge: "DSH 插件市场索引源",
      marketTitle: "在 DSH 里直接安装索引收录的插件",
      marketSub: function (n) {
        var base = "把这个索引源地址添加到 DSH 的插件市场，就能直接安装索引收录的 npm 插件（下方带「DSH 可装」标识的插件均可直接安装）";
        return n ? base.replace("npm 插件", fmt(n) + " 个 npm 插件") + "。" : base + "。";
      },
      marketCopy: "复制地址", marketCopied: "已复制", marketCopyFail: "复制失败，请手动选中复制",
      marketSteps: [
        "打开 DSH → 插件 → 实验性插件 → 自定义插件市场 → 发现 → 添加索引源",
        "粘贴上面的地址并确认（DSH 会提示这是第三方索引源，需自行判断是否信任）",
        "在市场搜索插件：详情页版本列表里每个兼容版本都可单独点「安装」（顶部按钮装最新兼容稳定版），也可让 agent 帮你装",
      ],
      langBtn: "EN", htmlLang: "zh-CN",
      dateLocale: "zh-CN",
    },
    en: {
      heroBadge: "Community Directory · Synced twice daily",
      heroTitle: 'Everything is a <span class="grad">Plugin</span>',
      heroSub: 'Discover and search community plugins for the DeepSeek Harness ecosystem, collected from the GitHub topic <code>dsh-plugin</code>.',
      searchPlaceholder: "Search plugins, features, topics…",
      statTotal: "Plugins", statCats: "Categories", statUpdated: "Last sync",
      all: "All", sortLabel: "Sort",
      sortStars: "Most stars", sortUpdated: "Recently updated", sortName: "Name", sortRelevance: "Relevance",
      installableOnly: "DSH installable",
      installableTip: "Show only plugins listed in the DSH plugin market index below (installable inside DSH)",
      badgeInstallable: "DSH ready",
      badgeInstallableTip: "Listed in the DSH market index source below — installable inside DSH once you add the index",
      badgeArchived: "Archived",
      badgeArchivedTip: "This GitHub repository has been archived (read-only) by its owner",
      resultInfo: function (n) { return "<b>" + fmt(n) + "</b> plugins"; },
      emptyTitle: "No plugins found",
      emptySub: "Try a different keyword or clear the filters",
      clearBtn: "Clear filters",
      loadingMore: "Loading…",
      loadError: "Failed to load data",
      loadErrorSub: "Network issue or data is syncing — please try again",
      retry: "Retry",
      footerDesc: "A curated directory of DeepSeek Harness community plugins, auto-collected and categorized from the GitHub topic dsh-plugin.",
      footerRepo: "GitHub Repo", footerHarness: "DeepSeek Harness", footerContrib: "Contribute",
      footerMeta: "Synced twice daily · CC0 1.0",
      footerAffil: "Community project, not affiliated with DeepSeek",
      marketBadge: "DSH plugin market index source",
      marketTitle: "Install market-listed plugins straight from DSH",
      marketSub: function (n) {
        return n
          ? "Add this index URL to DSH's plugin market to install its " + fmt(n) + " listed npm plugins (every card tagged DSH ready below is included)."
          : "Add this index URL to DSH's plugin market to install its listed npm plugins (every card tagged DSH ready below is included).";
      },
      marketCopy: "Copy URL", marketCopied: "Copied", marketCopyFail: "Copy failed — select and copy manually",
      marketSteps: [
        "Open DSH → Plugins → Experimental plugins → Custom plugin market → Discover → Add index source",
        "Paste the URL above and confirm (DSH warns that this is a third-party index — trust it at your own discretion)",
        "In a plugin's detail view, each compatible version in the version list has its own Install button (the header button installs the latest compatible stable release) — or ask the agent",
      ],
      langBtn: "中", htmlLang: "en",
      dateLocale: "en-US",
    },
  };

  /* ---------- state ---------- */

  var state = {
    lang: localStorage.getItem("dsh-lang") || "zh",
    theme: localStorage.getItem("dsh-theme") || "dark",
    cat: "all",
    q: "",
    sort: "stars",
    installable: false,
    visible: PAGE_SIZE,
    plugins: [],      // loaded plugins (non-weak first; weak appended on demand)
    meta: null,
    weakLoaded: false,
    weakPromise: null,
  };

  /* ---------- dom ---------- */

  var $ = function (id) { return document.getElementById(id); };
  var els = {
    chips: $("chips"), grid: $("grid"), empty: $("empty"), sentinel: $("sentinel"),
    resultInfo: $("resultInfo"), searchInput: $("searchInput"), sortSelect: $("sortSelect"),
    statTotal: $("statTotal"), statCats: $("statCats"), statUpdated: $("statUpdated"),
  };

  /* ---------- utils ---------- */

  function fmt(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ","); }

  function fmtStars(n) {
    if (n >= 1000) return (n / 1000).toFixed(n >= 10000 ? 0 : 1).replace(/\.0$/, "") + "k";
    return String(n);
  }

  function esc(s) {
    return s.replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function escRe(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }

  function cmpStr(a, b) { return a < b ? -1 : a > b ? 1 : 0; }

  var STAR_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2l2.9 6.26 6.85.72-5.1 4.6 1.43 6.72L12 16.9l-6.08 3.4 1.43-6.72-5.1-4.6 6.85-.72z"/></svg>';
  var ARROW_SVG = '<svg class="card-arrow" viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M5 12h14m-6-6 6 6-6 6"/></svg>';

  /* ---------- i18n apply ---------- */

  function t() { return I18N[state.lang] || I18N.zh; }

  function updateMarketSub() {
    var L = t();
    var n = state.meta && typeof state.meta.market_plugins === "number" ? state.meta.market_plugins : null;
    $("marketSub").textContent = L.marketSub(n);
  }

  function syncInstallableToggleUI() {
    var L = t();
    var btn = $("installableToggle");
    if (!btn) return;
    btn.setAttribute("aria-pressed", state.installable ? "true" : "false");
    btn.title = L.installableTip;
    btn.classList.toggle("active", state.installable);
    var lbl = $("installableLabel");
    if (lbl) lbl.textContent = L.installableOnly;
    var cnt = $("installableCount");
    if (cnt) cnt.textContent = (state.meta && typeof state.meta.installable_count === "number") ? fmt(state.meta.installable_count) : "";
  }

  function applyI18n() {
    var L = t();
    document.documentElement.lang = L.htmlLang;
    $("heroBadge").textContent = L.heroBadge;
    $("heroTitle").innerHTML = L.heroTitle;
    $("heroSub").innerHTML = L.heroSub;
    els.searchInput.placeholder = L.searchPlaceholder;
    $("statTotalLabel").textContent = L.statTotal;
    $("statCatsLabel").textContent = L.statCats;
    $("statUpdatedLabel").textContent = L.statUpdated;
    $("sortLabel").textContent = L.sortLabel;
    $("optStars").textContent = L.sortStars;
    $("optUpdated").textContent = L.sortUpdated;
    $("optName").textContent = L.sortName;
    $("optRelevance").textContent = L.sortRelevance;
    $("emptyTitle").textContent = L.emptyTitle;
    $("emptySub").textContent = L.emptySub;
    $("clearBtn").textContent = L.clearBtn;
    $("footerDesc").textContent = L.footerDesc;
    $("footerRepo").textContent = L.footerRepo;
    $("footerHarness").textContent = L.footerHarness;
    $("footerContrib").textContent = L.footerContrib;
    $("footerMeta").textContent = L.footerMeta;
    $("footerAffil").textContent = L.footerAffil;
    $("marketBadge").textContent = L.marketBadge;
    $("marketTitle").textContent = L.marketTitle;
    updateMarketSub();
    $("copyUrlBtn").textContent = L.marketCopy;
    var steps = $("marketSteps").children;
    for (var i = 0; i < steps.length; i++) {
      steps[i].textContent = L.marketSteps[i] || "";
    }
    $("langToggle").textContent = L.langBtn;
    syncInstallableToggleUI();
  }

  /* ---------- data loading & compact row decoding ---------- */

  function latinWords(s) {
    var out = new Set();
    if (!s) return out;
    var parts = s.split(/[^a-z0-9]+/);
    for (var i = 0; i < parts.length; i++) if (parts[i]) out.add(parts[i]);
    return out;
  }

  function decodeRow(r) {
    var fullName = String(r[0] || "");
    var desc = r[1] || "";
    var stars = Number(r[2]) || 0;
    var u = r[3];
    var ts = typeof u === "number" ? u * 1000 : (u ? Date.parse(u) || 0 : 0);
    var ci = Number(r[4]) || 0;
    var topics = Array.isArray(r[5]) ? r[5] : [];
    var flags = Number(r[6]) || 0;
    var catSlug = (state.meta && state.meta.categories[ci]) ? state.meta.categories[ci].slug : "uncategorized";
    var url = (flags & FLAG_CUSTOM_URL) && r[7] ? r[7] : "https://github.com/" + fullName;
    var name = fullName.toLowerCase();
    var slash = name.indexOf("/");
    var owner = slash >= 0 ? name.slice(0, slash) : "";
    var repo = slash >= 0 ? name.slice(slash + 1) : name;
    var topicsStr = topics.join(" ").toLowerCase();
    return {
      full_name: fullName,
      url: url,
      description: desc,
      stars: stars,
      topics: topics,
      updated_at: typeof u === "string" ? u : "",
      _cat: catSlug,
      _ts: ts,
      _date: "",
      _arch: (flags & FLAG_ARCHIVED) !== 0,
      _inst: (flags & FLAG_INSTALLABLE) !== 0,
      _scoped: (flags & FLAG_SCOPED) !== 0,
      _name: name,
      _owner: owner,
      _repo: repo,
      _desc: desc.toLowerCase(),
      _topics: topicsStr,
      _rw: null,
      _tw: null,
    };
  }

  function getRw(p) {
    if (!p._rw) p._rw = latinWords(p._repo);
    return p._rw;
  }

  function getTw(p) {
    if (!p._tw) p._tw = latinWords(p._topics);
    return p._tw;
  }

  function getDateStr(p) {
    if (p._date) return p._date;
    p._date = p._ts ? new Date(p._ts).toISOString().slice(0, 10) : (p.updated_at ? p.updated_at.slice(0, 10) : "");
    return p._date;
  }

  function fetchJson(url) {
    return fetch(url).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status + " for " + url);
      return r.json();
    });
  }

  function ensureWeakLoaded() {
    if (state.weakLoaded) return Promise.resolve();
    if (state.weakPromise) return state.weakPromise;
    state.weakPromise = fetchJson("data/weakly-related.json").then(function (rows) {
      if (!Array.isArray(rows)) throw new Error("invalid weakly-related shard");
      var decoded = new Array(rows.length);
      for (var i = 0; i < rows.length; i++) decoded[i] = decodeRow(rows[i]);
      state.plugins = state.plugins.concat(decoded);
      state.weakLoaded = true;
      return true;
    }).catch(function (err) {
      state.weakPromise = null;
      throw err;
    });
    return state.weakPromise;
  }

  function loadData() {
    return fetchJson("data/catalog.json").then(function (payload) {
      if (!payload || !payload.meta || !Array.isArray(payload.rows)) {
        throw new Error("invalid catalog.json payload");
      }
      state.meta = payload.meta;
      var rows = payload.rows;
      var decoded = new Array(rows.length);
      for (var i = 0; i < rows.length; i++) decoded[i] = decodeRow(rows[i]);
      state.plugins = decoded;

      var validCats = ["all"].concat((state.meta.categories || []).map(function (c) { return c.slug; }));
      if (validCats.indexOf(state.cat) === -1) state.cat = "all";
      writeUrl();
      renderMeta();
      renderChips();
      applyI18n();

      if (state.cat === EXCLUDE_FROM_ALL) {
        renderGridLoading();
        return ensureWeakLoaded().then(function () { apply(); }).catch(function (err) {
          console.error(err);
          renderWeakErrorInline();
        });
      }
      apply();
      return null;
    });
  }

  function renderMeta() {
    els.statTotal.textContent = fmt(state.meta.total);
    els.statCats.textContent = String(state.meta.categories.length);
    els.statUpdated.textContent = state.meta.generated_at || "—";
    updateMarketSub();
    syncInstallableToggleUI();
  }

  /* ---------- loading / error states ---------- */

  function skeletonCardsHtml() {
    var n = window.innerWidth <= 720 ? 6 : 12;
    var card = '<div class="skeleton">'
      + '<div class="sk-bar sk-title"></div>'
      + '<div class="sk-bar sk-line"></div>'
      + '<div class="sk-bar sk-line short"></div>'
      + '<div class="sk-row"><span class="sk-pill"></span><span class="sk-pill"></span></div>'
      + "</div>";
    var html = "";
    for (var i = 0; i < n; i++) html += card;
    return html;
  }

  function renderSkeletons() {
    els.grid.innerHTML = skeletonCardsHtml();
    var chips = "";
    for (var j = 0; j < 6; j++) chips += '<div class="chip-sk"></div>';
    els.chips.innerHTML = chips;
  }

  function renderGridLoading() {
    syncObserver(false);
    els.grid.innerHTML = skeletonCardsHtml();
    els.empty.hidden = true;
  }

  function renderError() {
    var L = t();
    els.grid.innerHTML = '<div class="load-error">'
      + '<div class="empty-icon" aria-hidden="true">⚠️</div>'
      + '<p class="empty-title">' + esc(L.loadError) + "</p>"
      + '<p class="empty-sub">' + esc(L.loadErrorSub) + "</p>"
      + '<button class="btn-pill" id="retryBtn" type="button">' + esc(L.retry) + "</button></div>";
    els.chips.innerHTML = "";
    $("retryBtn").addEventListener("click", function () { location.reload(); });
  }

  function renderWeakErrorInline() {
    var L = t();
    renderGridLoading();
    els.grid.innerHTML = '<div class="load-error">'
      + '<p class="empty-title">' + esc(L.loadError) + "</p>"
      + '<p class="empty-sub">' + esc(L.loadErrorSub) + "</p>"
      + '<button class="btn-pill" id="retryWeakBtn" type="button">' + esc(L.retry) + "</button></div>";
    $("retryWeakBtn").addEventListener("click", function () {
      renderGridLoading();
      ensureWeakLoaded().then(function () { apply(); }).catch(function () { renderWeakErrorInline(); });
    });
  }


  /* ---------- chips ---------- */

  function chipHtml(slug, label, count, icon, active) {
    return '<button class="chip' + (active ? " active" : "") + '" type="button" data-cat="' + esc(slug) + '">'
      + (icon ? '<span class="chip-icon" aria-hidden="true">' + icon + "</span>" : "")
      + "<span>" + esc(label) + "</span>"
      + (typeof count === "number" ? '<span class="chip-count">' + fmt(count) + "</span>" : "")
      + "</button>";
  }

  function visibleTotal() {
    if (!state.meta) return 0;
    if (typeof state.meta.total_non_weak === "number") return state.meta.total_non_weak;
    return state.meta.total - ((state.meta.categories || []).reduce(function (acc, c) {
      return c.slug === EXCLUDE_FROM_ALL ? acc + c.count : acc;
    }, 0) || 0);
  }

  function renderChips() {
    if (!state.meta) return;
    var L = t();
    var html = chipHtml("all", L.all, visibleTotal(), "", state.cat === "all");
    var cats = state.meta.categories || [];
    for (var i = 0; i < cats.length; i++) {
      var c = cats[i];
      html += chipHtml(c.slug, state.lang === "zh" ? c.zh : c.en, c.count, c.icon || "", state.cat === c.slug);
    }
    els.chips.innerHTML = html;
    var chips = els.chips.querySelectorAll(".chip");
    for (var j = 0; j < chips.length; j++) {
      (function (chip) {
        chip.addEventListener("click", function () {
          var slug = chip.getAttribute("data-cat");
          selectCategory(slug);
        });
      })(chips[j]);
    }
    centerChip();
  }

  function selectCategory(slug) {
    state.cat = slug;
    state.visible = PAGE_SIZE;
    writeUrl();
    renderChips();
    if (slug === EXCLUDE_FROM_ALL && !state.weakLoaded) {
      renderGridLoading();
      ensureWeakLoaded().then(function () {
        if (state.cat === EXCLUDE_FROM_ALL) apply();
      }).catch(function (err) {
        console.error(err);
        if (state.cat === EXCLUDE_FROM_ALL) renderWeakErrorInline();
      });
      return;
    }
    apply();
  }

  function centerChip() {
    var active = els.chips.querySelector(".chip.active");
    if (active && active.getBoundingClientRect) {
      var cr = els.chips.getBoundingClientRect();
      var ar = active.getBoundingClientRect();
      els.chips.scrollLeft += (ar.left + ar.width / 2) - (cr.left + cr.width / 2);
    }
  }

  /* ---------- search & sorting ---------- */

  var shortReCache = new Map();
  function getShortRe(tk) {
    var re = shortReCache.get(tk);
    if (!re) {
      re = new RegExp("(^|[^a-z0-9])" + escRe(tk) + "(?=$|[^a-z0-9])");
      shortReCache.set(tk, re);
    }
    return re;
  }

  function compileTokens(q) {
    if (!q) return [];
    return q.toLowerCase().split(/\s+/).filter(Boolean).slice(0, 8).map(function (tk) {
      var short = /^[a-z0-9]+$/.test(tk) && tk.length <= 3;
      return { tk: tk, short: short, re: short ? getShortRe(tk) : null };
    });
  }

  function matchToken(p, t) {
    var tk = t.tk, best = 0, hit = false;
    if (p._scoped && tk === "@" + p._name) return 60;
    if (p._repo === tk) { hit = true; best = 60; }
    var repoMatch = t.short ? (t.re.test(p._repo) || t.re.test(p._name)) : (p._repo.indexOf(tk) !== -1 || p._name.indexOf(tk) !== -1);
    if (repoMatch) { hit = true; if (best < 22) best = 22; if (getRw(p).has(tk) && best < 40) best = 40; }
    var ownerMatch = t.short ? t.re.test(p._owner) : p._owner.indexOf(tk) !== -1;
    if (ownerMatch) { hit = true; if (best < 8) best = 8; }
    var topicMatch = t.short ? t.re.test(p._topics) : p._topics.indexOf(tk) !== -1;
    if (topicMatch) { hit = true; if (best < 10) best = 10; if (getTw(p).has(tk) && best < 16) best = 16; }
    var descMatch = t.short ? t.re.test(p._desc) : p._desc.indexOf(tk) !== -1;
    if (descMatch) { hit = true; if (best < 4) best = 4; }
    return hit ? best : -1;
  }

  /* Score of plugin against precompiled tokens; -1 = no match (AND semantics). */
  function matchScore(p, tokens) {
    var total = 0;
    for (var i = 0; i < tokens.length; i++) {
      var s = matchToken(p, tokens[i]);
      if (s < 0) return -1;
      total += s;
    }
    return total;
  }

  function currentList() {
    var q = state.q.trim().toLowerCase();
    var tokens = compileTokens(q);
    var hasQ = tokens.length > 0;
    var out = [];
    var scores = hasQ ? [] : null;
    var allPlugins = state.plugins;
    for (var i = 0; i < allPlugins.length; i++) {
      var d = allPlugins[i];
      if (state.cat === "all") {
        if (d._cat === EXCLUDE_FROM_ALL) continue;
      } else if (d._cat !== state.cat) continue;
      if (state.installable && !d._inst) continue;
      if (hasQ) {
        var sc = matchScore(d, tokens);
        if (sc < 0) continue;
        scores.push(sc);
      }
      out.push(d);
    }

    var mode = state.sort;
    if (mode === "relevance" && !hasQ) mode = "stars";
    /* cmpPrimary compares ONLY the selected sort's primary key (strict tiebreak semantics). */
    var cmpPrimary;
    if (mode === "updated") cmpPrimary = function (a, b) { return b._ts - a._ts; };
    else if (mode === "name") cmpPrimary = function (a, b) { return cmpStr(a._name, b._name); };
    else cmpPrimary = function (a, b) { return b.stars - a.stars; };
    var cmpStable = function (a, b) {
      return b.stars - a.stars || b._ts - a._ts || cmpStr(a._name, b._name);
    };

    if (!hasQ) {
      out.sort(function (a, b) {
        return cmpPrimary(a, b) || cmpStable(a, b);
      });
      return out;
    }

    /* Sort index array so _score is never written back onto plugin objects. */
    var idx = new Array(out.length);
    for (var j = 0; j < out.length; j++) idx[j] = j;
    if (mode === "relevance") {
      idx.sort(function (a, b) {
        return (scores[b] - scores[a]) || cmpPrimary(out[a], out[b]) || (a - b);
      });
    } else {
      idx.sort(function (a, b) {
        var r = cmpPrimary(out[a], out[b]);
        return r !== 0 ? r : ((scores[b] - scores[a]) || (a - b));
      });
    }
    var sorted = new Array(out.length);
    for (var k = 0; k < out.length; k++) sorted[k] = out[idx[k]];
    return sorted;
  }

  /* ---------- cards ---------- */

  function highlight(text, tokens) {
    var safe = esc(text);
    if (!tokens || !tokens.length) return safe;
    var parts = tokens.filter(function (w) { return w.length >= 2; }).slice(0, 8);
    if (!parts.length) return safe;
    try {
      var re = new RegExp("(" + parts.map(escRe).join("|") + ")", "gi");
      return safe.replace(re, "<mark>$1</mark>");
    } catch (e) {
      return safe;
    }
  }

  function hlTokens() {
    return compileTokens(state.q.trim().toLowerCase()).map(function (t) { return t.tk; });
  }

  function cardHtml(p, tokens) {
    var L = t();
    var parts = p.full_name.split("/");
    var owner = parts.length > 1 ? parts.slice(0, -1).join("/") : "";
    var repo = parts.length > 1 ? parts[parts.length - 1] : p.full_name;
    var ptopics = (p.topics || []).slice(0, 4);
    var extra = (p.topics || []).length - ptopics.length;
    var topicsHtml = ptopics.map(function (tp) {
      return '<span class="topic">' + highlight(tp, tokens) + "</span>";
    }).join("");
    if (extra > 0) topicsHtml += '<span class="topic more">+' + extra + "</span>";
    var date = getDateStr(p);
    var badges = "";
    if (p._inst) {
      badges += '<span class="tag-mkt" title="' + esc(L.badgeInstallableTip) + '">' + esc(L.badgeInstallable) + "</span>";
    }
    if (p._arch) {
      badges += '<span class="tag-arch" title="' + esc(L.badgeArchivedTip) + '">' + esc(L.badgeArchived) + "</span>";
    }
    return '<a class="card" href="' + esc(p.url) + '" target="_blank" rel="noopener">'
      + '<div class="card-top"><span class="card-name">'
      + (owner ? '<span class="owner">' + esc(owner) + '/</span>' : "")
      + highlight(repo, tokens) + "</span>"
      + '<span class="card-stars">' + STAR_SVG + fmtStars(p.stars) + "</span></div>"
      + '<p class="card-desc">' + highlight(p.description || "", tokens) + "</p>"
      + (topicsHtml ? '<div class="card-topics">' + topicsHtml + "</div>" : "")
      + '<div class="card-foot">'
      + (badges ? '<span class="card-meta">' + badges + (date ? '<span class="card-date">' + date + "</span>" : "") + "</span>" : '<span class="card-date">' + date + "</span>")
      + ARROW_SVG + "</div></a>";
  }

  /* ---------- render + infinite scroll ---------- */

  var filtered = [];
  var loadingMore = false;
  var io = null;

  function syncObserver(hasMore) {
    if (io) { io.disconnect(); io = null; }
    if (!hasMore || loadingMore) return;
    if (typeof IntersectionObserver !== "undefined") {
      if (!io) {
        io = new IntersectionObserver(function (entries) {
          for (var i = 0; i < entries.length; i++) {
            if (entries[i].isIntersecting) { loadMore(); break; }
          }
        }, { rootMargin: "600px 0px" });
      }
      io.observe(els.sentinel);
    }
  }

  function apply() {
    filtered = currentList();
    state.visible = PAGE_SIZE;
    loadingMore = false;
    var L = t();
    var infoText = L.resultInfo(filtered.length);
    els.resultInfo.innerHTML = infoText;
    els.empty.hidden = filtered.length > 0;
    writeUrl();
    if (!filtered.length) {
      els.grid.innerHTML = "";
      syncObserver(false);
      return;
    }
    var tokens = hlTokens();
    var initial = filtered.slice(0, PAGE_SIZE).map(function (p) { return cardHtml(p, tokens); }).join("");
    if (filtered.length > PAGE_SIZE) {
      initial += '<div class="loading-more" id="loadingMore">' + esc(L.loadingMore) + "</div>";
    }
    els.grid.innerHTML = initial;
    syncObserver(filtered.length > PAGE_SIZE);
  }

  function loadMore() {
    if (loadingMore || state.visible >= filtered.length) return;
    loadingMore = true;
    var next = Math.min(state.visible + PAGE_SIZE, filtered.length);
    var tokens = hlTokens();
    var html = filtered.slice(state.visible, next).map(function (p) { return cardHtml(p, tokens); }).join("");
    var slot = document.getElementById("loadingMore");
    if (slot && slot.parentNode === els.grid) {
      slot.insertAdjacentHTML("beforebegin", html);
    } else {
      els.grid.insertAdjacentHTML("beforeend", html);
    }
    state.visible = next;
    loadingMore = false;
    if (state.visible >= filtered.length) {
      if (slot && slot.parentNode === els.grid) els.grid.removeChild(slot);
      syncObserver(false);
    }
  }

  /* ---------- URL state ---------- */

  var SORT_KEYS = ["stars", "updated", "name", "relevance"];

  function readUrl() {
    var sp = new URLSearchParams(location.search);
    var cat = sp.get("cat") || "all";
    state.cat = cat;
    state.q = sp.get("q") || "";
    var sort = sp.get("sort") || "stars";
    state.sort = SORT_KEYS.indexOf(sort) !== -1 ? sort : "stars";
    state.installable = sp.get("installable") === "1";
    var lang = sp.get("lang");
    if (lang === "zh" || lang === "en") state.lang = lang;
    els.searchInput.value = state.q;
    els.sortSelect.value = state.sort;
  }

  function writeUrl() {
    var sp = new URLSearchParams();
    if (state.cat && state.cat !== "all") sp.set("cat", state.cat);
    if (state.q && state.q.trim()) sp.set("q", state.q.trim());
    if (state.sort && state.sort !== "stars") sp.set("sort", state.sort);
    if (state.installable) sp.set("installable", "1");
    if (state.lang && state.lang !== "zh") sp.set("lang", state.lang);
    var s = sp.toString();
    var next = location.pathname + (s ? "?" + s : "");
    if (typeof history !== "undefined" && history.replaceState) {
      history.replaceState(null, "", next);
    }
  }

  /* ---------- theme ---------- */

  function applyTheme() {
    document.documentElement.setAttribute("data-theme", state.theme);
    var btn = $("themeToggle");
    if (btn) {
      btn.textContent = state.theme === "dark" ? "☀" : "☾";
      btn.setAttribute("aria-label", state.theme === "dark" ? "Switch to light theme" : "Switch to dark theme");
    }
  }

  /* ---------- events ---------- */

  function bindEvents() {
    var timer = null;
    els.searchInput.addEventListener("input", function () {
      if (timer) clearTimeout(timer);
      timer = setTimeout(function () {
        state.q = els.searchInput.value;
        apply();
      }, 90);
    });

    els.sortSelect.addEventListener("change", function () {
      var v = els.sortSelect.value;
      state.sort = SORT_KEYS.indexOf(v) !== -1 ? v : "stars";
      apply();
    });

    var instBtn = $("installableToggle");
    if (instBtn) {
      instBtn.addEventListener("click", function () {
        state.installable = !state.installable;
        syncInstallableToggleUI();
        apply();
      });
    }

    $("clearBtn").addEventListener("click", function () {
      state.q = "";
      state.cat = "all";
      state.sort = "stars";
      state.installable = false;
      els.searchInput.value = "";
      els.sortSelect.value = "stars";
      renderChips();
      syncInstallableToggleUI();
      apply();
      els.searchInput.focus();
    });

    $("langToggle").addEventListener("click", function () {
      state.lang = state.lang === "zh" ? "en" : "zh";
      localStorage.setItem("dsh-lang", state.lang);
      applyI18n();
      renderChips();
      apply();
    });

    $("themeToggle").addEventListener("click", function () {
      state.theme = state.theme === "dark" ? "light" : "dark";
      localStorage.setItem("dsh-theme", state.theme);
      applyTheme();
    });

    $("copyUrlBtn").addEventListener("click", function () {
      var btn = $("copyUrlBtn");
      var L = t();
      var text = $("marketUrl").value || $("marketUrl").textContent || "";
      function done(ok) {
        btn.textContent = ok ? L.marketCopied : L.marketCopyFail;
        setTimeout(function () { btn.textContent = t().marketCopy; }, 1600);
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(false); });
      } else if (typeof document.execCommand === "function") {
        try {
          $("marketUrl").select && $("marketUrl").select();
          done(document.execCommand("copy"));
        } catch (e) { done(false); }
      } else {
        done(false);
      }
    });

    window.addEventListener("scroll", function () {
      if (typeof IntersectionObserver === "undefined" && filtered.length > state.visible) {
        if ((window.innerHeight || 0) + (window.scrollY || 0) >= document.documentElement.scrollHeight - 800) loadMore();
      }
    }, { passive: true });
  }

  /* ---------- boot ---------- */

  readUrl();
  applyTheme();
  renderSkeletons();
  applyI18n();
  bindEvents();
  loadData().catch(function (err) {
    console.error(err);
    renderError();
  });
})();
