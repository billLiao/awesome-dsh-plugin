# 分类 v2 dry-run 报告（D2：仅候选方案对比，未上线）

生成时间：2026-12-24 16:07:17 UTC+8（计算耗时 46.3s）

## 0. 结论速览与边界

- **D1（窄规则抽取）已上线、零行为变化**：`scripts/category_overrides.json`（score_bonuses 1 + pre_rules 11 + pre_tools_rules 1）由 `dsh_classify.py` 加载；抽取前后基线复算分类 diffs = 0。
- **D2 未应用**：本报告只是 dry-run。`dsh_classify.py`、`score_plugin()`、强弱相关阈值（≥3 强相关）与线上分类**均未改动**。
- 样本量：`data/raw` 行 41,500 → 按 `full_name.lower()` 去重后 41,294 → 强相关 **38,940** 条。

| 方案 | 定位 | 迁移仓库数 | 分类不变比例 |
| --- | --- | ---: | ---: |
| 现网（含 D1） | 基线 | 0 | 100.0% |
| **D2-lite** | 词边界 + 微信通知优先级修正 + 仅删 2 个非专属词 | 7,963（20.45%） | 79.55% |
| D2 全量版 | 词边界 + 11 类大重排 + 6 类删词 | 26,367（67.71%） | 32.29% |

- **一句话建议**：D2 全量版一次性改动太猛（`uncategorized` 暴涨、`models/security/dev` 把小提及词放大成大类），**不建议直接上线**；想改就优先拍 **D2-lite**，或继续基于 D2-lite 微调后再跑本报告。

## 1. 两个候选方案具体改了什么

共同前提：`score_plugin` 与 `weakly-related` 边界完全不动；`keep_overrides=true`（保留 D1 的 pre_rules / pre_tools_rules）；`awesome_lists_first=true`；`add={}`（不新增关键词，便于归因）。

### D2-lite（`docs/classification-v2/v2-rules.lite.candidate.json`）
1. **拉丁词按词边界匹配**（`(?<![a-z0-9])kw(?![a-z0-9])`，`_`/`-` 算边界，中文词仍按子串）：消灭 `pi` 误伤 `api`/`pinterest`、`ui` 误伤 `guidelines`/`buildui` 等子串假命中。
2. **优先级只挪一格**：把 `notifications-integrations` 从 `workflow-automation` 之后挪到 `sessions-messages` 之前，其余顺序与线上一模一样。原因：通知类关键词表里本来就有 `wechat`/`微信`/`telegram`，但排在前面的 `sessions-messages` 用 `chat` 先把微信类仓库抢走了。
3. **只删 2 个非专属词**：`ui-enhancements` 去掉 `background`（把后台任务守护进程误拉进 UI）、`tools-capabilities` 去掉 `easy`（匹配「easy to use」）。保留 `harness`/`git`/`config`/`导入`/`usage` 等所有其他词，避免仓库掉出所有类别进 `uncategorized`。

### D2 全量版（`docs/classification-v2/v2-rules.candidate.json`）
1. 拉丁词词边界匹配（同 lite）。
2. **11 类大重排**：`security → notifications → themes → models → memory → dev → workflow → sessions → ui → tools → fun`（把 models/security/dev/notifications 全提到 ui/sessions/workflow/tools 前面）。
3. **6 类删词**：`ui` 去 `usage/quota/spend/billing/账单/background`；`workflow` 去 `harness`；`tools` 去 `easy/git`；`sessions` 去 `导入`；`dev` 去 `config/配置/安装`；`models` 去 `proxy`。

**D2-lite 也要提前知道的两个副作用**（看表不踩坑）：
- `notifications-integrations` 从 80 → 1,963（+1,883）里，`wechat` 只贡献约 +279；其余约 1,600 个来自它词表里的 `bridge`/`integration`/`vscode`/`notify`/`telegram` 等词，在提前后从 workflow/tools 抢到了原本归那些类的插件。若你希望 notifications 只收「通知/IM 推送」，拍板时可以说「lite 同时精简 notifications 的 `bridge`/`vscode`/`integration` 泛词」，迁移数会小很多。
- `tools` 被 `pi` 词边界释放出的插件，很多落到了后面的 `workflow-automation` 的 `harness` 词（Top1 流向 tools→workflow 1,818 个主要是这个原因），所以 `uncategorized` 只小幅 +437 而没有暴涨。

## 2. 13 类数量对比

| 分类 | 现网 | D2-lite | lite 净变化 | v2 全量 | 全量净变化 |
| --- | ---: | ---: | ---: | ---: | ---: |
| UI 增强（`ui-enhancements`） | 11,649 | 8,381 | -3,268 | 2,311 | -9,338 |
| 主题外观（`themes-appearance`） | 947 | 1,057 | +110 | 1,753 | +806 |
| 会话消息（`sessions-messages`） | 6,611 | 5,911 | -700 | 4,359 | -2,252 |
| 记忆（`memory`） | 1,150 | 1,264 | +114 | 1,508 | +358 |
| 工具能力（`tools-capabilities`） | 9,458 | 8,112 | -1,346 | 3,557 | -5,901 |
| 工作流自动化（`workflow-automation`） | 6,728 | 9,439 | +2,711 | 3,818 | -2,910 |
| 通知集成（`notifications-integrations`） | 80 | 1,963 | +1,883 | 2,248 | +2,168 |
| 模型接入（`models-providers`） | 180 | 234 | +54 | 6,245 | +6,065 |
| 开发运行时（`development-runtime`） | 100 | 115 | +15 | 2,730 | +2,630 |
| 安全隐私（`security-privacy`） | 24 | 31 | +7 | 2,289 | +2,265 |
| 趣味（`fun`） | 44 | 42 | -2 | 182 | +138 |
| 清单合集（`awesome-lists`） | 751 | 736 | -15 | 736 | -15 |
| 未分类（`uncategorized`） | 1,218 | 1,655 | +437 | 7,204 | +5,986 |

## 3. 关键基线指标对比（强相关仓库内）

| 指标 | 现网 | D2-lite | v2 全量 |
| --- | ---: | ---: | ---: |
| ui-enhancements 中「仅裸 ui 命中」（无 override） | 3,933 | 1,307 | 367 |
| ui-enhancements 中「文本无独立 ui 词」 | 8,762 | 5,494 | 1,495 |
| 文本含 `model/provider/llm` 或「模型」的仓库总数 | 6,527 | 6,527 | 6,527 |
| 上述仓库中不在 `models-providers` 的比例 | 97.63% | 96.94% | 20.06% |
| 文本含 `wechat` 或「微信」的仓库总数 | 348 | 348 | 348 |
| 　其中落在 `sessions-messages`（会话消息） | 214 | 0 | 0 |
| 　其中落在 `notifications-integrations`（通知集成） | 3 | 282 | 331 |
| `tools-capabilities` 中命中关键词 `pi` 的数量（现网口径） | 2,008 | 见下方迁出数 | 见下方迁出数 |
| `tools-capabilities` 中仅靠 `pi` 命中的数量（现网口径） | 949 | 见下方迁出数 | 见下方迁出数 |

- 现网仅靠 `pi` 进 tools 的 949 个仓库中，D2-lite 把 **893** 个迁出 tools，v2 全量把 **936** 个迁出 tools（绝大多数是因为 `api`/`pinterest` 等词里的 `pi` 子串被词边界排除）。
- 说明「文本含模型词却不在 models-providers」：单纯提到 `llm`/`模型`/`codex` 不等于主类就是模型接入（很多 UI 插件支持切换模型、很多工具带模型参数）。D2-lite 保持 models 原位置所以该比例基本不变；v2 全量靠把 models 提前强行压低了比例，但代价是把大量非模型插件塞进 models。这是分类口径选择问题，不是 bug。

## 4. D2-lite Top 迁移流向（各附 5 个高星样例）

完整 Top 30 流向（lite 与 full 各一份，含 `cur_kws`/`v2_kws`）与完整矩阵见 `/tmp/dsh_classify_v2_stats.json`。

### 1. `tools-capabilities` → `workflow-automation`：1,818 个（占源类 19.2%）

- `xiaobright/dsh-anchored-standard`（★3,741）：现网命中 `tool` → lite 命中 `harness`
- `DDDMUC/dsh-free-search`（★2,431）：现网命中 `pi` → lite 命中 `harness`
- `daha1216/dsh-adult-tension`（★761）：现网命中 `skill` → lite 命中 `harness`
- `anysearch-team/anysearch-dsh`（★705）：现网命中 `tool` → lite 命中 `harness`
- `MichengAI/dsh-skills-manager`（★698）：现网命中 `skill` → lite 命中 `harness`

### 2. `ui-enhancements` → `tools-capabilities`：985 个（占源类 8.5%）

- `Devin-AXIS/iPolloWork`（★7,545）：现网命中 `ui` → lite 命中 `skill`, `visual`, `workspace`
- `liguobao/ds-harness-remote`（★5,059）：现网命中 `ui` → lite 命中 `工作区`, `mobile`
- `ysr666/dsh-vision-router`（★1,332）：现网命中 `ui` → lite 命中 `tool`, `vision`, `ocr`
- `Yu-tao-Li/dsh-computer-use-win`（★1,282）：现网命中 `ui` → lite 命中 `computer-use`, `computer use`, `mcp`, `desktop`
- `op7418/dsh-guizang-design`（★1,129）：现网命中 `ui` → lite 命中 `skill`

### 3. `ui-enhancements` → `workflow-automation`：935 个（占源类 8.0%）

- `yjh051108/dsh-routing-suite`（★7,200）：现网命中 `ui` → lite 命中 `task`, `harness`
- `paean-ai/deeptide`（★1,094）：现网命中 `ui` → lite 命中 `harness`
- `Electricitysheep/dsh-handbook`（★941）：现网命中 `ui` → lite 命中 `harness`
- `Tranquillitatis-Lab/dsh-live-compact`（★524）：现网命中 `ui` → lite 命中 `harness`
- `yjh051108/dsh-router-standard`（★373）：现网命中 `ui` → lite 命中 `harness`

### 4. `sessions-messages` → `notifications-integrations`：725 个（占源类 11.0%）

- `xcisxc29/dsh-wechat`（★456）：现网命中 `chat` → lite 命中 `wechat`
- `wenbin-wb/dsh-bridge`（★271）：现网命中 `chat`, `对话` → lite 命中 `wechat`, `微信`, `telegram`, `bridge`
- `Yuuyuko-uu/dsh-tts-bridge`（★258）：现网命中 `会话` → lite 命中 `bridge`
- `wm-1688/dsh-workbench`（★258）：现网命中 `chat` → lite 命中 `wechat`
- `chromoany/dsh-notify-me`（★209）：现网命中 `message` → lite 命中 `notification`, `通知`, `notify`

### 5. `ui-enhancements` → `sessions-messages`：703 个（占源类 6.0%）

- `shanliuling/dsh-image-gen`（★2,208）：现网命中 `ui` → lite 命中 `chat`, `对话`
- `flizzywine/dsh-tavern`（★2,077）：现网命中 `ui` → lite 命中 `导入`
- `lire1131/dsh-undo-savepoint`（★213）：现网命中 `ui` → lite 命中 `rollback`
- `NightFrost42/dsh-compaction-weave`（★164）：现网命中 `ui` → lite 命中 `conversation`
- `jsdvjx/dsh-strata`（★110）：现网命中 `ui` → lite 命中 `session`

### 6. `tools-capabilities` → `notifications-integrations`：598 个（占源类 6.3%）

- `liustack/modlens`（★5,159）：现网命中 `skill`, `能力`, `vision`, `ocr` → lite 命中 `bridge`
- `helloHub1212/dsh-windows-mcp`（★3,843）：现网命中 `computer-use`, `computer use`, `mcp`, `desktop` → lite 命中 `bridge`
- `liustack/modsearch`（★1,044）：现网命中 `skill`, `pi` → lite 命中 `bridge`
- `zenstory-ai/oh-story-dsh`（★937）：现网命中 `skill` → lite 命中 `集成`
- `weijiafu14/pi2dsh`（★219）：现网命中 `pi2dsh`, `pi` → lite 命中 `bridge`

### 7. `workflow-automation` → `notifications-integrations`：324 个（占源类 4.8%）

- `dphmoblie/deepseek-harness-android`（★193）：现网命中 `自动`, `harness` → lite 命中 `集成`
- `ClickPM/dsh-acp-interactive`（★80）：现网命中 `harness` → lite 命中 `acp`
- `openma-ai/deepseek-harness-acp`（★80）：现网命中 `harness` → lite 命中 `acp`
- `BillCx330/dsh-plugin-notify-sounds`（★40）：现网命中 `harness` → lite 命中 `notify`
- `plastic-labs/dsh-honcho`（★38）：现网命中 `harness` → lite 命中 `integration`

### 8. `sessions-messages` → `workflow-automation`：307 个（占源类 4.6%）

- `Fei-Craft/DS-Bot`（★10,945）：现网命中 `message`, `chat` → lite 命中 `multi-agent`, `harness`
- `aureth-labs/dsh-aurabot`（★874）：现网命中 `chat` → lite 命中 `harness`
- `franksong2702/dsh-codex-connect`（★198）：现网命中 `chat` → lite 命中 `harness`
- `omdsh-dev/dsh-data-agent`（★198）：现网命中 `conversation` → lite 命中 `harness`
- `Aa728848/dsh-chatgpt-subscription`（★129）：现网命中 `chat` → lite 命中 `harness`

### 9. `sessions-messages` → `tools-capabilities`：279 个（占源类 4.2%）

- `vibeinging/dsh-desktop`（★429）：现网命中 `session` → lite 命中 `mcp`, `workspace`, `desktop`
- `wqty123/dsh-browser`（★232）：现网命中 `share` → lite 命中 `browser`
- `Weaxs/stock-analysis-plugin`（★122）：现网命中 `share` → lite 命中 `pi`, `mcp`
- `angel291592/dsh-myintent`（★121）：现网命中 `conversation` → lite 命中 `skill`
- `qkycir-123/dsh-run2skill`（★101）：现网命中 `session` → lite 命中 `skill`

### 10. `ui-enhancements` → `themes-appearance`：198 个（占源类 1.7%）

- `d-dev0101/open-sea-skin`（★404）：现网命中 `background` → lite 命中 `theme`, `skin`, `主题`, `皮肤`
- `vlln/whale-girl`（★400）：现网命中 `ui` → lite 命中 `whale`
- `SLin-code/dsh-custom-skin`（★101）：现网命中 `wallpaper` → lite 命中 `skin`
- `NoNameLeGo/dsh-catppuccin-theme`（★89）：现网命中 `ui` → lite 命中 `theme`, `主题`
- `zhu1090093659/dsh-skins`（★48）：现网命中 `ui` → lite 命中 `theme`, `skin`

### 11. `ui-enhancements` → `notifications-integrations`：193 个（占源类 1.7%）

- `xmanrui/dsh-im`（★4,093）：现网命中 `ui` → lite 命中 `wechat`, `微信`, `telegram`, `企业微信`
- `EthanYoQ/AI-Novel-Writer`（★1,600）：现网命中 `ui` → lite 命中 `integration`
- `BotHarness/DeepSeekBot`（★1,129）：现网命中 `ui` → lite 命中 `wechat`, `discord`, `slack`
- `See-Sol-Lab/DeepSeekGUI`（★274）：现网命中 `ui` → lite 命中 `集成`
- `momasiku/dsh-pilot`（★223）：现网命中 `ui` → lite 命中 `微信`

### 12. `tools-capabilities` → `uncategorized`：176 个（占源类 1.9%）

- `PivotStackIntelligence/dsh-github`（★105）：现网命中 `git`, `pi` → lite 命中 —
- `aa2246740/dsh-skillhub`（★52）：现网命中 `skill` → lite 命中 —
- `peijiping/dsh-plugin-zotero`（★35）：现网命中 `pi` → lite 命中 —
- `Isilsolme/dsh-anthropic-fonts`（★24）：现网命中 `pi` → lite 命中 —
- `PivisYYY/pivis-health`（★24）：现网命中 `pi` → lite 命中 —

### 13. `ui-enhancements` → `uncategorized`：119 个（占源类 1.0%）

- `DSH-EAC/EAC-Pack`（★26）：现网命中 `ui` → lite 命中 —
- `weixinlll/dsh-tavern-image`（★15）：现网命中 `ui` → lite 命中 —
- `abiddotdev/dsh-visualizer`（★12）：现网命中 `visualize` → lite 命中 —
- `VinciBeans/deepseek-plugin-liangwengu`（★7）：现网命中 `ui` → lite 命中 —
- `iimaguest/phone-tunnel-pool`（★7）：现网命中 `ui` → lite 命中 —

### 14. `ui-enhancements` → `memory`：107 个（占源类 0.9%）

- `ningbainb/deepseek-harness-desktop`（★1,004）：现网命中 `ui` → lite 命中 `memory`
- `PerryLink/dsh-plugin-guide`（★75）：现网命中 `ui` → lite 命中 `knowledge`
- `taxueseek/plugin-fast-adapt`（★50）：现网命中 `ui` → lite 命中 `memory`
- `KKL08/dsh-plastic-memory`（★36）：现网命中 `ui` → lite 命中 `memory`, `记忆`
- `quqxui/dsh-memgas`（★26）：现网命中 `ui` → lite 命中 `memory`

### 15. `sessions-messages` → `memory`：71 个（占源类 1.1%）

- `MemTensor/MemOS`（★12,690）：现网命中 `chat` → lite 命中 `memory`
- `Burns1028/moa-plus`（★628）：现网命中 `share` → lite 命中 `memory`, `knowledge`
- `slow-stack/mneme`（★279）：现网命中 `session` → lite 命中 `memory`, `mneme`, `knowledge`
- `MJ-CJM/DSH-Bot`（★135）：现网命中 `chat` → lite 命中 `memory`
- `hg1048596-pixel/dsh-recall-unread`（★127）：现网命中 `message` → lite 命中 `recall`

## 5. v2 全量 Top 迁移流向速览（各附 3 个样例，供对比风险）

1. `workflow-automation` → `uncategorized`：**3,806** 个 — 样例：`deepseek-ai/deepseek-harness`、`woniuniuniu/dsh-media-desk`、`tencent-connect/dsh-qqbot`
2. `ui-enhancements` → `models-providers`：**1,963** 个 — 样例：`ccch1mneyyy/dsh-Go`、`Devin-AXIS/iPolloWork`、`liguobao/ds-harness-remote`
3. `ui-enhancements` → `sessions-messages`：**1,825** 个 — 样例：`joeseesun/qiaomu-ui-learn-dsh`、`jsdvjx/dsh-strata`、`A8Chann/dsh-pet-live2d`
4. `tools-capabilities` → `models-providers`：**1,822** 个 — 样例：`foryourhealth111-pixel/Vibe-Skills`、`xiaobright/dsh-anchored-standard`、`chuspeeism/dashi-taskboard`
5. `tools-capabilities` → `development-runtime`：**1,167** 个 — 样例：`anywhere-labs/dsh-desktop`、`dataelement/dsh-desktop`、`dsh-tauri/deepseek-harness-desktop`
6. `ui-enhancements` → `workflow-automation`：**1,156** 个 — 样例：`T-Auto/dsh-ops`、`Yu-tao-Li/dsh-computer-use-win`、`oil-oil/dsh-oil-ui`
7. `sessions-messages` → `models-providers`：**1,139** 个 — 样例：`Ebony-Vinyl/dsh-our-free-model`、`MemTensor/MemOS`、`modelgo/dsh-modelgo-provider`
8. `tools-capabilities` → `workflow-automation`：**1,042** 个 — 样例：`Clearailhc/clearai-dsh`、`1692775560/dsh-Mimir-Academic-research`、`EthanYoQ/Invoice-Downloader`

从全量版 Top 流向能直接看到风险来源：删掉 `harness` 后，`workflow-automation` 大批仓库直接掉进 `uncategorized`；而 `models` 提前后，`codex`/`llm`/`模型` 把原本只顺带提到这些词的 UI / 工具插件大批吸进 `models-providers`。

## 6. 复现与拍板选项

复现（在仓库根目录执行，纯本地只读 `data/raw`，约 1 分钟，不触碰线上规则）：

```bash
python3 scripts/classify_v2_dryrun.py
```

候选规则文件：`docs/classification-v2/v2-rules.lite.candidate.json`（低争议版）、`docs/classification-v2/v2-rules.candidate.json`（全量版）。改其中 `order`/`remove`/`add` 后重跑即可看新数字。

拍板选项：
1. **维持现状**：只保留已上线的 D1 窄规则，D2 两版都不上线。
2. **上线 D2-lite**：把 lite 规则写进 `dsh_classify.categorize`（词边界 + notifications 前移 + 删 `background`/`easy`），下轮同步全量重分类生效；分类页和 README 会出现上表规模的归属调整（预期内 diff）。
3. **上线 v2 全量**（不推荐）：接受约 67.7% 仓库迁移、`uncategorized` 与 `models` 大幅膨胀的口径后果。
4. **继续调候选**：告诉我你想保哪几条（例如「只要词边界」「词边界 + 微信修正，别删 background/easy」「models 也想提前但只限名称/topic 含模型词」），我改候选配置重跑出精确迁移数再拍板。
