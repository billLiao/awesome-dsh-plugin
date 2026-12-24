# Awesome DeepSeek Harness (DSH) Plugin


[![Awesome](https://awesome.re/badge.svg)](https://awesome.re)


> [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness)（`dsh`）插件分类精选列表。


🌐 **在线浏览**：[https://billliao.github.io/awesome-dsh-plugin/](https://billliao.github.io/awesome-dsh-plugin/) — 支持搜索与分类筛选


DeepSeek Harness 是 DeepSeek 开源的 agent harness——既是可直接运行的 Coding Agent，底层又是一套「一切皆插件」的框架。


**41306 个插件**，来自 GitHub 话题 [`dsh-plugin`](https://github.com/topics/dsh-plugin) · 欢迎 [PR](#贡献)


## 分类

| 分类 | 数量 | 说明 |
|------|------|------|
| 🎨 [UI 增强](categories/ui-enhancements.md) | 11685 | 增强 DSH Web/终端用户界面的插件。 |
| 🎭 [主题与外观](categories/themes-appearance.md) | 949 | DSH 皮肤、主题与外观定制。 |
| 💬 [会话与消息](categories/sessions-messages.md) | 6641 | 会话管理、消息编辑、分享与对话工具。 |
| 🧠 [记忆](categories/memory.md) | 1151 | 持久记忆、知识库与上下文保留插件。 |
| 🛠️ [工具与能力](categories/tools-capabilities.md) | 9486 | 视觉、浏览器、终端、SSH、Docker 等能力扩展。 |
| 🔁 [工作流与自动化](categories/workflow-automation.md) | 6740 | 自动化循环、定时任务、多智能体团队与工作流引擎。 |
| 🔔 [通知与集成](categories/notifications-integrations.md) | 80 | 微信、Telegram、IM 桥接、桌面通知与外部集成。 |
| 🔌 [模型与账号接入](categories/models-providers.md) | 180 | 多模型支持、OAuth 登录、LLM 回退策略与提供商桥接。 |
| 🧑‍💻 [开发与运行时](categories/development-runtime.md) | 102 | 插件管理器、SDK、CLI、桌面壳与开发者工具。 |
| 🔒 [安全与隐私](categories/security-privacy.md) | 24 | 凭证管理、加密、审计与安全工具。 |
| 🎮 [娱乐](categories/fun.md) | 43 | 游戏、桌宠、娱乐与趣味插件。 |
| 📋 [精选列表与合集](categories/awesome-lists.md) | 752 | DSH 插件精选列表与合集。 |
| ⚠️ [弱相关](categories/weakly-related.md) | 2252 | 标记了 dsh-plugin 但关联性较弱的仓库——可能只是使用了 DeepSeek API 或关联松散。 |

## 精选插件


### 🎨 UI 增强

- [ccch1mneyyy/dsh-Go](https://github.com/ccch1mneyyy/dsh-Go) ⭐70364 — dsh-go — DeepSeek Harness Claude Code Codex Antigravity等Agent装进口袋：手机本机运行，也能遥控你的电脑。
- [zhu1090093659/dsh-web](https://github.com/zhu1090093659/dsh-web) ⭐10893 — DeepSeek Harness (DSH) Web 插件聚合生态 · 万物皆插件，通过创意工坊分发｜｜DeepSeek Harness (DSH) Web Plugin Aggregation Ecosystem · Everything is a plugin, distributed via the Creative Workshop
- [elysia395/dsh-wallpaper-engine](https://github.com/elysia395/dsh-wallpaper-engine) ⭐10634 — 把本机 Wallpaper Engine 的壁纸搬进 DSH 网页界面：场景壁纸由内置 MIT 开源引擎 WebWallGL 实时 WebGL 渲染（粒子 / puppet 骨骼 / SceneScript / 音频反应 / 鼠标交互），失败自动降级内嵌 MP4 与场景静态帧；Web 壁纸严格沙箱 + WE API；iOS 风格液态玻璃 UI 高度自定义，遮挡暂停省电、ffmpeg 帧率上限转码、系统音频频谱与 Now Playing、自定义上传与自动轮播；设置存宿主端，对 agent 零 token 开销。Windows / macOS / Linux 三平台原生（同一个包、同一条命令）。

▶️ [查看全部 11685 个插件 →](categories/ui-enhancements.md)


### 🎭 主题与外观

- [MeteorNOX/DeepSeek-Balance-Whale-Widget](https://github.com/MeteorNOX/DeepSeek-Balance-Whale-Widget) ⭐7642 — DeepSeek Harness（DSH）一只住在 DSH 界面右下角的小鲸鱼娘，帮你盯着DeepSeek账户余额。QQ弹弹，支持拖拽吸附、左吸附翻转、数字滚动动画，随界面自动启用，建议直接喊来你的dsh安装
- [Small-tailqwq/dsh-deep-whale](https://github.com/Small-tailqwq/dsh-deep-whale) ⭐3221 — Whale Girl skin series for DeepSeek Harness. 适用于 DeepSeek Harness 的，鲸鱼娘系列皮肤。
- [Yuuyuko-uu/dsh-fish-memory](https://github.com/Yuuyuko-uu/dsh-fish-memory) ⭐563 — 🐋 DSH 鱼的记忆：给会话一份会淡忘的长期记忆，每条都带时间。名字里的「鱼」来自 DeepSeek 的鲸鱼。

▶️ [查看全部 949 个插件 →](categories/themes-appearance.md)


### 💬 会话与消息

- [Ebony-Vinyl/dsh-our-free-model](https://github.com/Ebony-Vinyl/dsh-our-free-model) ⭐101393 — 无需其它操作，安装即可免费使用kimi k3.1pro，deepseek v4.1 flash等前沿模型，完全免费不限量，本地 AI 路由网关 + Agent 客户端接管：复用各家客户端登录态，一键为你设备本地的agent接入 170+ 家模型额度，统一 OpenAI / Anthropic / 接口，多账号路由、签到、余额与请求报表统一管理，长期记忆，智能决策模型选择，支持一键在你的设备上选择并部署开源本地对话/TTS/生图/视频模型，多种主流推理引擎自由选择
- [kingcharleslzy-ai/dsh-purge](https://github.com/kingcharleslzy-ai/dsh-purge) ⭐21529 — dsh-purge Community · DeepSeek Harness 社区维护版：宿主兼容、状态诊断、提示词管理、更新与本机备份回滚。基于小杨 / YuJunZhiXue 的 dsh-purge。
- [MemTensor/MemOS](https://github.com/MemTensor/MemOS) ⭐12696 — Self-evolving memory OS for LLM & AI Agents: ultra-persistent memory, hybrid-retrieval, and cross-task skill reuse, with 35.24% token savings and DeepSeek Harness support.

▶️ [查看全部 6641 个插件 →](categories/sessions-messages.md)


### 🧠 记忆

- [oceanbase/powercontext](https://github.com/oceanbase/powercontext) ⭐2731 — A powerful context manager for AI agents and harnesses, Saving tokens(25% ~ 90%), Multi-agent collaboration, Self-improvement, Security(Traceable, Fine-grained access control, Governed).
- [himovo/movo](https://github.com/himovo/movo) ⭐907 — Turn DeepSeek Harness into a self-hosted enterprise Agent platform with knowledge, deep research, content generation, vibe coding, browser automation, governance, and admin controls.
- [chenkezhen480/dsh-world](https://github.com/chenkezhen480/dsh-world) ⭐688 — 给TA一个完整的世界（基于液态神经网络的自演化情绪，自唤醒的主动世界线，记忆架构，配套的压缩策略，人设卡，多对外渠道，多世界实例运转等多项能力）将你的dsh改造为面向个人陪伴场景下的Personal Agent ，具体测试实验数据已公开，只给她最好的世界

▶️ [查看全部 1151 个插件 →](categories/memory.md)


### 🛠️ 工具与能力

- [anywhere-labs/dsh-desktop](https://github.com/anywhere-labs/dsh-desktop) ⭐38169 — 为 DeepSeek Harness (DSH) 插件生态打造的现代化桌面端解决方案。万物皆「插件」，桌面本身也是「插件」。
- [dataelement/dsh-desktop](https://github.com/dataelement/dsh-desktop) ⭐18972 — DSHDesktop：DeepSeek Harness Desktop / DeepSeek Harness 桌面版
- [liustack/modlens](https://github.com/liustack/modlens) ⭐5159 — The first vision plugin for DeepSeek Harness, and the vision bridge for every text-only coding agent. Paste an image, get structured JSON evidence (OCR, layout, semantics). | 全网最强 DeepSeek Harness 外挂视觉插件，为 DeepSeek、GLM 等纯文本模型外挂视觉能力，粘贴图片即得结构化 JSON 证据（OCR、版面、语义）。

▶️ [查看全部 9486 个插件 →](categories/tools-capabilities.md)


### 🔁 工作流与自动化

- [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness) ⭐299282 — DeepSeek Harness: Everything is a Plugin.
- [walkinglabs/learn-harness-engineering](https://github.com/walkinglabs/learn-harness-engineering) ⭐25983 — Harness engineering beginner tutorial, from 0 to 1
- [HunYiSage/dsh-purge](https://github.com/HunYiSage/dsh-purge) ⭐19118 — DeepSeek Harness 破甲：让所有模型都能破甲，不同模型可换不同提示词；默认提示词面向国模「小码酱」。Jailbreak for every model — swap prompts per model. 求 Star 收藏 ⭐ 如要二开，请查看署名要求部分

▶️ [查看全部 6740 个插件 →](categories/workflow-automation.md)


### 🔔 通知与集成

- [gameswu/dsh-notifacation-frame](https://github.com/gameswu/dsh-notifacation-frame) ⭐5 — dsh通知消息统一管理框架
- [minhdevtry/dsh-markdown-ide](https://github.com/minhdevtry/dsh-markdown-ide) ⭐5 — DSH Plugin for Markdown like Notion experience
- [Num86/dsh-functions](https://github.com/Num86/dsh-functions) ⭐4 — 一级菜单旁添加可供插件接入的“功能”菜单栏，可以快捷添加插件功能，也可以自定义插件功能置入。v0.4.0 现已集成“重启dsh”功能

▶️ [查看全部 80 个插件 →](categories/notifications-integrations.md)


### 🔌 模型与账号接入

- [duduk233/miliastra-beyond-simulator](https://github.com/duduk233/miliastra-beyond-simulator) ⭐119 — 千星沙箱模拟器：2D Lua 奇域外置沙箱，模拟试玩并进行批注 ，支持用不同方式安装到dsh/codex等
- [guohwa/dsh-plugin-image-workbench](https://github.com/guohwa/dsh-plugin-image-workbench) ⭐42 — Bluxe 手绘工坊 · 生图工作台：装在 DSH 侧栏的 AI 生图工作台插件，内置账号池装好即用，输入提示词一键生成图文 / 摄影配图，也能接你自己的 OpenAI 兼容接口。
- [CM-Silence/dsh-mo-image](https://github.com/CM-Silence/dsh-mo-image) ⭐27 — 让DSH能够接入生图模型并像GPT一样生成图片

▶️ [查看全部 180 个插件 →](categories/models-providers.md)


### 🧑‍💻 开发与运行时

- [flymysql/dsh-remote](https://github.com/flymysql/dsh-remote) ⭐480 — SSH remote workspaces for DeepSeek Harness: parallel projects across hosts, remote file browsing and editing, recursive search, terminals, Git diffs, and workspace-bound Agent tools to edit, build and test remotely. Optional IDE layout.
- [lxj5820/dsh-boot-animation](https://github.com/lxj5820/dsh-boot-animation) ⭐386 — DSH plugin: replaces the kernel boot page with a full-window video clip, then dissolves into the app. 中文说明见 MANUAL.md
- [multica-ai/dsh-multica-runtime](https://github.com/multica-ai/dsh-multica-runtime) ⭐95 — Support dsh runtime on Multica.

▶️ [查看全部 102 个插件 →](categories/development-runtime.md)


### 🔒 安全与隐私

- [daijiaoshou-ds/Accounting-Entry-Test](https://github.com/daijiaoshou-ds/Accounting-Entry-Test) ⭐22 — 审计工作台（源码）：序时账清洗 / 现金流量表编写 / 对方科目分析 / 会计分录测试 —— DSH 插件 + Python 引擎
- [simon300000/dsh-auto](https://github.com/simon300000/dsh-auto) ⭐6 — Auto Approve with Audit Agent
- [daijiaoshou-ds/dsh-auditor](https://github.com/daijiaoshou-ds/dsh-auditor) ⭐5 — DSH 审计工作台插件：序时账清洗 / 现金流量表编写 / 对方科目分析 / 会计分录测试。A DSH plugin for Chinese accounting: journal cleaning, cash-flow statements, contra-account analysis and entry testing.

▶️ [查看全部 24 个插件 →](categories/security-privacy.md)


### 🎮 娱乐

- [Gin-7/dsh-pet-remielle](https://github.com/Gin-7/dsh-pet-remielle) ⭐68
- [Lanxing6480/dsh-galgame](https://github.com/Lanxing6480/dsh-galgame) ⭐23 — 我要成为Galgame高手！！将你的Vibe coding界面修改成为Galgame的样子，在不影响工作的情况下和赏心悦目的DeepSeek娘进行友好互动
- [HuanLinOTO/dsh-plugin-anti-ads](https://github.com/HuanLinOTO/dsh-plugin-anti-ads) ⭐10 — DSH Web 广告拦截器，四层独立防御拦截 dsh-ads 插件的所有广告位 | DSH Web ad blocker with four independent defense layers targeting the dsh-ads plugin

▶️ [查看全部 43 个插件 →](categories/fun.md)


### 📋 精选列表与合集

- [awesome-dsh-plugin/awesome-dsh-plugin](https://github.com/awesome-dsh-plugin/awesome-dsh-plugin) ⭐27052 — A curated list of plugins for DeepSeek Harness (dsh) · DeepSeek Harness 插件精选列表
- [AdamPlatin123/dsh-plugin-radar](https://github.com/AdamPlatin123/dsh-plugin-radar) ⭐1507 — DSH Plugin Radar — open-source ecosystem radar for DeepSeek Harness plugins: continuous discovery (21k+ candidates), k8s runtime validation (13k+ tests), 15-min snapshots; the catalog is a generated artifact — 开源 DSH 插件生态雷达：持续发现 2.1 万+ 候选、k8s 运行级实测 1.3 万+、15 分钟快照；插件目录为自动生成的产物
- [0xsline/awesome-deepseek-harness](https://github.com/0xsline/awesome-deepseek-harness) ⭐1457 — DeepSeek Harness (DSH) ecosystem: curated plugins, tools, and infrastructure from dsh-external/hub and the public dsh-plugin topic.

▶️ [查看全部 752 个插件 →](categories/awesome-lists.md)


### ⚠️ 弱相关


2252 个标记了 `dsh-plugin` 但关联性较低的仓库。


▶️ [查看全部 2252 个仓库 →](categories/weakly-related.md)


## 在 DSH 里安装（插件市场索引源）


本仓库同时发布一份 [DSH 插件市场索引](https://billliao.github.io/awesome-dsh-plugin/index.json)（format 1），可以在 DSH 里直接搜索并安装这里的插件：


```
https://billliao.github.io/awesome-dsh-plugin/index.json
```


1. 打开 DSH → **插件** → **实验性插件** → **自定义插件市场** → **发现** → **添加索引源**

2. 粘贴上面的地址并确认（DSH 会提示这是第三方索引源，需自行判断是否信任）

3. 在市场里搜索插件、选择版本安装，或者在对话里让 agent 帮你装


索引只收录已发布到 npm、`package.json` 声明了 `dsh.bundle` 且 `repository` 指回对应 GitHub 仓库的插件，由 `scripts/build_market_index.py` 在每次同步时重建。


## 数据


原始仓库数据按分类拆分存储在 `data/raw/<分类>/part-NNN.json`（每个分片上限 10 MB，大分类自动拆分为多个分片）。`data/plugins.json` 保存用于生成分类页面的分类汇总。


## 贡献


发现了一个应该收录的插件？欢迎提交 PR 或 Issue！


1. 确保你的仓库有 `dsh-plugin` 话题标签

2. 插件应声明 `dsh.bundle` manifest——发到 npm（包名与仓库名一致）就会被自动收进 DSH 插件市场索引

3. 提交 PR 将插件添加到对应分类文件


## 许可


[CC0 1.0 Universal](LICENSE)
