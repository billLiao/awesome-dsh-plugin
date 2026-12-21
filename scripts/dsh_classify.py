#!/usr/bin/env python3
"""Shared classification logic for dsh-plugin repos.

Used by fetch_plugins.py (to bucket the persistent store by category)
and categorize_and_generate.py (to build the categorized output).

Logic is a verbatim copy of the scoring/categorization rules that were
previously embedded in categorize_and_generate.py — do not change the
rules here without also updating the downstream generator.
"""
import re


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

    # Issue #26 (2026-10-31): omni-learning-anything carries the dsh-plugin
    # topic but its description never mentions DSH, so the topic signal alone
    # (+2) leaves it at score 2 = weakly-related and categorize() never runs
    # on it. Narrow name-token rule lifts it to strong; see the matching
    # categorize() rule below.
    if 'omni-learning-anything' in name:
        score += 2
        reasons.append('known omni-learning-anything plugin (issue #26)')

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


def categorize(repo):
    """Categorize a strong plugin into a category key."""
    name = repo['full_name'].lower()
    desc = (repo.get('description') or '').lower()
    topics = [t.lower() for t in repo.get('topics', [])]

    text = f"{name} {desc} {' '.join(topics)}"

    # '根目录' (root directory) in plugin descriptions must not trigger the
    # awesome-lists '目录' keyword below (PR #23, 2026-10-31:
    # westanke/dsh-remote-bridge lists a settings panel "（根目录 / 远程访问 / …）"
    # and was misfiled as an awesome list).
    text_list_check = text.replace('根目录', '')

    # Awesome lists / collections
    if any(kw in text_list_check for kw in ['awesome', 'curated', 'collection', '精选', '目录']):
        if any(kw in text for kw in ['plugin', 'dsh']):
            return 'awesome-lists'

    # Multi-account model provider pools (e.g. Gemini quota pools) → Models & Providers
    # (must run before the generic workflow-automation keywords like '后台' catch them)
    if 'gemini' in name and 'pool' in text:
        return 'models-providers'

    # MiniMax Code model providers → Models & Providers
    # (must run before the UI keyword list, whose bare 'ui' token occurs inside
    # some owner slugs — e.g. jefftsuicug — and would otherwise catch these first;
    # PR #21 by JeffTsuiCUG, 2026-10-20)
    if 'minimax-code' in topics and 'model-provider' in topics:
        return 'models-providers'

    # Context-folding compaction backends → Memory (context retention).
    # 'ctxfold' is a memory-domain name token; without this rule the generic
    # workflow-automation keyword 'harness' (from "DeepSeek Harness" in the
    # description) would catch it first. PR #24 by HZDF-2026, 2026-10-31.
    if 'ctxfold' in name:
        return 'memory'

    # Issue #26 (2026-10-31): omni-learning-anything is a learning/tools
    # plugin; submitter requested tools-capabilities.
    if 'omni-learning-anything' in name:
        return 'tools-capabilities'

    # Issue #28 (2026-11-03): dsh-plugin-upgrader is a plugin-version manager
    # (one-click upgrades, version history and rollback for *plugins* on the
    # Plugins page), not a session tool; the generic sessions-messages keyword
    # 'rollback' catches its description first. Narrow name token →
    # Development & Runtime (plugin managers live there).
    if 'dsh-plugin-upgrader' in name:
        return 'development-runtime'

    # PR #32 (2026-11-09): dsh-theme-blue-planet is a DeepSeek Harness theme;
    # the owner slug 'lianghui32' contains 'ui', so the bare 'ui' keyword in
    # the UI list below misfiles it into UI Enhancements (same owner-slug
    # root cause as jefftsuicug / Lingrui98 above). Narrow name token →
    # Themes & Appearance.
    if 'dsh-theme-blue-planet' in name:
        return 'themes-appearance'

    # Issue #36 (2026-11-13): dsh-mishu is a notification-triage secretary
    # (GitHub notifications triaged by real state, read-only IMAP inbox,
    # URL/RSS watching). Its description's reminder examples
    # "（账单、续费、证件、生日）" hit the UI list's '账单' keyword (intended
    # for billing/cost panels) before the notifications-integrations list is
    # reached. Narrow name token → Notifications & Integrations.
    if 'dsh-mishu' in name:
        return 'notifications-integrations'

    # PR #37 (2026-11-14): flymysql/dsh-remote is an SSH remote-development
    # workspace (remote file editing, terminals, Git diffs, build/test over
    # SSH). Its description's "build" hits the UI list's bare 'ui' substring
    # before the development list is reached. Owner-prefixed name token →
    # Development & Runtime (submitter/maintainer-requested placement).
    if 'flymysql/dsh-remote' in name:
        return 'development-runtime'

    # PR #39 (2026-11-26): ackniuw/dsh-image-drag-fix is an asar repair
    # recipe for DSH's image-intake MIME mismatch (QQ/WeChat drag-dropped
    # images rejected as "Only PNG/JPG/WebP/GIF are supported"). Its topic
    # 'drag-and-drop' hits the UI list's 'drag-and-drop' keyword before the
    # development list is reached. Owner-prefixed name token →
    # Development & Runtime (submitter-requested placement).
    if 'ackniuw/dsh-image-drag-fix' in name:
        return 'development-runtime'

    # Issue #43 (2026-12-11): pscly/dsh-sub2api is a Sub2API gateway *provider*
    # (email/password login to a Sub2API gateway, auto-provisions a `dsh` API
    # key, syncs upstream /v1/models into the model picker). Its description's
    # account-panel words 「余额 / 用量 / 充值」 and 'usage' / 'quota' hit the UI
    # keyword list before the models list is reached. Owner-prefixed name token
    # → Models & Providers (submitted via issue).
    if 'pscly/dsh-sub2api' in name:
        return 'models-providers'

    # Cross-session inbox / session dashboards → Sessions & Messages
    # (must run before the UI keyword list, whose bare 'ui' token occurs inside
    # owner slugs like Lingrui98 — issue #22, 2026-10-23)
    if 'inbox' in topics and 'session' in text:
        return 'sessions-messages'

    # UI Enhancements
    if any(kw in text for kw in [
        'ui', 'tui', 'web ui', 'sidebar', 'navbar', 'navbar', 'composer',
        'diff viewer', 'drag-and-drop', 'drag and drop', 'file upload',
        'status bar', 'status-label', 'focus-chat', 'command palette',
        'spotlight', 'deeplink', 'deep link', 'annotation', 'annotate',
        'visualize', 'genui', 'generative ui', 'openpencil', 'pencil',
        'side-panel', 'side panel', 'turn-navigator', 'milestone',
        'balance-meter', 'cost-meter', 'spend', 'usage', 'quota',
        'sticky-note', 'sticky note', 'attention-badge', 'badge',
        'archive', 'collapse', 'disclosure', 'toggle', 'builtin',
        'web-archive', 'web archive', 'web-ui', 'web ui',
        'desktop-pets', 'pets', '桌宠',
        'background', '壁纸', 'wallpaper',
        'billing', '账单',
    ]):
        return 'ui-enhancements'

    # Themes & Appearance
    if any(kw in text for kw in [
        'theme', 'skin', 'appearance', '外观', '主题', '皮肤',
        'whale', '鲸鱼', 'deep-whale',
    ]):
        return 'themes-appearance'

    # Sessions & Messages
    if any(kw in text for kw in [
        'session', 'message', 'chat', 'conversation', '对话', '会话',
        'share', '分享', 'export', 'rewind', 'rollback', '回退',
        'crosstalk', 'sidechain', 'side-chain', '侧会话',
        'message-edit', 'reroll', 'prompt-studio',
        'peer-link', 'chat-import', '导入',
        'file-claim', 'interconnect',
        'explain', '学习', 'reading mode', '阅读',
    ]):
        return 'sessions-messages'

    # Memory
    if any(kw in text for kw in [
        'memory', '记忆', 'remember', 'recall', 'forget',
        'mnemon', 'mneme', 'distill', '蒸馏', 'knowledge',
        'vault', 'knowledge-graph', '知识图谱',
    ]):
        return 'memory'

    # Issue #50 (2026-12-21): BullModel/dsh-plugin-bullmodel is a multi-model
    # gateway *provider* (OpenAI/Anthropic-compatible endpoint + live token
    # pricing tools). Its description's 'tools' word hits the Tools list before
    # the Models list is reached. Owner-prefixed name token → Models & Providers
    # (submitted category).
    if 'bullmodel/dsh-plugin-bullmodel' in name:
        return 'models-providers'

    # Tools & Capabilities
    if any(kw in text for kw in [
        'tool', 'skill', 'capability', '能力', '工具',
        'vision', 'visual', 'ocr', 'screenshot', '截图',
        'browser', '浏览器', 'computer-use', 'computer use',
        'terminal', 'bash', 'shell', 'ssh', 'docker',
        'git', 'scout', '探测', 'environment',
        'voice', '语音', 'speech',
        'polyglot', 'language', '翻译',
        'robotic', 'robot', 'embodied',
        'canvas', '画布', 'aigc',
        'code-impact', 'impact analysis',
        'undo', 'snapshot', '快照',
        'healthcheck', '健康检查',
        'recon', '侦察',
        'cybernetics', '控制',
        'easy', 'easyssh',
        'pi2dsh', 'pi',
        'mcp', 'model context protocol',
        'eval', 'evaluation', '评估',
        'repro', 'reproduce', '复现',
        'context-proxy', 'context proxy',
        'fail-logger', 'error log',
        'credentials', 'credential',
        'system-proxy', 'proxy',
        'rules', '规则',
        'workspace', '工作区',
        'telemtry', 'redactor',
        'verify-gate', 'verify',
        'polling', '轮询',
        'launcher', '启动器',
        'mobile', '手机',
        'desktop', '桌面',
        'sdk', 'rust sdk',
    ]):
        return 'tools-capabilities'

    # Workflow & Automation
    if any(kw in text for kw in [
        'workflow', 'automation', '自动', 'pipeline',
        'loop', '循环', 'schedule', 'cron', '定时',
        'agent-teams', 'multi-agent', '团队',
        'routines', 'routine',
        'plannotator', 'plan', 'review',
        'sentinel', 'watch', 'wake', '监听',
        'deep-research', 'research', '研究',
        'inspect', 'check', 'adversarial',
        'track', 'task', '任务',
        'advisor', '顾问', 'review',
        'specflow', 'specification',
        'science', 'research workbench',
        'proof', 'verifier', '验证',
        'doublecheck', 'double-check', 'guard',
        'mstar', 'harness',
        'background', '后台',
        'agent-replay', 'replay', '回放',
    ]):
        return 'workflow-automation'

    # Notifications & Integrations
    if any(kw in text for kw in [
        'notification', '通知', 'notify', 'alert',
        'wechat', '微信', 'telegram', 'wecom', '企业微信',
        'bridge', '桥接', 'integration', '集成',
        'open-in-vscode', 'vscode',
        'bitfun', 'acp',
        'im-bridge', 'chatnode',
        'web-bridge', 'webbridge',
        'discord', 'slack',
    ]):
        return 'notifications-integrations'

    # Models & Providers
    if any(kw in text for kw in [
        'model', 'provider', 'llm', '模型',
        'codex', 'oauth', 'openai', 'chatgpt',
        'fallback', 'fall back', '策略',
        'qwen', 'multi-modal', '多模态',
        'codex-auth', 'codex-connect',
        'everything-oauth',
        'zen-proxy', 'proxy',
    ]):
        return 'models-providers'

    # Development & Runtime
    if any(kw in text for kw in [
        'dev', 'development', 'runtime', '开发',
        'plugin-manager', 'plugin manager', '插件管理',
        'installer', '安装',
        'sdk', 'rust',
        'cli', 'command line',
        'template', 'boilerplate', '脚手架',
        'config', '配置',
        'dsh-devkit', 'devkit',
        'dsh-plugin-installer',
        'dsh-plugin-manager',
        'dsh-web-panel', 'web panel',
        'dsh-shell', 'shell',
        'dsh-desktop', 'desktop wrapper',
        'dsh-mobile', 'mobile',
        'dsh-launcher', 'launcher',
        'dsh-one-click', 'one-click',
        'dsh-eye', 'eye',
        'dsh-auto-open', 'auto-open',
    ]):
        return 'development-runtime'

    # Security & Privacy
    if any(kw in text for kw in [
        'security', '安全', 'privacy', '隐私',
        'vault', 'credential', '凭证', 'encrypt',
        'audit', '审计', 'redact',
        'verify', '验证', 'guard',
    ]):
        return 'security-privacy'

    # Fun & Entertainment
    if any(kw in text for kw in [
        'fun', 'game', '娱乐', 'pet', '宠物',
        'entertainment', 'ads', '广告',
        'douyin', '抖音', 'stock', '股票',
        'd399', 'mineru',
    ]):
        return 'fun'

    return 'uncategorized'


def bucket_of(repo):
    """Return the persistent-store bucket (category key) for a repo."""
    s, _ = score_plugin(repo)
    if s >= 3:
        return categorize(repo)
    elif s >= 1:
        return 'weakly-related'
    return 'excluded'
