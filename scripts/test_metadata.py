#!/usr/bin/env python3
"""Offline unit tests for B5 (full_name dedupe) and B6 (metadata refresh).

Run: python3 scripts/test_metadata.py
Never touches the network — _fetch_one / core_remaining are monkeypatched.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import refresh_metadata as rm  # noqa: E402
from fetch_plugins import dedupe_by_full_name  # noqa: E402


def test_dedupe():
    a_old = {"id": 100, "full_name": "Owner/Repo", "stargazers_count": 999}
    b_new = {"id": 200, "full_name": "owner/repo", "stargazers_count": 5}
    kept, removed = dedupe_by_full_name([a_old, b_new])
    assert removed == 1 and len(kept) == 1 and kept[0]["id"] == 200, kept

    a2 = {"id": 300, "full_name": "a/b", "stargazers_count": 10}
    b2 = {"id": 300, "full_name": "a/b", "stargazers_count": 50}
    kept2, rem2 = dedupe_by_full_name([a2, b2])
    assert rem2 == 1 and kept2[0]["stargazers_count"] == 50

    kept3, rem3 = dedupe_by_full_name([{"id": 1}, {"id": 2}])
    assert rem3 == 0 and len(kept3) == 2
    print("PASS: dedupe_by_full_name keeps largest repo id (case-insensitive), falls back cleanly")


def with_mocks(fetch_fn, remaining=10000):
    orig_f, orig_r = rm._fetch_one, rm.core_remaining
    rm._fetch_one = fetch_fn
    rm.core_remaining = lambda tok: remaining
    return orig_f, orig_r


def restore_mocks(m):
    rm._fetch_one, rm.core_remaining = m


def test_404_two_confirm():
    now = 1767250000
    r_first = {"id": 1, "full_name": "gone/first", "stargazers_count": 10}
    r_second = {"id": 2, "full_name": "gone/second", "stargazers_count": 10, "_404_count": 1, "_verified_at": now - 7200}
    r_ok = {"id": 3, "full_name": "ok/repo", "stargazers_count": 5}

    def fake_fetch(full_name, tok):
        if full_name.startswith("gone/"):
            return ("404", full_name, None, {})
        return ("ok", full_name, {"stargazers_count": 77, "archived": True,
                                  "pushed_at": "2026-12-24T00:00:00Z",
                                  "full_name": "ok/renamed", "html_url": "https://github.com/ok/renamed",
                                  "name": "renamed"}, {})

    m = with_mocks(fake_fetch)
    try:
        removed, st = rm.refresh_repos([r_first, r_second, r_ok], token="t", budget=100, min_skip_age=0, now=now, log=lambda *_: None)
        assert removed == [r_second], ("only twice-confirmed 404 removed", removed)
        assert r_first["_404_count"] == 1 and r_first["_verified_at"] == now, r_first
        assert st["removed_404"] == 1 and st["missing_first"] == 2 and st["ok"] == 1, st
        assert r_ok["stargazers_count"] == 77 and r_ok["archived"] is True and r_ok["full_name"] == "ok/renamed", r_ok
        assert r_ok["html_url"] == "https://github.com/ok/renamed" and r_ok["_verified_at"] == now

        # Next run with min_skip_age=3600 skips fresh _verified_at rows
        removed2, st2 = rm.refresh_repos([r_first, r_ok], token="t", budget=100, min_skip_age=3600, now=now + 60, log=lambda *_: None)
        assert st2["attempted"] == 0 and not removed2, st2

        # After skip age passes, r_first's second 404 removes it
        removed3, st3 = rm.refresh_repos([r_first], token="t", budget=100, min_skip_age=3600, now=now + 4000, log=lambda *_: None)
        assert removed3 == [r_first] and st3["removed_404"] == 1
    finally:
        restore_mocks(m)
    print("PASS: 404 requires two separate confirmations, rename fields reconcile, min_skip_age respected")


def test_budget_and_rate():
    repos = [{"id": i, "full_name": f"o{i}/r", "_verified_at": 0} for i in range(50)]
    m = with_mocks(lambda fn, tok: ("ok", fn, {"stargazers_count": 1}, {}), remaining=400)
    try:
        _, st = rm.refresh_repos(repos, token="t", budget=500, min_skip_age=0, now=10000, log=lambda *_: None)
        assert st["budget"] == 100 and st["attempted"] == 50, st

        _, st2 = rm.refresh_repos(repos, token="t", budget=500, min_skip_age=0, now=10000, log=lambda *_: None)
        assert st2["attempted"] == 50

        # remaining below 300 reserve -> effective budget 0
        rm.core_remaining = lambda tok: 250
        _, st3 = rm.refresh_repos(repos, token="t", budget=500, min_skip_age=0, now=10000, log=lambda *_: None)
        assert st3["budget"] == 0 and st3["attempted"] == 0, st3

        # missing token -> skip cleanly
        _, st4 = rm.refresh_repos(repos, token="", budget=500, log=lambda *_: None)
        assert st4["attempted"] == 0 and rm._token("") == ""
    finally:
        restore_mocks(m)

    # Rate limit in a chunk stops subsequent chunks and returns partial work cleanly
    many = [{"id": i, "full_name": f"u{i}/r", "_verified_at": 0} for i in range(600)]

    def rate_fetch(fn, tok):
        idx = int(fn.split("/")[0][1:])
        if idx >= 10:
            return ("rate", fn, 403, {"Retry-After": "30"})
        return ("ok", fn, {"stargazers_count": 42}, {})

    m2 = with_mocks(rate_fetch, remaining=5000)
    try:
        _, st5 = rm.refresh_repos(many, token="t", budget=600, workers=2, min_skip_age=0, now=20000, log=lambda *_: None)
        assert st5["rate_stopped"] is True, st5
        assert st5["attempted"] == 600 and st5["ok"] <= 10, st5
    finally:
        restore_mocks(m2)
    print("PASS: budget capped to core_remaining-300 (floor 0), rate-limit stops batch cleanly")


def test_mark_search_verified():
    repo = {"full_name": "a/b", "stargazers_count": 1, "_404_count": 2}
    rm.mark_search_verified(repo, {"stargazers_count": 9, "archived": True, "pushed_at": "2026-12-24T01:00:00Z"}, 12345)
    assert repo["stargazers_count"] == 9 and repo["archived"] is True and repo["_404_count"] == 0 and repo["_verified_at"] == 12345
    print("PASS: mark_search_verified refreshes fields and clears 404 counter")


if __name__ == "__main__":
    test_dedupe()
    test_404_two_confirm()
    test_budget_and_rate()
    test_mark_search_verified()
    print("\nALL METADATA UNIT TESTS PASSED")
