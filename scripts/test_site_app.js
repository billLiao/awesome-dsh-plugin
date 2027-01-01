"use strict";
const fs = require("fs");
const vm = require("vm");

const APP_SRC = fs.readFileSync(require("path").join(__dirname, "..", "site", "assets", "js", "app.js"), "utf8");
const T0 = 1767225600; // epoch sec

function makeFixture() {
  const cats = [
    { slug: "cat-a", zh: "分类A", en: "Cat A", icon: "A", count: 120, desc_zh: "", desc_en: "" },
    { slug: "cat-b", zh: "分类B", en: "Cat B", icon: "B", count: 69, desc_zh: "", desc_en: "" },
    { slug: "weakly-related", zh: "弱相关", en: "Weak", icon: "W", count: 5, desc_zh: "", desc_en: "" },
  ];
  const rows = [];
  const mk = (fn, desc, stars, day, ci, topics, flags) => rows.push([fn, desc, stars, T0 + day * 86400, ci, topics || ["dsh-plugin"], flags || 0]);
  for (let i = 1; i <= 120; i++) {
    mk(`org-a/plugin-${String(i).padStart(3, "0")}`, `test plugin number ${i} ${i === 3 || i === 4 ? "uniquetermxyz" : ""}`, i, (i % 28) + 1, 0, ["dsh-plugin"], i % 10 === 0 ? 2 : 0);
  }
  for (let i = 1; i <= 60; i++) {
    mk(`org-b/plugin-${String(i).padStart(3, "0")}`, `beta plugin ${i}`, i, (i % 28) + 1, 1, ["dsh-plugin"], 0);
  }
  // Special search/sort/badge fixtures in cat-b (stars chosen to challenge relevance order):
  mk("org-c/ui", "exact repo name", 5, 10, 1, ["other"], 11);           // archived + installable + scoped
  mk("org-c/ui-panel", "repo word match", 4, 11, 1, ["other"], 0);
  mk("org-c/zzwidget", "widget tool", 3000, 12, 1, ["ui"], 0);
  mk("org-c/zzdesc", "a ui helper", 4000, 13, 1, ["other"], 0);
  mk("org-c/build-helper", "build pipeline", 50, 14, 1, ["ci-build"], 0); // has "ui" inside "build", must not match short 'ui'
  mk("org-c/rapid-api", "rapid api", 50, 14, 1, ["api"], 0);             // must not match short 'pi'
  mk("org-c/pi-connector", "connector for pi", 20, 15, 1, ["pi"], 0);    // matches short 'pi' via boundary
  mk("org-c/my-ui-tool", "thing", 5, 14, 1, ["other"], 0);
  mk("org-c/custom-link", "custom url plugin", 7, 16, 1, ["x"], 4 | 2);
  rows[rows.length - 1].push("https://example.com/custom");

  const weakRows = [];
  for (let i = 1; i <= 5; i++) {
    weakRows.push([`org-w/weak-${i}`, `weak related ${i}`, 10 - i, T0 + i * 86400, 2, ["dsh-plugin"], i === 1 ? 2 : 0]);
  }
  const meta = {
    total: 194, total_non_weak: 189, market_plugins: 4321, installable_count: 14,
    generated_at: "2026-12-24", categories: cats,
  };
  return { "data/catalog.json": { meta, rows }, "data/weakly-related.json": weakRows };
}

const SLOT_RE = /<div class="loading-more" id="loadingMore">[\s\S]*?<\/div>/;

function makeElement(id) {
  const el = {
    id, textContent: "", placeholder: "", hidden: false, value: "", children: [],
    scrollLeft: 0, scrollWidth: 500, clientWidth: 500, title: "",
    _innerHTML: "", _listeners: {}, _attrs: {}, innerHTMLSets: 0, parentNode: null,
    classList: {
      _s: new Set(),
      add(...c) { c.forEach((x) => this._s.add(x)); },
      remove(...c) { c.forEach((x) => this._s.delete(x)); },
      toggle(c, force) { if (force === undefined) { if (this._s.has(c)) this._s.delete(c); else this._s.add(c); } else if (force) this._s.add(c); else this._s.delete(c); },
    },
    addEventListener(type, fn) { (el._listeners[type] = el._listeners[type] || []).push(fn); },
    dispatch(type, ev = {}) { (el._listeners[type] || []).forEach((fn) => fn.call(el, Object.assign({ preventDefault() {} }, ev))); },
    setAttribute(k, v) { el._attrs[k] = String(v); },
    getAttribute(k) { return el._attrs[k] ?? null; },
    focus() {}, scrollTo() {},
    getBoundingClientRect() { return { left: 0, width: 100, top: 0, height: 40 }; },
    insertAdjacentHTML(pos, html) { if (pos === "beforeend") el._setHTML(el._innerHTML + html); else throw new Error("bad pos " + pos); },
    removeChild(c) { return c; },
  };
  Object.defineProperty(el, "innerHTML", { configurable: true, get() { return el._innerHTML; }, set(v) { el._setHTML(String(v)); } });
  el._setHTML = (html) => { el._innerHTML = html; el.innerHTMLSets++; };
  return el;
}

function makeGrid() {
  const g = makeElement("grid");
  g._slot = null;
  const origSet = g._setHTML;
  const insertBeforeSlotRaw = (frag) => {
    const m = g._innerHTML.match(SLOT_RE);
    if (!m) { g._innerHTML += frag; return; }
    const idx = m.index;
    g._innerHTML = g._innerHTML.slice(0, idx) + frag + g._innerHTML.slice(idx);
  };
  g._setHTML = (html) => {
    origSet(html);
    if (SLOT_RE.test(html)) {
      if (!g._slot) {
        g._slot = { id: "loadingMore", parentNode: g, insertAdjacentHTML: (pos, frag) => { if (pos !== "beforebegin") throw new Error("expected beforebegin"); insertBeforeSlotRaw(frag); } };
      }
    } else { g._slot = null; }
  };
  g.insertAdjacentHTML = (pos, html) => { if (pos !== "beforeend") throw new Error("unexpected pos " + pos); if (g._slot) insertBeforeSlotRaw(html); else g._innerHTML += html; };
  g.removeChild = (child) => { if (child === g._slot) { g._innerHTML = g._innerHTML.replace(SLOT_RE, ""); g._slot = null; } return child; };
  return g;
}

function noMark(h) { return h.replace(/<\/?mark>/g, ""); }
function cardCount(grid) { return (grid.innerHTML.match(/<a class="card"/g) || []).length; }
function activeChipCat(chips) { const m = chips.innerHTML.match(/<button class="chip active"[^>]*data-cat="([^"]+)"/); return m ? m[1] : null; }

async function bootWith(search, opts = {}) {
  const fixture = makeFixture();
  const els = {};
  ["chips", "empty", "sentinel", "resultInfo", "searchInput", "sortSelect",
    "statTotal", "statCats", "statUpdated", "heroBadge", "heroTitle", "heroSub",
    "statTotalLabel", "statCatsLabel", "statUpdatedLabel", "sortLabel", "optStars",
    "optUpdated", "optName", "optRelevance", "emptyTitle", "emptySub", "clearBtn",
    "footerDesc", "footerRepo", "footerHarness", "footerContrib", "footerMeta",
    "footerAffil", "marketBadge", "marketTitle", "marketSub", "copyUrlBtn",
    "marketSteps", "langToggle", "themeToggle", "marketUrl", "retryBtn",
    "installableToggle", "installableLabel", "installableCount",
  ].forEach((id) => { els[id] = makeElement(id); });
  els.marketSteps.children = [makeElement("s1"), makeElement("s2"), makeElement("s3")];
  els.grid = makeGrid();
  els.sortSelect.value = "stars";

  els.chips._chipNodes = [];
  Object.defineProperty(els.chips, "innerHTML", {
    configurable: true,
    get() { return els.chips._innerHTML; },
    set(v) {
      els.chips._setHTML(String(v));
      const out = [];
      const re = /<button class="(chip[^"]*)"[^>]*data-cat="([^"]+)"/g;
      let m;
      while ((m = re.exec(els.chips._innerHTML)) !== null) {
        const ce = makeElement("chip-" + m[2]);
        ce._cls = m[1];
        ce.setAttribute("data-cat", m[2]);
        out.push(ce);
      }
      els.chips._chipNodes = out;
    },
  });
  els.chips.querySelectorAll = (sel) => sel === ".chip" ? els.chips._chipNodes : [];
  els.chips.querySelector = (sel) => sel === ".chip.active" ? (els.chips.querySelectorAll(".chip").find((c) => c._cls.includes("active")) || null) : null;

  const observers = [];
  class MockIO {
    constructor(cb, opts) { this.cb = cb; this.opts = opts; this.active = false; this.target = null; observers.push(this); }
    observe(el) { this.active = true; this.target = el; }
    disconnect() { this.active = false; this.target = null; }
    unobserve() {}
  }

  const fetches = [];
  const store = {};
  const locationObj = { search: search || "", pathname: "/", href: "https://billliao.github.io/awesome-dsh-plugin/" + (search || "") };
  const sandbox = {
    console: { log: console.log, error() {}, warn() {} }, setTimeout, clearTimeout, Promise, Map, Set, URLSearchParams, RegExp,
    IntersectionObserver: MockIO, navigator: {}, location: locationObj,
    history: {
      replaceState(a, b, url) {
        const q = url.indexOf("?");
        locationObj.search = q >= 0 ? url.slice(q) : "";
        locationObj.pathname = q >= 0 ? url.slice(0, q) : url;
      },
    },
    localStorage: { getItem: (k) => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); } },
    window: { innerWidth: 1024, addEventListener() {}, matchMedia: () => ({ matches: false }) },
    document: {
      documentElement: makeElement("html"), activeElement: null,
      getElementById(id) {
        if (id === "loadingMore") return (els.grid._slot && SLOT_RE.test(els.grid.innerHTML)) ? els.grid._slot : null;
        if (!els[id]) els[id] = makeElement(id);
        return els[id];
      },
      addEventListener() {}, createElement: (tag) => makeElement("dyn-" + tag),
    },
    fetch: (url) => {
      fetches.push(url);
      if (opts.failCatalog && url === "data/catalog.json") {
        return Promise.resolve({ ok: false, status: 500, json: () => Promise.reject(new Error("500")) });
      }
      if (!(url in fixture)) return Promise.resolve({ ok: false, status: 404, json: () => Promise.reject(new Error("404 " + url)) });
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(JSON.parse(JSON.stringify(fixture[url]))) });
    },
  };
  vm.createContext(sandbox);
  vm.runInContext(APP_SRC, sandbox);
  for (let i = 0; i < 10; i++) await new Promise((r) => setImmediate(r));

  return {
    els, observers, locationObj, store, fetches, sandbox,
    activeObservers() { return observers.filter((o) => o.active); },
    fireIntersect() {
      const act = observers.filter((o) => o.active);
      act.forEach((o) => o.cb([{ isIntersecting: true }], o));
      return act.length;
    },
    clickChip(cat) {
      const c = els.chips.querySelectorAll(".chip").find((x) => x.getAttribute("data-cat") === cat);
      if (!c) throw new Error("chip not found: " + cat);
      c.dispatch("click");
    },
    async flush() { for (let i = 0; i < 12; i++) await new Promise((r) => setImmediate(r)); },
    async typeSearch(text) {
      els.searchInput.value = text;
      els.searchInput.dispatch("input");
      await new Promise((r) => setTimeout(r, 160));
    },
  };
}

function assert(cond, msg) {
  if (!cond) { console.error("FAIL:", msg); process.exitCode = 1; throw new Error(msg); }
  console.log("PASS:", msg);
}

(async () => {
  // 1. Default boot + single catalog fetch + lazy weak shard + append-only infinite scroll
  {
    const t = await bootWith("");
    assert(cardCount(t.els.grid) === 48, "default boot renders 48 cards");
    assert(t.els.resultInfo.innerHTML.includes("189"), "default excludes weakly-related (189 non-weak)");
    assert(t.els.heroBadge.textContent === "社区目录 · 每日两次自动同步", "zh heroBadge = 每日两次自动同步");
    assert(t.els.footerMeta.textContent === "数据每日两次自动同步 · CC0 1.0", "zh footerMeta = 每日两次自动同步");
    assert(t.activeObservers().length === 1 && t.activeObservers()[0].target === t.els.sentinel, "single active observer on sentinel");

    assert(t.fetches.length === 1 && t.fetches[0] === "data/catalog.json", "first screen fetches ONLY data/catalog.json (1 request): " + JSON.stringify(t.fetches));
    assert(t.els.resultInfo.innerHTML.includes("<b>189</b>"), "resultInfo formatted count");
    assert(t.els.marketSub.textContent.includes("4,321"), "marketSub includes market_plugins count from meta");
    assert(t.els.installableCount.textContent === "14", "installableCount badge shows meta.installable_count");

    const cardPrefix = t.els.grid.innerHTML.replace(SLOT_RE, "");
    const setsBefore = t.els.grid.innerHTMLSets;
    t.fireIntersect();
    assert(t.els.grid.innerHTMLSets === setsBefore, "loadMore appends without rebuilding innerHTML");
    assert(cardCount(t.els.grid) === 96, "1st intersect -> 96 cards");
    assert(t.els.grid.innerHTML.startsWith(cardPrefix), "existing 48 cards HTML untouched after append");

    t.fireIntersect();
    t.fireIntersect();
    assert(cardCount(t.els.grid) === 189, "3 intersects -> all 189 cards rendered");
    assert(t.els.grid._slot === null && !SLOT_RE.test(t.els.grid.innerHTML), "loadingMore removed at end");
    assert(t.activeObservers().length === 0, "observer disconnected at end of list");
    t.fireIntersect();
    assert(cardCount(t.els.grid) === 189, "extra intersection after end is a no-op");

    t.els.langToggle.dispatch("click");
    assert(t.els.heroBadge.textContent === "Community Directory · Synced twice daily", "en heroBadge = Synced twice daily");
    assert(t.locationObj.search === "?lang=en", "lang=en reflected in URL");
  }

  // 2. Stale observer regression + weak lazy load on chip click
  {
    const t = await bootWith("");
    const savedObs = t.observers[0];
    t.clickChip("cat-a");
    assert(activeChipCat(t.els.chips) === "cat-a", "chip click activates cat-a");
    assert(cardCount(t.els.grid) === 48 && t.activeObservers().length === 1, "switching to 120-item chip keeps observer active");
    await t.typeSearch("uniquetermxyz");
    assert(cardCount(t.els.grid) === 2, "narrow search yields 2 cards");
    assert(t.activeObservers().length === 0 && savedObs.active === false, "observer disconnected when results <= PAGE_SIZE");
    const setsBefore = t.els.grid.innerHTMLSets;
    savedObs.cb([{ isIntersecting: true }], savedObs);
    assert(t.els.grid.innerHTMLSets === setsBefore && cardCount(t.els.grid) === 2, "late callback after narrowing is harmless");

    t.els.clearBtn.dispatch("click");
    t.clickChip("weakly-related");
    await t.flush();
    assert(t.fetches.filter((u) => u === "data/weakly-related.json").length === 1, "weak shard fetched once on first weak chip click");
    assert(activeChipCat(t.els.chips) === "weakly-related" && cardCount(t.els.grid) === 5, "weak chip shows 5 weak items after lazy load");
    t.clickChip("all");
    t.clickChip("weakly-related");
    await t.flush();
    assert(t.fetches.filter((u) => u === "data/weakly-related.json").length === 1, "weak shard cached — not refetched");

    const t2 = await bootWith("?cat=weakly-related");
    await t2.flush();
    assert(t2.fetches.includes("data/weakly-related.json") && activeChipCat(t2.els.chips) === "weakly-related" && cardCount(t2.els.grid) === 5,
      "initial ?cat=weakly-related triggers lazy load and selects chip");
  }

  // 3. URL read/write & error state with retry
  {
    const t = await bootWith("?cat=cat-a&sort=updated");
    assert(activeChipCat(t.els.chips) === "cat-a" && t.els.sortSelect.value === "updated", "?cat & ?sort restored on boot");
    assert(t.els.grid.innerHTML.includes("plugin-027") && t.els.grid.innerHTML.indexOf("plugin-027") < t.els.grid.innerHTML.indexOf("plugin-026"), "updated sort applied on boot");

    const bad = await bootWith("?cat=bogus-cat&sort=bogus-sort&installable=bogus");
    assert(activeChipCat(bad.els.chips) === "all" && bad.els.sortSelect.value === "stars", "bogus cat/sort reset");
    assert(!bad.locationObj.search.includes("bogus") && !bad.locationObj.search.includes("installable"), "bogus params cleaned from URL");

    const err = await bootWith("", { failCatalog: true });
    assert(err.els.grid.innerHTML.includes("load-error") && err.els.grid.innerHTML.includes('id="retryBtn"'), "catalog fetch failure renders error card with retry button");
  }

  // 4. Short-token word boundary + name weights + relevance order
  {
    const t = await bootWith("?sort=relevance");
    await t.typeSearch("ui");
    const h = noMark(t.els.grid.innerHTML);
    assert(cardCount(t.els.grid) === 5 && !h.includes("build-helper"), "short 'ui' matches 5 word-boundary items, not build-helper");
    const order = ["org-c/</span>ui</span>", "org-c/</span>ui-panel</span>", "org-c/</span>zzwidget</span>", "org-c/</span>zzdesc</span>"].map((s) => h.indexOf(s));
    assert(order.every((p) => p >= 0) && order[0] < order[1] && order[1] < order[2] && order[2] < order[3],
      "relevance weights: exact repo > repo word > topic > desc (got " + order.join(",") + ")");

    const p = await bootWith("?sort=relevance");
    await p.typeSearch("pi");
    assert(cardCount(p.els.grid) === 1 && p.els.grid.innerHTML.includes("pi-connector") && !p.els.grid.innerHTML.includes("rapid-api"),
      "short 'pi' matches pi-connector only (not plugin-* or rapid-api)");
  }

  // 5. Selected sort always primary; relevance only tiebreak; _score never stored
  {
    assert(!/\.score\s*=[^=]/.test(APP_SRC), "app.js never writes .score onto plugin objects");
    const s = await bootWith("?sort=stars");
    await s.typeSearch("ui");
    const h = noMark(s.els.grid.innerHTML);
    const idx = ["org-c/</span>zzdesc</span>", "org-c/</span>zzwidget</span>", "org-c/</span>ui</span>", "org-c/</span>my-ui-tool</span>", "org-c/</span>ui-panel</span>"].map((x) => h.indexOf(x));
    assert(idx.every((v) => v >= 0) && idx[0] < idx[1] && idx[1] < idx[2] && idx[2] < idx[3] && idx[3] < idx[4],
      "sort=stars primary (4000,3000 first), relevance only tiebreaks equal stars 5 (60 before 40)");

    const n = await bootWith("?sort=name");
    await n.typeSearch("ui");
    const nh = noMark(n.els.grid.innerHTML);
    assert(nh.indexOf("org-c/</span>my-ui-tool</span>") >= 0 && nh.indexOf("org-c/</span>my-ui-tool</span>") < nh.indexOf("org-c/</span>ui</span>"), "sort=name primary over relevance");

    const a = await bootWith("?sort=updated");
    await a.typeSearch("ui");
    const ah = noMark(a.els.grid.innerHTML);
    const ui = ["org-c/</span>my-ui-tool</span>", "org-c/</span>zzdesc</span>", "org-c/</span>zzwidget</span>", "org-c/</span>ui-panel</span>", "org-c/</span>ui</span>"].map((x) => ah.indexOf(x));
    assert(ui.every((v) => v >= 0) && ui[0] < ui[1] && ui[1] < ui[2] && ui[2] < ui[3] && ui[3] < ui[4],
      "sort=updated primary by timestamp desc (got " + ui.join(",") + ")");
  }

  // 6. Badges (installable + archived) + zh/en labels + custom url + no <button> inside <a>
  {
    const t = await bootWith("");
    await t.typeSearch("org-c/ui");
    const h = t.els.grid.innerHTML;
    assert(cardCount(t.els.grid) === 2 && h.includes("tag-arch") && h.includes("tag-mkt") && h.includes("已归档") && h.includes("DSH 可装"),
      "badges render zh labels (已归档 / DSH 可装)");
    const cards = h.split('<a class="card"').slice(1).map((c) => c.slice(0, c.indexOf("</a>")));
    assert(cards.length === 2 && cards.every((c) => !c.includes("<button")), "no <button> nested inside <a class=card>");
    const archCard = cards.find((c) => c.includes('</span>ui</span>'));
    assert(archCard && archCard.includes("tag-arch") && archCard.includes("tag-mkt"), "org-c/ui card has both badges");

    t.els.langToggle.dispatch("click");
    assert(t.els.grid.innerHTML.includes("Archived") && t.els.grid.innerHTML.includes("DSH ready"), "badges switch to en labels on language toggle");

    await t.typeSearch("custom-link");
    assert(t.els.grid.innerHTML.includes('href="https://example.com/custom"'), "custom url flag 4 decodes custom URL");
  }

  {
    const t = await bootWith("?q=%40Org-C%2Fui&installable=1");
    assert(cardCount(t.els.grid) === 1 && t.els.grid.innerHTML.includes("github.com/org-c/ui\""),
      "scoped package query finds its verified repository");
    await t.typeSearch("@org-a/plugin-010");
    assert(cardCount(t.els.grid) === 0, "unscoped package has no implied scoped alias");
  }

  // 7. installable filter + URL sync + clear reset
  {
    const t = await bootWith("?cat=cat-a&installable=1");
    assert(t.els.installableToggle.getAttribute("aria-pressed") === "true" && cardCount(t.els.grid) === 12,
      "?installable=1 restores installable-only filter (12 of 120 cat-a items)");
    assert(t.els.installableLabel.textContent === "仅 DSH 可装", "installable label set via i18n");

    t.els.installableToggle.dispatch("click");
    assert(t.els.installableToggle.getAttribute("aria-pressed") === "false" && cardCount(t.els.grid) === 48 && !t.locationObj.search.includes("installable=1"),
      "toggling off removes filter and installable=1 from URL");

    t.els.installableToggle.dispatch("click");
    assert(t.els.installableToggle.getAttribute("aria-pressed") === "true" && t.locationObj.search.includes("installable=1"), "toggling on writes installable=1 to URL");

    t.els.clearBtn.dispatch("click");
    assert(t.els.installableToggle.getAttribute("aria-pressed") === "false" && !t.locationObj.search.includes("installable") && !t.locationObj.search.includes("cat="), "clearBtn resets installable + cat");
  }

  console.log("\nALL TESTS PASSED");
})().catch((e) => { console.error("SUITE ERROR:", e); process.exit(1); });
