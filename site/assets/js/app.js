/* Awesome DSH Plugins — landing page app
   Vanilla JS, no dependencies. Data: ./data/meta.json + per-category shards. */
(function () {
  "use strict";

  var PAGE_SIZE = 48;
  /* Hidden from the "all" view (and its count) unless selected directly. */
  var EXCLUDE_FROM_ALL = "weakly-related";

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
      marketTitle: "在 DSH 里直接安装这里的插件",
      marketSub: "把这个索引源地址添加到 DSH 的插件市场，就能在 DSH 里搜索并一键安装以下插件。",
      marketCopy: "复制地址", marketCopied: "已复制", marketCopyFail: "复制失败，请手动选中复制",
      marketSteps: [
        "打开 DSH → 插件 → 实验性插件 → 自定义插件市场 → 发现 → 添加索引源",
        "粘贴上面的地址并确认（DSH 会提示这是第三方索引源，需自行判断是否信任）",
        "在市场里搜索插件，选择版本安装，或在对话里让 agent 帮你装",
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
      marketTitle: "Install these plugins straight from DSH",
      marketSub: "Add this index source to DSH's plugin market to search and install the plugins listed below without leaving DSH.",
      marketCopy: "Copy URL", marketCopied: "Copied", marketCopyFail: "Copy failed — select and copy manually",
      marketSteps: [
        "Open DSH → Plugins → Experimental plugins → Custom plugin market → Discover → Add index source",
        "Paste the URL above and confirm (DSH warns that this is a third-party index — trust it at your own discretion)",
        "Search the market, pick a version to install, or just ask the agent to install it for you",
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
    visible: PAGE_SIZE,
    plugins: [],      // all loaded plugins, each with ._cat
    meta: null,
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

  var STAR_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2l2.9 6.26 6.85.72-5.1 4.6 1.43 6.72L12 16.9l-6.08 3.4 1.43-6.72-5.1-4.6 6.85-.72z"/></svg>';
  var ARROW_SVG = '<svg class="card-arrow" viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M5 12h14m-6-6 6 6-6 6"/></svg>';

  /* ---------- i18n apply ---------- */

  function t() { return I18N[state.lang]; }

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
    $("marketSub").textContent = L.marketSub;
    $("copyUrlBtn").textContent = L.marketCopy;
    var steps = $("marketSteps").children;
    for (var i = 0; i < steps.length; i++) {
      steps[i].textContent = L.marketSteps[i] || "";
    }
    $("langToggle").textContent = L.langBtn;
  }

  /* ---------- data loading ---------- */

  function loadData() {
    return fetch("data/meta.json").then(function (r) { return r.json(); }).then(function (meta) {
      state.meta = meta;
      var files = meta.categories.map(function (c) {
        return fetch("data/" + c.slug + ".json")
          .then(function (r) { return r.json(); })
          .then(function (items) {
            items.forEach(function (it) { it._cat = c.slug; });
            return items;
          });
      });
      return Promise.all(files).then(function (groups) {
        state.plugins = [].concat.apply([], groups);
        var validCats = ["all"].concat(meta.categories.map(function (c) { return c.slug; }));
        if (validCats.indexOf(state.cat) === -1) state.cat = "all";
        writeUrl();
        renderMeta();
        renderChips();
        apply();
      });
    });
  }

  function renderMeta() {
    els.statTotal.textContent = fmt(state.meta.total);
    els.statCats.textContent = String(state.meta.categories.length);
    els.statUpdated.textContent = state.meta.generated_at || "—";
  }

  /* ---------- loading / error states ---------- */

  function renderSkeletons() {
    var n = window.innerWidth <= 720 ? 6 : 12;
    var card = '<div class="skeleton">'
      + '<div class="sk-bar sk-title"></div>'
      + '<div class="sk-bar sk-line"></div>'
      + '<div class="sk-bar sk-line short"></div>'
      + '<div class="sk-row"><span class="sk-pill"></span><span class="sk-pill"></span></div>'
      + "</div>";
    var html = "";
    for (var i = 0; i < n; i++) html += card;
    els.grid.innerHTML = html;
    var chips = "";
    for (var j = 0; j < 6; j++) chips += '<div class="chip-sk"></div>';
    els.chips.innerHTML = chips;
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

  /* ---------- chips ---------- */

  function renderChips() {
    var L = t();
    var hidden = 0;
    state.meta.categories.forEach(function (c) {
      if (c.slug === EXCLUDE_FROM_ALL) hidden = c.count;
    });
    var html = chipHtml("all", "🧩", L.all, state.meta.total - hidden, state.cat === "all");
    state.meta.categories.forEach(function (c) {
      html += chipHtml(c.slug, c.icon, state.lang === "zh" ? c.zh : c.en, c.count, state.cat === c.slug);
    });
    els.chips.innerHTML = html;
    Array.prototype.forEach.call(els.chips.querySelectorAll(".chip"), function (el) {
      el.addEventListener("click", function () {
        state.cat = el.getAttribute("data-cat");
        state.visible = PAGE_SIZE;
        renderChips();
        writeUrl();
        apply();
      });
    });
    var active = els.chips.querySelector(".chip.active");
    if (active) centerChip(active);
    updateChipsFade();
  }

  /* Keep the active chip visible when the chip row scrolls (mobile);
     no-op on desktop where the row wraps and never overflows. */
  function centerChip(el) {
    var c = els.chips;
    if (c.scrollWidth <= c.clientWidth + 1) return;
    var rect = el.getBoundingClientRect();
    var cRect = c.getBoundingClientRect();
    var target = c.scrollLeft + rect.left - cRect.left - (c.clientWidth - rect.width) / 2;
    var max = c.scrollWidth - c.clientWidth;
    var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    c.scrollTo({ left: Math.max(0, Math.min(target, max)), behavior: reduceMotion ? "auto" : "smooth" });
  }

  /* Edge fades hint that more categories exist beyond the viewport. */
  function updateChipsFade() {
    var c = els.chips;
    var max = c.scrollWidth - c.clientWidth;
    c.classList.toggle("fade-left", c.scrollLeft > 4);
    c.classList.toggle("fade-right", c.scrollLeft < max - 4);
  }

  function chipHtml(slug, icon, label, count, active) {
    return '<button class="chip' + (active ? " active" : "") + '" data-cat="' + slug + '" role="tab" aria-selected="' + active + '">'
      + '<span>' + icon + "</span><span>" + esc(label) + '</span><span class="chip-count">' + fmt(count) + "</span></button>";
  }

  /* ---------- search + filter + sort ---------- */

  function score(p, tokens) {
    var name = p.full_name.toLowerCase();
    var desc = (p.description || "").toLowerCase();
    var topics = (p.topics || []).join(" ").toLowerCase();
    var total = 0;
    for (var i = 0; i < tokens.length; i++) {
      var tk = tokens[i], s = 0;
      if (name.indexOf(tk) !== -1) s += 30;
      if (topics.indexOf(tk) !== -1) s += 10;
      if (desc.indexOf(tk) !== -1) s += 4;
      if (s === 0) return -1; // AND semantics
      total += s;
    }
    return total;
  }

  function currentList() {
    var list = state.plugins;
    if (state.cat === "all") {
      list = list.filter(function (p) { return p._cat !== EXCLUDE_FROM_ALL; });
    } else {
      list = list.filter(function (p) { return p._cat === state.cat; });
    }
    var tokens = state.q.trim().toLowerCase().split(/\s+/).filter(Boolean);
    var scores = null;
    if (tokens.length) {
      var scored = [];
      scores = new Map();
      for (var i = 0; i < list.length; i++) {
        var s = score(list[i], tokens);
        if (s > 0) { scores.set(list[i], s); scored.push(list[i]); }
      }
      list = scored;
    }
    /* Relevance is a tiebreak only — the selected sort always wins. */
    var sc = function (p) { return scores ? (scores.get(p) || 0) : 0; };
    var sorters = {
      stars: function (a, b) { return b.stars - a.stars || sc(b) - sc(a) || a.full_name.localeCompare(b.full_name); },
      updated: function (a, b) { return (b.updated_at || "").localeCompare(a.updated_at || "") || b.stars - a.stars || sc(b) - sc(a); },
      name: function (a, b) { return a.full_name.localeCompare(b.full_name); },
      relevance: function (a, b) { return sc(b) - sc(a) || b.stars - a.stars || a.full_name.localeCompare(b.full_name); },
    };
    return list.slice().sort(sorters[state.sort] || sorters.stars);
  }

  /* ---------- render ---------- */

  function highlight(text, tokens) {
    if (!tokens.length || !text) return esc(text);
    var re = new RegExp("(" + tokens.map(escRe).join("|") + ")", "gi");
    return esc(text).replace(re, "<mark>$1</mark>");
  }

  function cardHtml(p, tokens) {
    var parts = p.full_name.split("/");
    var owner = parts.length > 1 ? parts.slice(0, -1).join("/") : "";
    var repo = parts.length > 1 ? parts[parts.length - 1] : p.full_name;
    var topics = (p.topics || []).slice(0, 4);
    var extra = (p.topics || []).length - topics.length;
    var topicsHtml = topics.map(function (tp) {
      return '<span class="topic">' + highlight(tp, tokens) + "</span>";
    }).join("");
    if (extra > 0) topicsHtml += '<span class="topic more">+' + extra + "</span>";
    var date = p.updated_at ? p.updated_at.slice(0, 10) : "";
    return '<a class="card" href="' + esc(p.url) + '" target="_blank" rel="noopener">'
      + '<div class="card-top"><span class="card-name">'
      + (owner ? '<span class="owner">' + esc(owner) + '/</span>' : "")
      + highlight(repo, tokens) + "</span>"
      + '<span class="card-stars">' + STAR_SVG + fmtStars(p.stars) + "</span></div>"
      + '<p class="card-desc">' + highlight(p.description || "", tokens) + "</p>"
      + (topicsHtml ? '<div class="card-topics">' + topicsHtml + "</div>" : "")
      + '<div class="card-foot"><span class="card-date">' + date + "</span>" + ARROW_SVG + "</div></a>";
  }

  function apply() {
    var L = t();
    var tokens = state.q.trim().toLowerCase().split(/\s+/).filter(Boolean);
    var list = currentList();
    filteredList = list;
    var shown = list.slice(0, state.visible);

    var html = "";
    for (var i = 0; i < shown.length; i++) html += cardHtml(shown[i], tokens);
    if (list.length > state.visible) {
      html += '<div class="loading-more" id="loadingMore">' + L.loadingMore + "</div>";
    }
    els.grid.innerHTML = html;
    els.empty.hidden = list.length > 0;
    els.resultInfo.innerHTML = L.resultInfo(list.length);

    syncObserver(list.length > state.visible);
  }

  /* Single observer instance; always disconnected before re-observing and
     callback reads live state (no stale list closure). Appending reuses
     existing card DOM nodes instead of rebuilding innerHTML. */
  var observer = null;
  var filteredList = [];

  function syncObserver(hasMore) {
    if (typeof IntersectionObserver === "undefined") return;
    if (!observer) {
      observer = new IntersectionObserver(function (entries) {
        if (entries.some(function (e) { return e.isIntersecting; })) loadMore();
      }, { rootMargin: "600px 0px" });
    }
    observer.disconnect();
    if (hasMore) observer.observe(els.sentinel);
  }

  function updateLoadingMore(hasMore) {
    var slot = $("loadingMore");
    if (hasMore && !slot) {
      els.grid.insertAdjacentHTML("beforeend", '<div class="loading-more" id="loadingMore">' + t().loadingMore + "</div>");
    } else if (!hasMore && slot && slot.parentNode) {
      slot.parentNode.removeChild(slot);
    }
  }

  function loadMore() {
    var total = filteredList.length;
    if (state.visible >= total) { syncObserver(false); return; }
    var start = state.visible;
    var end = Math.min(start + PAGE_SIZE, total);
    var tokens = state.q.trim().toLowerCase().split(/\s+/).filter(Boolean);
    var html = "";
    for (var i = start; i < end; i++) html += cardHtml(filteredList[i], tokens);
    var slot = $("loadingMore");
    if (slot) slot.insertAdjacentHTML("beforebegin", html);
    else els.grid.insertAdjacentHTML("beforeend", html);
    state.visible = end;
    updateLoadingMore(end < total);
    syncObserver(end < total);
  }

  /* ---------- url params ---------- */

  var VALID_SORTS = ["stars", "relevance", "updated", "name"];

  function readUrl() {
    var sp = new URLSearchParams(location.search);
    if (sp.get("lang") === "en") state.lang = "en";
    if (sp.get("lang") === "zh") state.lang = "zh";
    if (sp.get("q")) state.q = sp.get("q");
    if (sp.get("cat")) state.cat = sp.get("cat");
    var s = sp.get("sort");
    if (VALID_SORTS.indexOf(s) !== -1) state.sort = s;
  }

  function writeUrl() {
    var sp = new URLSearchParams();
    if (state.q) sp.set("q", state.q);
    if (state.cat !== "all") sp.set("cat", state.cat);
    if (state.sort !== "stars") sp.set("sort", state.sort);
    if (state.lang !== "zh") sp.set("lang", state.lang);
    var qs = sp.toString();
    history.replaceState(null, "", qs ? "?" + qs : location.pathname);
  }

  /* ---------- events ---------- */

  var debounceTimer = null;
  els.chips.addEventListener("scroll", updateChipsFade, { passive: true });
  window.addEventListener("resize", updateChipsFade);
  els.searchInput.addEventListener("input", function () {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(function () {
      state.q = els.searchInput.value;
      state.visible = PAGE_SIZE;
      writeUrl();
      apply();
    }, 120);
  });

  els.sortSelect.addEventListener("change", function () {
    state.sort = els.sortSelect.value;
    state.visible = PAGE_SIZE;
    writeUrl();
    apply();
  });

  $("clearBtn").addEventListener("click", function () {
    state.q = "";
    els.searchInput.value = "";
    state.cat = "all";
    state.visible = PAGE_SIZE;
    renderChips();
    writeUrl();
    apply();
    els.searchInput.focus();
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "/" && document.activeElement !== els.searchInput) {
      e.preventDefault();
      els.searchInput.focus();
    }
  });

  $("langToggle").addEventListener("click", function () {
    state.lang = state.lang === "zh" ? "en" : "zh";
    localStorage.setItem("dsh-lang", state.lang);
    applyI18n();
    renderChips();
    apply();
    writeUrl();
  });

  $("themeToggle").addEventListener("click", function () {
    state.theme = state.theme === "dark" ? "light" : "dark";
    localStorage.setItem("dsh-theme", state.theme);
    document.documentElement.setAttribute("data-theme", state.theme);
  });

  /* ---------- market index copy button ---------- */

  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text);
    }
    return new Promise(function (resolve, reject) {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      var ok = false;
      try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
      document.body.removeChild(ta);
      if (ok) resolve(); else reject(new Error("copy failed"));
    });
  }

  $("copyUrlBtn").addEventListener("click", function () {
    var btn = this;
    var L = t();
    var text = $("marketUrl").textContent.trim();
    copyText(text).then(function () {
      btn.textContent = L.marketCopied;
      btn.classList.add("copied");
      setTimeout(function () {
        btn.textContent = t().marketCopy;
        btn.classList.remove("copied");
      }, 1800);
    }).catch(function () {
      btn.textContent = L.marketCopyFail;
      setTimeout(function () { btn.textContent = t().marketCopy; }, 2400);
    });
  });

  /* ---------- boot ---------- */

  document.documentElement.setAttribute("data-theme", state.theme);
  readUrl();
  applyI18n();
  els.searchInput.value = state.q;
  els.sortSelect.value = state.sort;
  renderSkeletons();
  loadData().catch(function (err) {
    console.error(err);
    renderError();
  });
})();
