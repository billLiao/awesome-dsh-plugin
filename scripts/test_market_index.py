"""Offline market-index regression tests. Run python3 scripts/test_market_index.py."""
import unittest
from unittest.mock import patch

import build_market_index as market

ENTRY = {"full_name": "Acme/dsh-demo", "updated_at": "2026-01-01"}
NAME = "@acme/dsh-demo"
PACK = market.REGISTRY + "/@acme%2fdsh-demo"
ROOT = "https://raw.githubusercontent.com/Acme/dsh-demo/HEAD/package.json"


def manifest(**changes):
    return dict({"name": NAME, "repository": "github:acme/dsh-demo",
                 "dsh": {"bundle": {"patch": "./patch.yml"}}}, **changes)


def pack(**changes):
    return {"name": NAME, "dist-tags": {"latest": "1.2.0"},
            "time": {"1.2.0": "2026-01-01T00:00:00Z", "1.0.0": "2025-12-01T00:00:00Z"},
            "versions": {"1.2.0": manifest(**changes), "1.0.0": manifest(repository="unrelated/repo")}}


class ScopedIndex(unittest.TestCase):
    def setUp(self):
        self.urls = []
        self.responses = {PACK: (pack(), None), ROOT: (manifest(), None)}
        fetch = patch.object(market, "fetch_json", side_effect=self.fetch)
        fetch.start()
        self.addCleanup(fetch.stop)

    def fetch(self, url, **kwargs):
        self.urls.append(url)
        return self.responses[url]

    def resolve(self, record, cap=1):
        cache = {ENTRY["full_name"]: record}
        market.resolve_scoped([ENTRY], cache, workers=1, cap=cap)
        return cache[ENTRY["full_name"]]

    def miss(self, reason="repo-mismatch"):
        return {"repo_updated": ENTRY["updated_at"], "pkg": None, "why": reason}

    def test_migrates_cached_collision_and_rechecks_on_refresh(self):
        with patch.object(market, "PMV_OK", True):
            record = self.resolve(self.miss())
        self.assertEqual(self.urls, [PACK, ROOT])
        self.assertEqual(record["pkg"]["name"], NAME)
        self.assertEqual([c[0] for c in record["pkg"]["_candidates"]], ["1.2.0"])
        self.responses[ROOT] = (manifest(name="@other/dsh-demo"), None)
        self.assertIsNone(market.finish_repo(ENTRY, record)["pkg"])

    def test_preserves_successes_and_skips_ineligible_or_disabled_probes(self):
        existing = dict(self.miss(""), pkg={"name": "dsh-demo", "version": "2.0.0"})
        self.assertEqual(self.resolve(existing), existing)
        self.assertIsNone(self.resolve(self.miss("http 503"))["pkg"])
        self.assertIsNone(self.resolve(self.miss(), cap=0)["pkg"])
        self.assertEqual(self.urls, [])

    def test_both_directions_required(self):
        for change in (dict(repository="acme/unrelated"), dict(name="dsh-demo"),
                       dict(private=True), dict(deprecated="obsolete"), dict(dsh={})):
            self.responses[PACK] = (pack(**change), None)
            self.assertIsNone(self.resolve(self.miss())["pkg"], change)
        self.responses[PACK] = (pack(), None)
        for response in ((None, "404"), (manifest(private=True), None),
                         (manifest(name="dsh-demo"), None)):
            self.responses[ROOT] = response
            self.assertIsNone(self.resolve(self.miss("404"))["pkg"])

    def test_bad_row_does_not_abort_the_batch(self):
        other = {"full_name": "Acme/broken", "updated_at": ENTRY["updated_at"]}
        cache = {e["full_name"]: self.miss() for e in [other, ENTRY]}
        # A broken response for one candidate must not discard its siblings.
        market.resolve_scoped([other, ENTRY], cache, workers=1, cap=2)
        self.assertEqual(cache[ENTRY["full_name"]]["pkg"]["name"], NAME)
        self.assertIsNone(cache[other["full_name"]]["pkg"])

    def test_remembers_absence_but_retries_transient_failure(self):
        self.responses[PACK] = (None, "http 503")
        first = self.resolve(self.miss("404"))
        self.responses[PACK] = (None, "404")
        self.resolve(self.resolve(first))
        self.assertEqual(self.urls, [PACK, PACK])


if __name__ == "__main__":
    unittest.main()
