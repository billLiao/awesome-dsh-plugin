#!/usr/bin/env node
// validate_market_index.mjs — validate a DSH plugin market index (format 1)
// with the official validator package @deepseek-ai/dsh-plugin-market-index.
//
// Usage: node scripts/validate_market_index.mjs <index.json> [indexUrl]
//   indexUrl defaults to the published URL of our index (relative icons resolve
//   against it). Install the validator first:
//     npm install --no-save --no-package-lock @deepseek-ai/dsh-plugin-market-index@0.2.1-alpha.4
//
// Prints one JSON line on stdout. Exit codes: 0 valid, 1 invalid, 2 usage,
// 3 validator package not installed / not importable.
import { readFileSync, statSync } from "node:fs";

const DEFAULT_URL = "https://billliao.github.io/awesome-dsh-plugin/index.json";

function emit(obj) {
  console.log(JSON.stringify(obj));
}

const file = process.argv[2];
if (!file) {
  console.error("usage: node scripts/validate_market_index.mjs <index.json> [indexUrl]");
  process.exit(2);
}
const indexUrl = process.argv[3] || DEFAULT_URL;

let parseMarketIndex;
try {
  ({ parseMarketIndex } = await import("@deepseek-ai/dsh-plugin-market-index"));
} catch (err) {
  emit({ ok: false, validator: false, error: { path: "$", reason: "validator not installed: " + err.message } });
  process.exit(3);
}

let raw;
try {
  raw = JSON.parse(readFileSync(file, "utf8"));
} catch (err) {
  emit({ ok: false, validator: true, error: { path: "$", reason: "invalid JSON: " + err.message } });
  process.exit(1);
}

try {
  const idx = parseMarketIndex(raw, indexUrl);
  emit({
    ok: true,
    validator: true,
    plugins: idx.plugins.length,
    categories: Object.keys(idx.metadata.categories).length,
    sortKeys: Object.keys(idx.metadata.sortKeys),
    bytes: statSync(file).size,
    url: indexUrl,
  });
  process.exit(0);
} catch (err) {
  emit({
    ok: false,
    validator: true,
    error: { path: err.path ?? "$", reason: err.reason ?? String(err) },
  });
  process.exit(1);
}
