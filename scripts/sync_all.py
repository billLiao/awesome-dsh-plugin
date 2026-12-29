#!/usr/bin/env python3
"""sync_all.py — awesome-dsh-plugin 一键同步编排。

fetch → 分类生成 → git 提交 → 推送（ghfast 镜像重试阶梯）→ 核对远端 head
→ 核对 Pages 部署 → 飞书通知 → 末行/文件输出 JSON 摘要。

用法（通常经 scripts/sync-plugins.sh 调用）：
  python3 scripts/sync_all.py --push --verify --notify
  python3 scripts/sync_all.py                     # 只抓取+生成，不提交不推送
  python3 scripts/sync_all.py --token <TOKEN> …   # 显式 token（否则从 env 文件取）

退出码：0 成功（含无变更）、1 失败。
摘要：/tmp/dsh_sync_summary.json；日志：/tmp/dsh_sync_run.log。
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone, timedelta

REPO_DIR = "/root/.nanobot/workspace/awesome-dsh-plugin"
SLUG = "billLiao/awesome-dsh-plugin"
MIRROR_HOST = "ghfast.top"
# 主镜像 DNS 挂掉（2026-12-16 ghfast.top 解析 NXDOMAIN）时按序切换的备用镜像
MIRROR_FALLBACK_HOSTS = ["gh-proxy.com", "ghfast.xyz", "ghproxy.net"]
MIRROR_HOSTS = [MIRROR_HOST] + MIRROR_FALLBACK_HOSTS
MIRROR_PREFIX = "https://" + MIRROR_HOST
ENV_FILE = "/root/.config/env/github.sh"
NOTIFY = "/root/.nanobot/workspace/skills/pig-price-cards/notify_dual.py"
SUMMARY = "/tmp/dsh_sync_summary.json"
RUNLOG = "/tmp/dsh_sync_run.log"
TZ = timezone(timedelta(hours=8))

TOKEN = ""
LOG_LINES = []


def log(msg):
    line = f"[{datetime.now(TZ).strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    LOG_LINES.append(msg)


CHILD_AS_LIMIT = 1000 * 1024 * 1024  # 1000 MB virtual memory cap per child


def _limit_child_memory():
    """preexec_fn: keep runaway child scripts from thrashing the 2G host."""
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (CHILD_AS_LIMIT, CHILD_AS_LIMIT))
    except Exception:
        pass


def run(cmd, timeout=600, cwd=REPO_DIR):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                           timeout=timeout, shell=isinstance(cmd, str),
                           preexec_fn=_limit_child_memory)
        return r.returncode, (r.stdout or "") + "\n" + (r.stderr or "")
    except subprocess.TimeoutExpired:
        return 124, "TIMEOUT"
    except Exception as e:
        return 125, f"EXEC ERROR: {e}"


def get_token(explicit=""):
    if explicit:
        return explicit
    if os.environ.get("GITHUB_TOKEN"):
        return os.environ["GITHUB_TOKEN"]
    rc, out = run(["bash", "-lc", f"source {ENV_FILE} >/dev/null 2>&1; printf %s \"$GITHUB_TOKEN\""], timeout=30)
    return out.strip() if rc == 0 else ""


def api(path, method="GET", data=None, timeout=30):
    url = f"https://api.github.com{path}"
    cmd = ["curl", "-s", "--max-time", str(timeout),
           "-H", f"Authorization: Bearer {TOKEN}",
           "-H", "Accept: application/vnd.github+json"]
    if method != "GET":
        cmd += ["-X", method]
    if data is not None:
        cmd += ["-H", "Content-Type: application/json", "-d", json.dumps(data)]
    cmd.append(url)
    rc, out = run(cmd, timeout=timeout + 5, cwd="/tmp")
    try:
        return json.loads(out)
    except Exception:
        return None


def git(*args, timeout=180, extra=None):
    cmd = ["git"]
    if extra:
        cmd += extra
    cmd += list(args)
    return run(cmd, timeout=timeout)


def head_local():
    rc, out = git("rev-parse", "HEAD", timeout=30)
    return out.strip().splitlines()[-1] if rc == 0 else ""


def head_remote(retries=2):
    for _ in range(retries):
        d = api(f"/repos/{SLUG}/commits/main")
        if d and d.get("sha"):
            return d["sha"]
        time.sleep(3)
    return ""


# ------------------------------------------------------------------ steps

def step_fetch():
    log("抓取 dsh-plugin 仓库 …")
    rc, out = run([sys.executable or "python3", "-u", "scripts/fetch_plugins.py",
                   "--workers", "6", "--max-refresh-seconds", "240"], timeout=1500)
    m = re.search(r"Fetched: (\d+) repos from API", out)
    fetched = int(m.group(1)) if m else -1
    total = -1
    m2 = re.search(r"Total in persistent store: (\d+)", out)
    if m2:
        total = int(m2.group(1))
    if rc != 0 or fetched <= 0:
        raise RuntimeError(f"抓取失败 rc={rc} fetched={fetched}: {out.strip()[-400:]}")
    log(f"抓取 OK：{fetched} 条，持久库 {total} 条")
    return {"fetched": fetched, "store": total}


def step_generate_catalog():
    """分类并生成 data/plugins.json + README + categories/*.md（市场索引读取它）。"""
    log("分类 + 生成仓库目录文件 …")
    for script in ("scripts/categorize_and_generate.py", "scripts/generate_project.py"):
        rc, out = run([sys.executable or "python3", "-u", script], timeout=600)
        if rc != 0:
            raise RuntimeError(f"{script} 失败 rc={rc}: {out.strip()[-400:]}")
    log("仓库目录文件生成 OK")
    return {}


def step_generate_site():
    """生成站点 catalog.json / SEO 页（需在本轮 market 之后跑，installable 角标才新鲜）。"""
    log("生成站点数据与静态页 …")
    rc, out = run([sys.executable or "python3", "-u", "scripts/generate_site.py"], timeout=600)
    if rc != 0:
        raise RuntimeError(f"scripts/generate_site.py 失败 rc={rc}: {out.strip()[-400:]}")
    display = cats = weak = -1
    for line in out.splitlines():
        m = re.search(r"site data written: (\d+) plugins across (\d+) categories", line)
        if m:
            display, cats = int(m.group(1)), int(m.group(2))
    log(f"站点生成 OK：展示 {display} 条 / {cats} 分类")
    return {"display": display, "categories": cats, "weak": weak}


def step_generate():
    step_generate_catalog()
    return step_generate_site()


def step_market():
    """重建 site/index.json（DSH 插件市场索引源）。非致命：失败只记进摘要，不阻断同步。"""
    log("构建 DSH 插件市场索引 …")
    try:
        rc, out = run([sys.executable or "python3", "-u", "scripts/build_market_index.py",
                       "--workers", "6", "--packument-workers", "4"], timeout=2400)
    except Exception as e:
        log(f"市场索引异常: {e}")
        return {"market": f"error {type(e).__name__}", "market_plugins": 0}
    payload = None
    for line in reversed(out.splitlines()):
        line = line.strip()
        if line.startswith("{") and '"plugins"' in line:
            try:
                payload = json.loads(line)
                break
            except Exception:
                continue
    if rc != 0 or not payload:
        log(f"市场索引构建失败 rc={rc}: {out.strip()[-300:]}")
        return {"market": f"failed rc={rc}", "market_plugins": 0}
    size_mb = round((payload.get("bytes") or 0) / 1048576.0, 2)
    log(f"市场索引 OK：{payload.get('plugins')} 条、{size_mb} MB"
        f"（丢弃 {len(payload.get('dropped') or [])}）")
    return {"market": "ok", "market_plugins": payload.get("plugins"),
            "market_bytes": payload.get("bytes")}


def step_commit():
    rc, out = git("status", "--porcelain", timeout=60)
    if rc != 0:
        raise RuntimeError(f"git status 失败: {out[-300:]}")
    if not out.strip():
        log("无文件变更，跳过提交")
        return None
    rc, out = git("add", "-A", timeout=120)
    if rc != 0:
        raise RuntimeError(f"git add 失败: {out[-300:]}")
    ts = datetime.now(TZ).strftime("%Y-%m-%dT%H:%M")
    rc, out = git("commit", "-m", f"Sync {ts}", timeout=120,
                  extra=["-c", "user.name=nanobot", "-c", "user.email=nanobot@local"])
    if rc != 0:
        raise RuntimeError(f"git commit 失败: {out[-300:]}")
    sha = head_local()
    # 非致命：让 git 按需打包松散对象，避免长期同步积累数百 MB loose objects
    try:
        git("gc", "--auto", "--quiet", timeout=120)
    except Exception as e:
        log(f"git gc --auto 跳过（不影响同步）: {e}")
    log(f"已提交 {sha[:7]}（Sync {ts}）")
    return sha


def _landed(sha):
    return head_remote(retries=2) == sha


def _host_resolvable(host):
    rc, _ = run(["getent", "hosts", host], timeout=10)
    return rc == 0


def step_push(sha):
    """推送：主镜像走完整阶梯，镜像 DNS 挂掉/阶梯走完仍失败则切备用镜像。"""
    if not sha:
        return "no_changes"
    remote = head_remote()
    if remote == sha:
        log("远端已是本地 head，无需推送")
        return "already"

    last_err = ""
    for host in MIRROR_HOSTS:
        if not _host_resolvable(host):
            log(f"镜像 {host} DNS 不可解析，跳过")
            last_err = f"镜像 {host} 无法解析"
            continue
        try:
            res = _push_ladder(host, sha)
        except RuntimeError as e:
            last_err = str(e)
            log(f"镜像 {host} 推送失败：{last_err[-160:]}")
            continue
        if res:
            return res
    raise RuntimeError(f"推送失败（所有镜像已试完）: {last_err[-300:]}")


def _push_ladder(host, sha):
    """单个镜像的推送阶梯：userinfo → extraheader(401) → force-with-lease(陈旧 ref) → 等 150s 重推。"""
    base = f"https://{host}/https://github.com/{SLUG}.git"
    url = f"https://x-access-token:{TOKEN}@{host}/https://github.com/{SLUG}.git"
    out = ""

    def try_push(extra_args=(), use_extraheader=False, timeout=150):
        extra = None
        if use_extraheader:
            import base64
            b64 = base64.b64encode(f"x-access-token:{TOKEN}".encode()).decode()
            extra = ["-c", f"http.extraheader=Authorization: Basic {b64}"]
        rc, out = git("push", *extra_args, base if use_extraheader else url, "main",
                      timeout=timeout, extra=extra)
        if _landed(sha):
            return True, rc, out
        return False, rc, out

    # 1) userinfo 形式，最多 2 次（超时/瞬时认证错误复推即可）
    for i in (1, 2):
        ok, rc, out = try_push()
        if ok:
            log(f"推送成功（userinfo 第 {i} 次）")
            return "ok"
        log(f"推送失败（userinfo 第 {i} 次）rc={rc}: {out.strip()[-200:]}")
        if "401" in out or "Invalid username or token" in out:
            break

    # 2) 持续 401 → extraheader 形式
    if "401" in out or "Invalid username or token" in out:
        ok, rc, out = try_push(use_extraheader=True)
        if ok:
            log("推送成功（extraheader 形式）")
            return "ok"
        log(f"extraheader 推送失败: {out.strip()[-200:]}")

    # 3) 陈旧 ref 拒绝 → 确认祖先关系后 force-with-lease
    if "cannot lock ref" in out or "remote rejected" in out:
        rsha = head_remote()
        if rsha:
            a_rc, _ = git("merge-base", "--is-ancestor", rsha, sha, timeout=30)
            if a_rc == 0:
                ok, rc, out2 = try_push(extra_args=(f"--force-with-lease=refs/heads/main:{rsha}",))
                if ok:
                    log(f"推送成功（force-with-lease，远端 {rsha[:7]}）")
                    return "ok"
                if "stale info" in out2:
                    log("客户端 lease 过期（stale info），等 150s 后原样重推 …")
                    time.sleep(150)
                    ok, rc, out3 = try_push()
                    if ok:
                        log("推送成功（缓存过期后 plain push）")
                        return "ok"
        else:
            log("无法读取远端 head，跳过 force-with-lease")

    # 4) 镜像 ref 广告缓存持续陈旧（plain push 仍报 cannot lock ref）→ 校验祖先关系后 force push
    rsha = head_remote()
    if rsha:
        a_rc, _ = git("merge-base", "--is-ancestor", rsha, sha, timeout=30)
        if a_rc == 0:
            rc, out4 = git("push", "--force", url, "main", timeout=150)
            if _landed(sha):
                log(f"推送成功（force push，远端基点 {rsha[:7]} 已验证为祖先）")
                return "ok"
            log(f"force push 失败: {out4.strip()[-200:]}")
        else:
            log(f"远端 {rsha[:7]} 不是本地祖先，禁止 force push")
    log(f"镜像 {host} 重试阶梯已走完: {out.strip()[-200:]}")
    return None


def step_pages(sha, waited=300):
    """核对推送后触发的 Pages 部署 run。返回 success/failed/pending/none/no_trigger。"""
    if not sha:
        return "none"
    # 工作流带 paths 过滤：未触及 site/**、data/plugins.json、scripts/generate_site.py、
    # 工作流文件本身的提交不会触发 Pages，直接报 no_trigger 免得误判 pending。
    rc, out = git("diff", "--name-only", f"{sha}^", sha, timeout=30)
    trigger_paths = ("site/", "data/plugins.json", "scripts/generate_site.py",
                     "scripts/seo_pages.py", "scripts/build_market_index.py",
                     "scripts/validate_market_index.mjs",
                     ".github/workflows/deploy-pages.yml")
    if rc == 0:
        files = [f for f in out.strip().splitlines() if f.strip()]
        if files and not any(any(f.startswith(p) or f == p for p in trigger_paths) for f in files):
            log("本次提交未触及 Pages 触发路径，跳过部署核对")
            return "no_trigger"
    log("核对 Pages 部署 run …")
    run_id, state = None, "pending"
    deadline = time.time() + waited
    while time.time() < deadline:
        d = api(f"/repos/{SLUG}/actions/runs?head_sha={sha}&per_page=10")
        runs = (d or {}).get("workflow_runs") or []
        pages_runs = [r for r in runs if "pages" in (r.get("path") or "") or "Pages" in (r.get("name") or "")]
        if pages_runs:
            r = pages_runs[0]
            run_id, state = r.get("id"), r.get("status")
            if state == "completed":
                conc = r.get("conclusion")
                log(f"Pages run #{run_id}: {conc}")
                if conc == "success":
                    return "success"
                # 502 类瞬时失败：重跑一次
                api(f"/repos/{SLUG}/actions/runs/{run_id}/rerun-failed-jobs", method="POST")
                log(f"Pages 失败（{conc}），已触发重跑，等待 120s …")
                time.sleep(120)
                d2 = api(f"/repos/{SLUG}/actions/runs/{run_id}")
                if (d2 or {}).get("conclusion") == "success":
                    return "success"
                return "failed"
        time.sleep(15)
    log(f"Pages 未在 {waited}s 内完成（run={run_id} status={state}），留给下一轮同步自愈")
    return "pending"


def step_prs():
    prs = [p for p in (api(f"/repos/{SLUG}/pulls?state=open&per_page=20") or []) if p.get("number")]
    issues = [i for i in (api(f"/repos/{SLUG}/issues?state=open&per_page=20") or [])
              if i.get("number") and "pull_request" not in i]
    log(f"开放 PR {len(prs)} / Issue {len(issues)}")
    return {"prs": len(prs), "issues": len(issues),
            "pr_titles": [f"#{p['number']} {p.get('title','')}" for p in prs],
            "issue_titles": [f"#{i['number']} {i.get('title','')}" for i in issues]}


def notify(text):
    rc, out = run([sys.executable or "python3", NOTIFY, "--text", text], timeout=120, cwd="/tmp")
    ok = "notify[feishu]: OK" in out
    log(f"飞书通知：{'OK' if ok else out.strip()[:200]}")
    return ok


# ------------------------------------------------------------------ main

def main():
    global TOKEN
    ap = argparse.ArgumentParser(description="awesome-dsh-plugin 一键同步")
    ap.add_argument("--token", default="", help="GitHub token（缺省读 env 文件）")
    ap.add_argument("--push", action="store_true", help="提交并推送")
    ap.add_argument("--verify", action="store_true", help="核对远端 head + Pages 部署")
    ap.add_argument("--notify", action="store_true", help="飞书通知")
    ap.add_argument("pos_token", nargs="?", default="", help="兼容旧用法：首个位置参数为 token")
    args = ap.parse_args()

    TOKEN = get_token(args.token or args.pos_token)
    if TOKEN:
        os.environ["GITHUB_TOKEN"] = TOKEN
    started = datetime.now(TZ)
    summary = {"ok": False, "window": started.strftime("%Y-%m-%dT%H:%M"),
               "push": "skipped", "pages": "none", "notified": False,
               "market": "skipped"}

    try:
        if not TOKEN:
            raise RuntimeError("缺少 GITHUB_TOKEN（source /root/.config/env/github.sh 或传 --token）")
        if args.push or args.verify or args.notify:
            pass
        # Order matters to avoid one-sync lag:
        # 1) catalog writes data/plugins.json (read by build_market_index.py)
        # 2) market writes site/index.json (read by generate_site.py for installable flags)
        # 3) site writes site/data/catalog.json + SEO pages
        summary.update(step_fetch())
        summary.update(step_generate_catalog())
        summary.update(step_market())
        summary.update(step_generate_site())

        sha = step_commit() if args.push else None
        if not args.push:
            rc, out = git("status", "--porcelain", timeout=60)
            summary["dirty"] = bool(out.strip())
        else:
            cur = sha or head_local()
            summary["commit"] = cur
            summary["push"] = step_push(cur)
            summary["remote_head"] = head_remote()

        if args.verify:
            if summary.get("push") in ("ok", "already"):
                summary["pages"] = step_pages(summary.get("commit") or head_local())
            else:
                summary["pages"] = "none"
        if args.push or args.verify:
            summary.update(step_prs())

        summary["ok"] = True
        summary["duration_s"] = round((datetime.now(TZ) - started).total_seconds(), 1)
        if args.notify:
            lines = [f"🔄 awesome-dsh-plugin 同步完成 {started.month}月{started.day}日"
                     f" {started.hour}:{started.minute:02d}",
                     f"插件 {summary.get('store')}（展示 {summary.get('display')}/{summary.get('categories')} 分类）",
                     f"提交 {str(summary.get('commit') or '无')[:7]} ｜ 推送 {summary.get('push')}"
                     f" ｜ Pages {summary.get('pages')}"]
            if "prs" in summary:
                lines.append(f"开放 PR {summary.get('prs')} / Issue {summary.get('issues')}")
                for t in (summary.get("pr_titles") or [])[:5]:
                    lines.append(f"　{t}")
            if summary.get("market") == "ok":
                lines.append(f"市场索引 {summary.get('market_plugins')} 条 · "
                             f"{round((summary.get('market_bytes') or 0) / 1048576.0, 2)} MB")
            elif summary.get("market") not in (None, "skipped", "ok"):
                lines.append(f"市场索引 {summary.get('market')}")
            summary["notified"] = notify("\n".join(lines))
    except Exception as e:
        summary["ok"] = False
        summary["error"] = f"{type(e).__name__}: {e}"
        summary["duration_s"] = round((datetime.now(TZ) - started).total_seconds(), 1)
        log(f"失败: {summary['error']}")
        if args.notify:
            summary["notified"] = notify(f"❌ awesome-dsh-plugin 同步失败：{summary['error']}")

    try:
        with open(SUMMARY, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        with open(RUNLOG, "w", encoding="utf-8") as f:
            f.write("\n".join(LOG_LINES) + "\n")
    except Exception as e:
        log(f"写摘要失败: {e}")
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if summary.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
