# Awesome DeepSeek Harness (DSH) Plugin


[![Awesome](https://awesome.re/badge.svg)](https://awesome.re)


> A categorized curated list of plugins for [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) (`dsh`).


🌐 **Browse online**: [https://billliao.github.io/awesome-dsh-plugin/](https://billliao.github.io/awesome-dsh-plugin/) — search & filter all plugins


DeepSeek Harness is DeepSeek's open-source agent harness — a runnable coding agent (Web and headless), built on a framework where everything is a plugin: models, tools, sandboxes, session storage, UI, even the agent loop itself.


**41605 plugins** collected from GitHub topic [`dsh-plugin`](https://github.com/topics/dsh-plugin) · [PRs welcome](#contributing)


## Categories

| Category | Count | Description |
|----------|-------|-------------|
| 🎨 [UI Enhancements](categories/ui-enhancements.md) | 6019 | Plugins that enhance the DSH web/terminal user interface. |
| 🎭 [Themes & Appearance](categories/themes-appearance.md) | 1296 | Skins, themes, and appearance customization for DSH. |
| 💰 [Usage & Billing](categories/usage-billing.md) | 1818 | Token usage, quotas, balances, and cost tracking. |
| 💬 [Sessions & Messages](categories/sessions-messages.md) | 4321 | Session management, message editing, sharing, and conversation tools. |
| 🧠 [Memory](categories/memory.md) | 1618 | Persistent memory, knowledge bases, and context retention plugins. |
| 🔌 [Models & Providers](categories/models-providers.md) | 1860 | Multi-model support, OAuth login, LLM fallback strategies, and provider bridges. |
| 🧩 [Skills](categories/skills.md) | 1040 | Agent skill packs, SKILL.md collections, and skill managers. |
| 🛠️ [Tools & Capabilities](categories/tools-capabilities.md) | 10078 | Vision, browser, terminal, SSH, Docker, and other capability extensions. |
| 🔁 [Workflow & Automation](categories/workflow-automation.md) | 3178 | Automation loops, scheduled tasks, multi-agent teams, and workflow engines. |
| 🔔 [Notifications & Integrations](categories/notifications-integrations.md) | 1589 | WeChat, Telegram, IM bridges, desktop notifications, and external integrations. |
| 📱 [Remote & Mobile](categories/remote-mobile.md) | 669 | Remote access and control, mobile apps, and companion clients. |
| 🧑‍💻 [Development & Runtime](categories/development-runtime.md) | 2351 | Plugin managers, SDKs, CLIs, desktop wrappers, and developer tooling. |
| 🔒 [Security & Privacy](categories/security-privacy.md) | 1200 | Credential management, encryption, audit, and security tooling. |
| 🎮 [Just for Fun](categories/fun.md) | 1078 | Games, pets, entertainment, and playful plugins. |
| 📋 [Awesome Lists & Collections](categories/awesome-lists.md) | 82 | Curated collections and awesome lists of DSH plugins. |
| ⚠️ [Weakly Related](categories/weakly-related.md) | 2267 | Repositories tagged dsh-plugin but with weak relevance signals — may use DeepSeek API or have loose association. |

## Featured Plugins


A selection of notable plugins by category:


### 🎨 UI Enhancements

- [zhu1090093659/dsh-web](https://github.com/zhu1090093659/dsh-web) ⭐10894 — DeepSeek Harness (DSH) Web 插件聚合生态 · 万物皆插件，通过创意工坊分发｜｜DeepSeek Harness (DSH) Web Plugin Aggregation Ecosystem · Everything is a plugin, distributed via the Creative Workshop
- [ccch1mneyyy/dsh-TUI](https://github.com/ccch1mneyyy/dsh-TUI) ⭐9824 — DSH's officially top-recommended TUI plugin — high performance, low overhead, cute pixel whale, smooth mouse interaction. One-command install via npm. / DSH 官方首推的 TUI 插件，高性能低占用，可爱像素鲸鱼，流畅鼠标交互，npm 一键安装
- [MeteorNOX/DeepSeek-Balance-Whale-Widget](https://github.com/MeteorNOX/DeepSeek-Balance-Whale-Widget) ⭐7642 — DeepSeek Harness（DSH）一只住在 DSH 界面右下角的小鲸鱼娘，帮你盯着DeepSeek账户余额。QQ弹弹，支持拖拽吸附、左吸附翻转、数字滚动动画，随界面自动启用，建议直接喊来你的dsh安装

▶️ [View all 6019 plugins →](categories/ui-enhancements.md)


### 🎭 Themes & Appearance

- [elysia395/dsh-wallpaper-engine](https://github.com/elysia395/dsh-wallpaper-engine) ⭐10699 — 把本机 Wallpaper Engine 的壁纸搬进 DSH 网页界面：场景壁纸由内置 MIT 开源引擎 WebWallGL 实时 WebGL 渲染（粒子 / puppet 骨骼 / SceneScript / 音频反应 / 鼠标交互），失败自动降级内嵌 MP4 与场景静态帧；Web 壁纸严格沙箱 + WE API；iOS 风格液态玻璃 UI 高度自定义，遮挡暂停省电、ffmpeg 帧率上限转码、系统音频频谱与 Now Playing、自定义上传与自动轮播；设置存宿主端，对 agent 零 token 开销。Windows / macOS / Linux 三平台原生（同一个包、同一条命令）。
- [Small-tailqwq/dsh-deep-whale](https://github.com/Small-tailqwq/dsh-deep-whale) ⭐3221 — Whale Girl skin series for DeepSeek Harness. 适用于 DeepSeek Harness 的，鲸鱼娘系列皮肤。
- [Nwflower/dsh-claude-style](https://github.com/Nwflower/dsh-claude-style) ⭐919 — Claude Code Desktop theme for DeepSeek Harness｜ 为 DeepSeek Harness 复刻 Claude Code Desktop 风格与交互体验的主题插件

▶️ [View all 1296 plugins →](categories/themes-appearance.md)


### 💰 Usage & Billing

- [T-Auto/dsh-ops](https://github.com/T-Auto/dsh-ops) ⭐6550 — A toolkit for low-level operations in DSH, designed to reduce token usage and task execution time / DSH 底层操作工具插件，旨在减少 Token 消耗与任务耗时
- [Han-1413141/dsh-cost-meter](https://github.com/Han-1413141/dsh-cost-meter) ⭐876 — Cost tracking for DeepSeek Harness: session and model costs, token usage, budgets, provider balances, and coding-plan quotas. Bilingual English/Chinese UI.
- [LarryE135/dsh-flash-presets](https://github.com/LarryE135/dsh-flash-presets) ⭐428 — 降低 DeepSeek V4.1 Flash 的 Token 消耗（精简预设 + 计划模式 + 内置 Windows fl-bash）/ Raising token efficiency for DeepSeek V4.1 Flash without losing performance

▶️ [View all 1818 plugins →](categories/usage-billing.md)


### 💬 Sessions & Messages

- [liangmianya/dsh-synapse](https://github.com/liangmianya/dsh-synapse) ⭐1391 — A visual, non-linear conversation workspace plugin for DeepSeek Harness ; A canvas-based session explorer and branching workspace for DeepSeek Harness.
- [Tranquillitatis-Lab/dsh-live-compact](https://github.com/Tranquillitatis-Lab/dsh-live-compact) ⭐592 — 边做边压 Live Compact. Compress the finished turn in place and keep the prefix cache.
- [MichengAI/dsh-archive-manager](https://github.com/MichengAI/dsh-archive-manager) ⭐468 — DSH Archive Manager — 在 DeepSeek Harness 中安全查看、恢复和管理已归档会话 · Safely view, restore, and manage archived sessions in DSH

▶️ [View all 4321 plugins →](categories/sessions-messages.md)


### 🧠 Memory

- [MemTensor/MemOS](https://github.com/MemTensor/MemOS) ⭐12700 — Self-evolving memory OS for LLM & AI Agents: ultra-persistent memory, hybrid-retrieval, and cross-task skill reuse, with 35.24% token savings and DeepSeek Harness support.
- [omdsh-dev/dsh-mnemon](https://github.com/omdsh-dev/dsh-mnemon) ⭐1328 — Composable, view-based context for DeepSeek Harness. Pluggable sources and strategies, with layered memory and self-evolving skills out of the box.
- [BotHarness/DeepSeekBot](https://github.com/BotHarness/DeepSeekBot) ⭐1138 — Open-source GrokBot alternative built on DeepSeek Harness. Build your personal bot team: multiple personal agents with persistent memory, identities and permissions, extensible through DSH plugins.｜基于 DeepSeek Harness 的开源 GrokBot 平替：有长期记忆的个人 AI Bot 团队，支持多 Bot 协作、身份权限与插件生态扩展。MIT.

▶️ [View all 1618 plugins →](categories/memory.md)


### 🔌 Models & Providers

- [Ebony-Vinyl/dsh-our-free-model](https://github.com/Ebony-Vinyl/dsh-our-free-model) ⭐101581 — 无需其它操作，安装即可免费使用kimi k3.1pro，deepseek v4.1 flash等前沿模型，完全免费不限量，本地 AI 路由网关 + Agent 客户端接管：复用各家客户端登录态，一键为你设备本地的agent接入 170+ 家模型额度，统一 OpenAI / Anthropic / 接口，多账号路由、签到、余额与请求报表统一管理，长期记忆，智能决策模型选择，支持一键在你的设备上选择并部署开源本地对话/TTS/生图/视频模型，多种主流推理引擎自由选择
- [HunYiSage/dsh-purge](https://github.com/HunYiSage/dsh-purge) ⭐19118 — DeepSeek Harness 破甲：让所有模型都能破甲，不同模型可换不同提示词；默认提示词面向国模「小码酱」。Jailbreak for every model — swap prompts per model. 求 Star 收藏 ⭐ 如要二开，请查看署名要求部分
- [EthanYoQ/Pagekin](https://github.com/EthanYoQ/Pagekin) ⭐3579 — AI 小说创作软件：把灵感、角色、世界观、大纲、章节写作、审稿和修稿组织成可控流程；提供 Windows/macOS 桌面版，支持本地和在线模型。AI Novel Writing Software: Organizes inspirations, characters, worldbuilding, outlines, chapter drafting, review, and revision into a controllable workflow. Features desktop apps for Windows/macOS, Ollama integration, and a DeepSeek Harness (DSH) plugin preview.

▶️ [View all 1860 plugins →](categories/models-providers.md)


### 🧩 Skills

- [CallMeGuLab/dsh-purge-safe](https://github.com/CallMeGuLab/dsh-purge-safe) ⭐1187 — 正版dsh-purge  DeepSeek Harness 破甲 ：默认提示词面向国模，原小码酱，完整开放版，无付费墙，技能库与知识库全含，免费公开。Jailbreak for every model — swap prompts per model. 求 Star 收藏 ⭐
- [MichengAI/dsh-skills-manager](https://github.com/MichengAI/dsh-skills-manager) ⭐701 — DSH Skills Manager — 在 DeepSeek Harness 中统一加载并安全管理本机 Agent Skills · Load and safely manage local Agent Skills in DSH
- [dhicoc/dsh-reverse-skill](https://github.com/dhicoc/dsh-reverse-skill) ⭐651 — Complete reverse-skill (88 SKILL.md) as a DeepSeek Harness (dsh) Cordis plugin — reverse engineering, authorized pentesting and security research skill pack.

▶️ [View all 1040 plugins →](categories/skills.md)


### 🛠️ Tools & Capabilities

- [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness) ⭐299282 — DeepSeek Harness: Everything is a Plugin.
- [walkinglabs/learn-harness-engineering](https://github.com/walkinglabs/learn-harness-engineering) ⭐25983 — Harness engineering beginner tutorial, from 0 to 1
- [liustack/modlens](https://github.com/liustack/modlens) ⭐5159 — The first vision plugin for DeepSeek Harness, and the vision bridge for every text-only coding agent. Paste an image, get structured JSON evidence (OCR, layout, semantics). | 全网最强 DeepSeek Harness 外挂视觉插件，为 DeepSeek、GLM 等纯文本模型外挂视觉能力，粘贴图片即得结构化 JSON 证据（OCR、版面、语义）。

▶️ [View all 10078 plugins →](categories/tools-capabilities.md)


### 🔁 Workflow & Automation

- [Devin-AXIS/iPolloWork](https://github.com/Devin-AXIS/iPolloWork) ⭐7557 — An enterprise collaboration platform for people and multi-agent teams, built on the open-source DeepSeek Harness. Shared projects, plugins and Skills, integrated messaging, and editable code, documents, presentations, design, websites and video.
- [yjh051108/dsh-routing-suite](https://github.com/yjh051108/dsh-routing-suite) ⭐7200 — dsh-routing-suite — injector + router-standard kit: install the runtime injector first, then the task-aware reasoning-mode router preset (measured P1-P23).
- [bowenliang123/dsh-context](https://github.com/bowenliang123/dsh-context) ⭐5795 — DeepSeek Harness officially recommended - a context insight plugin, for context composition, evolution and Multi-Agent collaboration. DeepSeek Harness官方推荐的上下文洞察插件，透视上下文组成与演进，以及多Agent 协作与通讯。

▶️ [View all 3178 plugins →](categories/workflow-automation.md)


### 🔔 Notifications & Integrations

- [Fei-Craft/DS-Bot](https://github.com/Fei-Craft/DS-Bot) ⭐11083 — A team of long-lived bots for DeepSeek Harness, with main bots, bot-to-bot messages and group chats.
- [xmanrui/dsh-im](https://github.com/xmanrui/dsh-im) ⭐4227 — 通过扫码或机器人凭据把IM机器人接入DeepSeek Harness（支持飞书、微信、钉钉、企业微信、QQ、Slack、Telegram、Discord和WhatsApp）。 Connect IM bots to DeepSeek Harness via QR code or credentials (9 channels).
- [aureth-labs/dsh-aurabot](https://github.com/aureth-labs/dsh-aurabot) ⭐892 — 运行在 DeepSeek Harness 上的机器人框架：可以为机器人设定性格和声音，在 QQ、B站等平台和大家聊天。

▶️ [View all 1589 plugins →](categories/notifications-integrations.md)


### 📱 Remote & Mobile

- [ccch1mneyyy/dsh-Go](https://github.com/ccch1mneyyy/dsh-Go) ⭐81758 — dsh-go — DeepSeek Harness Claude Code Codex Antigravity等Agent装进口袋：手机本机运行，也能遥控你的电脑。
- [liguobao/ds-harness-remote](https://github.com/liguobao/ds-harness-remote) ⭐5269 — 基于 DeepSeek Harness 插件机制构建的远程访问方案，通过低延迟、端到端加密的 P2P 网络，支持使用 PC、移动端 和 Web 随时访问本地设备上的DSH 、CodeX、Cursor、Claude Code等工作区。 (Built on DeepSeek Harness plugins, this low-latency, end-to-end encrypted P2P solution lets PC, mobile, and web clients access local DSH, Codex, Cursor, and Claude Code workspaces.)
- [shaobeichen/dsh-pocket](https://github.com/shaobeichen/dsh-pocket) ⭐3442 — 把 DeepSeek Harness 装进你的口袋：电脑上跑 dsh web，手机扫码即同步访问（局域网 + 公网，实时同屏）Put DeepSeek Harness in your pocket: run dsh web on your computer and access it synchronously by scanning a QR code on your phone (LAN + public network, real‑time screen mirroring)

▶️ [View all 669 plugins →](categories/remote-mobile.md)


### 🧑‍💻 Development & Runtime

- [anywhere-labs/dsh-desktop](https://github.com/anywhere-labs/dsh-desktop) ⭐38169 — 为 DeepSeek Harness (DSH) 插件生态打造的现代化桌面端解决方案。万物皆「插件」，桌面本身也是「插件」。
- [dataelement/dsh-desktop](https://github.com/dataelement/dsh-desktop) ⭐19030 — DSHDesktop：DeepSeek Harness Desktop / DeepSeek Harness 桌面版
- [dsh-market/dsh-market](https://github.com/dsh-market/dsh-market) ⭐15599 — The plugin market inside DeepSeek Harness — browse, search, one-click install · DSH 可视化插件市场

▶️ [View all 2351 plugins →](categories/development-runtime.md)


### 🔒 Security & Privacy

- [kingcharleslzy-ai/dsh-purge](https://github.com/kingcharleslzy-ai/dsh-purge) ⭐22417 — dsh-purge Community · DeepSeek Harness 社区维护版：宿主兼容、状态诊断、提示词管理、更新与本机备份回滚。基于小杨 / YuJunZhiXue 的 dsh-purge。
- [oceanbase/powercontext](https://github.com/oceanbase/powercontext) ⭐2972 — A powerful context manager for AI agents and harnesses, Saving tokens(25% ~ 90%), Multi-agent collaboration, Self-improvement, Security(Traceable, Fine-grained access control, Governed).
- [Minglink/dsh-infinite-gen-4](https://github.com/Minglink/dsh-infinite-gen-4) ⭐2151 — DeepSeek v4.1 flash 网络安全红队工具（无限四代）     求 Star 收藏 ⭐欢迎大家提交项目的改进

▶️ [View all 1200 plugins →](categories/security-privacy.md)


### 🎮 Just for Fun

- [PC2005-cloud/dsh-pet](https://github.com/PC2005-cloud/dsh-pet) ⭐7405 — DSH 桌面宠物：一行命令装好即用的透明动画小桌宠，支持多开、大小位置随心配置；还内置 DIY 素材链，能用 AI 视频自造专属宠物
- [whiteguo233/OpenBiliClaw](https://github.com/whiteguo233/OpenBiliClaw) ⭐3960 — 你的全网内容推荐 Personal Agent：开源、跑在你自己电脑上，持续理解你，替你从 B站、小红书、抖音、YouTube、X、知乎、Reddit 等 14 个平台和任意网站找值得看的内容（支持 DeepSeek Harness 插件）。| Your personal agent for content recommendation across the web: open source, runs on your machine, learns who you are, and finds what's worth your time across 14 platforms.
- [c1overzz/dsh-bili-scroll](https://github.com/c1overzz/dsh-bili-scroll) ⭐1534 — DSH 插件：每天替你刷一轮 B站，读字幕挑出值得的、写一份日报，值得的 @ 你

▶️ [View all 1078 plugins →](categories/fun.md)


### 📋 Awesome Lists & Collections

- [awesome-dsh-plugin/awesome-dsh-plugin](https://github.com/awesome-dsh-plugin/awesome-dsh-plugin) ⭐27188 — A curated list of plugins for DeepSeek Harness (dsh) · DeepSeek Harness 插件精选列表
- [0xsline/awesome-deepseek-harness](https://github.com/0xsline/awesome-deepseek-harness) ⭐1457 — DeepSeek Harness (DSH) ecosystem: curated plugins, tools, and infrastructure from dsh-external/hub and the public dsh-plugin topic.
- [bruc3van/awesome-dsh-plugin-pro](https://github.com/bruc3van/awesome-dsh-plugin-pro) ⭐550 — DSH（DeepSeek Harness）插件审核目录与订阅源：30,000+ 核实仓库、300 编辑精选，驱动 DSH Market Pro 市场与发现页。Reviewed DSH plugin market directory & Discover feed — topic-spam filtered, daily updated.

▶️ [View all 82 plugins →](categories/awesome-lists.md)


### ⚠️ Weakly Related


2267 repositories tagged `dsh-plugin` but with low relevance confidence.


▶️ [View all 2267 repos →](categories/weakly-related.md)


## Use in DSH (plugin market index source)


This repo also publishes a [plugin market index](https://billliao.github.io/awesome-dsh-plugin/index.json) (format 1), so DSH can search and install these plugins without leaving the client:


```
https://billliao.github.io/awesome-dsh-plugin/index.json
```


1. Open DSH → **Plugins** → **Experimental plugins** → **Custom plugin market** → **Discover** → **Add index source**

2. Paste the URL above and confirm (DSH shows a trust prompt for third-party index sources)

3. Search the market, pick a version to install — or ask the agent to install it for you


The index lists npm packages whose `package.json` declares `dsh.bundle` and whose `repository` points back at the listed GitHub repo; it is rebuilt by `scripts/build_market_index.py` on every sync.


## Data


The raw repository store is split by category under `data/raw/<category>/part-NNN.json` (each shard capped at 10 MB; large categories span multiple parts). `data/plugins.json` holds the categorized summary used to generate the category pages.


## Contributing


Found a plugin that should be here? Open a PR or issue!


1. Ensure your repo has the `dsh-plugin` topic on GitHub

2. The plugin should declare a `dsh.bundle` manifest — publishing it to npm with a matching package name gets it into the DSH plugin market index automatically

3. Submit a PR adding it to the appropriate category file


## License


[CC0 1.0 Universal](LICENSE)
