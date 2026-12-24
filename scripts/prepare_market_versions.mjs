#!/usr/bin/env node
/* prepare_market_versions.mjs — batch-build multi-version `versions` lists for
 * our DSH plugin market index, replicating the official generator's readNpm
 * rules (deepseek-ai/deepseek-harness apps/plugin-market-generator):
 *   - skip deprecated (non-empty string), private === true, non-bundle, or missing time
 *   - compute dshRange (engines.dsh -> @deepseek-ai/dsh* peers conjunction) via semver
 *   - emit {version, publishTimestamp (sec), source: {type: "npm"}, engines?: {dsh}}
 *     (no `registry` on public npm, matching official recordRegistry=false default,
 *      so clients use their own configured npm registry / mirror)
 *   - validate every plugin's versions with official parseMarketIndex, pruning only
 *     offending version entries on error; sorted by semver.rcompare descending.
 *
 * Usage: node prepare_market_versions.mjs <input.json> <output.json>
 * Input:  [{ key, name, candidates: [[version, tsOrNull, privBool, depBool, bundleBool, enginesDshOrNull, peersObjOrNull], ...] }]
 * Output: { [key]: { versions: [...], highest: "<version>" | null } }
 */
import { readFileSync, writeFileSync } from "node:fs";
import semver from "semver";
import { parseMarketIndex } from "@deepseek-ai/dsh-plugin-market-index";

const DSH_PEER = /^@deepseek-ai\/dsh(?:-|$)/u;
const CURRENT_DSH = new Set(["workspace:*", "workspace:^", "workspace:~"]);
const MAX_RANGE_ALTERNATIVES = 256;
const VALIDATION_URL = "https://index.invalid/index.json";
const MARKET_ERR_PATH = /^\$\.plugins\[0\]\.versions\[(\d+)\]/;

function isObj(v) { return typeof v === "object" && v !== null && !Array.isArray(v); }

const valid = (range) => range !== "" && !range.startsWith("workspace:") && semver.validRange(range) !== null;

/* Exact port of official dshRange from `engines.dsh` (or null) and peer object (or null). */
function dshRangeFromFields(ed, peers) {
  const ranges = typeof ed === "string" ? [ed]
    : (isObj(peers) ? Object.entries(peers).flatMap(([name, range]) =>
        DSH_PEER.test(name) && typeof range === "string" && !CURRENT_DSH.has(range) ? [range] : []) : []);
  const used = [...new Set(ranges.map((r) => r.trim()))].filter((r) => r !== "*");
  if (used.length === 0) return undefined;
  let combinations = [[]];
  for (const range of used) {
    if (!valid(range)) return new Error(`invalid DSH range: ${range}`);
    const alternatives = new semver.Range(range, { includePrerelease: true }).set
      .map((set) => set.map((c) => c.value).filter(Boolean));
    if (combinations.length * alternatives.length > MAX_RANGE_ALTERNATIVES) {
      return new Error(`DSH ranges exceed ${MAX_RANGE_ALTERNATIVES} alternatives`);
    }
    combinations = combinations
      .flatMap((prefix) => alternatives.map((alt) => [...new Set([...prefix, ...alt])]))
      .filter((combo) => semver.minVersion(new semver.Range(combo.join(" ") || "*", { includePrerelease: true })) !== null);
  }
  if (combinations.length === 0) return new Error("no DSH version satisfies ranges");
  const written = [...new Set(combinations.map((c) => c.join(" ") || "*"))];
  if (written.includes("*")) return undefined;
  return used.length === 1 ? used[0] : written.join(" || ");
}

function validateVersions(name, versions) {
  let list = versions;
  for (let attempt = 0; attempt < 50 && list.length > 0; attempt++) {
    try {
      const parsed = parseMarketIndex({ format: 1, title: "check", plugins: [{ name, versions: list }] }, VALIDATION_URL);
      const out = parsed.plugins[0].versions;
      // Strip back any extra fields the parser normalizes (keep only known keys).
      return out.map((v) => {
        const item = { version: v.version, publishTimestamp: v.publishTimestamp, source: { type: "npm" } };
        if (v.engines && typeof v.engines.dsh === "string") item.engines = { dsh: v.engines.dsh };
        return item;
      });
    } catch (err) {
      const msg = String((err && (err.reason || err.message)) || err);
      const m = MARKET_ERR_PATH.exec(String((err && err.path) || ""));
      if (m) {
        const idx = Number(m[1]);
        if (idx >= 0 && idx < list.length) {
          list = list.slice(0, idx).concat(list.slice(idx + 1));
          continue;
        }
      }
      // Path may be plugin-level or unknown shape: fall back to binary/pruning per version once.
      if (msg && !MARKET_ERR_PATH.test(msg)) {
        const kept = list.filter((v) => {
          try {
            parseMarketIndex({ format: 1, title: "check", plugins: [{ name, versions: [v] }] }, VALIDATION_URL);
            return true;
          } catch (_e) { return false; }
        });
        if (kept.length < list.length) { list = kept; continue; }
      }
      return [];
    }
  }
  return list;
}

function main() {
  const inPath = process.argv[2], outPath = process.argv[3];
  const jobs = JSON.parse(readFileSync(inPath, "utf8"));
  const result = {};
  let totalVersions = 0, multiCount = 0, keptPlugins = 0;
  for (const job of jobs) {
    const cands = Array.isArray(job.candidates) ? job.candidates : [];
    const list = [];
    for (const c of cands) {
      const [version, ts, priv, dep, bundle, ed, peers] = c;
      if (typeof version !== "string" || semver.valid(version) !== version) continue;
      if (priv || dep || !bundle || typeof ts !== "number") continue;
      if (!Number.isInteger(ts) || ts < 0 || ts >= 1e11) continue;
      const range = dshRangeFromFields(ed, peers);
      if (range instanceof Error) continue;
      const item = { version, publishTimestamp: ts, source: { type: "npm" } };
      if (typeof range === "string") item.engines = { dsh: range };
      list.push(item);
    }
    list.sort((a, b) => semver.rcompare(a.version, b.version));
    const clean = list.length ? validateVersions(job.name, list) : [];
    clean.sort((a, b) => semver.rcompare(a.version, b.version));
    result[job.key] = { versions: clean, highest: clean.length ? clean[0].version : null };
    totalVersions += clean.length;
    if (clean.length >= 2) multiCount++;
    if (clean.length > 0) keptPlugins++;
  }
  writeFileSync(outPath, JSON.stringify(result));
  console.error(`versions prepared: ${keptPlugins}/${jobs.length} plugins, ${totalVersions} versions, ${multiCount} with >=2 versions`);
}

main();
