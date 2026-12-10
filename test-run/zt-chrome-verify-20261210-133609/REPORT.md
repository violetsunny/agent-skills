# Chrome 实测验证报告 — 批次 zt-chrome-verify-20261210-133609

日期：2026-12-10 13:36–14:10
授权：见同目录 `AUTHORIZATION.txt`（用户 question 显式选择「我授权本批内联设置」+ 范围 A+C；后续追加授权「补测仓库内变体」）
闸门：`ARCHIFY_RENDER_APPROVED=1` 按用户原话内联设置，仅限本批；`dlp_watch.py` 只透传不自行授予
硬门：`precheck_deps.sh` exit=0（`_review/precheck.txt`）
取证口径：每批 `set -o pipefail` + `tee` + 显式 `echo "watchdog exit=$?"`（env-config.md:23）

> **本报告含一次自我更正**：§4 初版曾断言「C 否证了文档的因果表述」，该断言**错误**，已作废。
> 错因有二：①只统计今日 117 块就归纳「内容文件 0」，未查历史全量；②把 agent-skills 当「受监控仓库内」，
> 而该路径在 ES 日志历史 **0 命中**。更正后的结论见 §4，原始错误推理保留在 §4.4 供追溯。

## 1. 实测对象

- 真实交付页（AIOTK，**只读，未改任何字节**）：
  `/Users/kangll13/aiot/AIOTK/raw/notes/jvm-diagram-pilot-20261119/b-iframe-embed/`
  - `jvm-knowledge-page.html`（6970 B，iframe height=2680px，container max-width 1200，body padding 3rem 2rem）
  - `jvm-knowledge-tree.html`（871102 B，archify tree，24 节点，sha256 前 8 = `aa15067a`）
- C 临时工作区 `/tmp/fix9/c-workspace/`（candidate.json 从 AIOTK archify-source 复制，产物 sha256 前 8 = `b1401a3e`）
- C2 仓库内变体 `<批次>/c2-inrepo/`（cp 上述产物，969648 B）
- C3 直接用 AIOTK 既有产物 + `--out-dir` 重定向回执 → **未往 AIOTK 写任何文件**

## 2. 逐批结果（9 批，其中 8 批启 Chrome）

| 批 | 命令 | 关键输出 | ES 新增 | 可归因 | exit |
|---|---|---|---|---|---|
| A1 | `audit_iframe_overflow.py <page> --require-pages` | `innerW=1159 innerH=2678 artScrollH=2678 overflowY=+0 overflowX=+0 [OK]`；溢出/错误 0，WARN 0 | 0 | 0 | 0 |
| A2-探针 | 嵌套探针读真实页面 `iframe.clientWidth` | `window=1200 innerClientWidth=1119 innerRectW=1121 containerW=1121 bodyClientW=1185` | 0 | 0 | 0 |
| A2-测高 | `measure_iframe_height.sh <artifact> 1119 24000 <png>` | `content_height=2539 suggested_height=2541 method=saturation graybar=none probes=6` | 0 | 0 | 0 |
| A3-基线 | `measure_shell_bottoms.py … --width 1200 --canvas-h 20000` | `bottom=3336`；失败 []，触边 [] | 0 | 0 | 0 |
| A3-离线 | 同上 `--offline --baseline <json>` | `offline=3336 delta=0`；失败 []，触边 [] | 0 | 0 | 0 |
| C | `archify finalize tree … --browser-check --json`（产物在 `/tmp`） | 四门全 pass，`browserCheck{requested:true,ran:true}`，8294 ms | 0 | 0 | 0 |
| C2a | `cp` 969648 B 产物入 agent-skills 批次目录（**不启 Chrome**） | — | 0 | 0 | 0 |
| C2b | `archify browser-check <agent-skills 内产物> --json` | 4 视口 + 6 主题态全 pass | 0 | 0 | 0 |
| C3 | `archify browser-check <AIOTK 内既有产物> --summary --out-dir <批次>` | `containment/readability/viewerChrome/themeStates` 全 pass | 0 | 0 | 0 |

ES 行数：57662（A1 基线）→ 57663（C 基线）→ 57666（C2a 基线）→ 57666（C3 基线）。
**九批合计零可归因告警、零 ZS 上报。** A2-测高批 ZS 新增 4 行、C3 批 ZS 新增 2 行，均可归因 0、背景 0 → 归因排除路径实跑生效。
C2b/C3 的 `file://` 导航已确证：`visual-check-browser.mjs:486-493` 用 `pathToFileURL(artifactPath)` + `Page.navigate`，
receipt 记录真实 Chrome 渲染（`chrome.status=available`，4 视口 1440/1600/1920/2048 + light/dark），非跳过。

证据：`_review/A1-audit-dlp-watch.log`、`A2-width-probe-dlp-watch.log`、`A2-measure-dlp-watch.log`、
`A2-measure-jvm-tree.png`（447791 B）、`A3-baseline-dlp-watch.log`、`A3-offline-dlp-watch.log`、
`A3-shell_bottoms.json`、`A3-offline_bottoms.json`、`A3-bottoms/`、`A3-bottoms-offline/`、
`C-browser-check-dlp-watch.log`、`C2a-inrepo-write-dlp-watch.log`、`C2b-inrepo-browser-check-dlp-watch.log`、
`C3-aiotk-browser-check-dlp-watch.log`、`C3-out/jvm-knowledge-tree.browser-check.json`、
`ES-scope-analysis.txt`、`ES-block-semantics.txt`、`ES-timeline.txt`。

## 3. A 的结论（证实，无保留）

1. **回环供页 + bypass 组合形 `<-loopback>;<端口>` + 默认 profile 在真实交付页整链渲染下零可归因告警**——
   覆盖审计、嵌套探针、饱和测高（6 探针 + 高窗口截图）、bottoms 基线与离线两遍。
   这是 `f5742861` bypass 收紧后**首次整页 Chrome 复测**，补上 §13.7「改后未再启 Chrome 复测整页」缺口。
2. **本轮 12 项修复在真实调用下无回归**：`serve_root_for` 正常扩根、三入口未误触 exit 94、
   看门狗新增的末行重写/截断/跨基线分支未误报（每批自检通过且增量判定正常）。
3. **内宽禁公式推算再次被证实**：窗口 1200 下实测 `innerClientWidth=1119`；
   SKILL.md:62 举例的 1134 是**不含滚动条**口径，本页纵向滚动条占 15px → container 1121 → iframe client 1119。
   公式推算（1200−64−2=1134）偏大 15px。
4. 该页现有 iframe height=2680 在宽 1119 下内容高 2539 → 不溢出，与 A1 `overflow=0` 一致。

## 4. C 的结论（**更正后**：触发条件未完全表征，文档因果表述既未证实也未否证）

### 4.1 ES 日志全量事实（只读解析，用 skill 自己的 `event_blocks` 解析器）

- 总事件块 3948，其中 `file send audit info`（`strategyType=file_send_limit`）**1340 块**，`open file:` 2608 块，**截断块 0**。
- 按被审计文件分类（`fileList[].file`）：
  - **AIOTK 内容文件 915 条**（`ch11.html`、`assets/style.css`、`assets/handbook.js`、`validation/*.png`、`test-run/archify-331-*/ch*.html` 等）
  - **profile/探针 390 条**（`_chrome-*` / `_probe-*`）
  - Downloads 34 条，其他 1 条
- 进程：**全部 Google Chrome**（1255 条主可执行 + 其余 `com.google.Chrome.code_sign_clone` 变体）。
- 两类块结构完全相同：`behavior=1, action=2, url="Google Chrome"`，`fileList` 只含 `md5/file/bytes`，
  **无目的地址、无网络字段** → 日志本身不披露「发送到哪里」，无法据此判定是否真发生了外发。

### 4.2 按日期分布（关键）

| 日期 | AIOTK 内容 | profile/探针 | Downloads |
|---|---|---|---|
| 11-17 | 14 | 0 | 0 |
| 11-18 | 49 | 0 | 18 |
| 11-19 | 161 | 0 | 0 |
| 11-23 | 132 | 0 | 0 |
| 11-25 | 55 | 0 | 0 |
| 11-27 | 78 | 0 | 0 |
| 12-01 | 235 | 18 | 8 |
| 12-04 | 12 | 6 | 0 |
| 12-09 | **179** | **249** | 0 |
| **12-10（今日）** | **0** | **117** | 0 |

→ **内容文件告警真实存在且直到 12-09 仍发生 179 条**。今日 117 条全是 10:16 AIOTK `render.py` 那批的 profile 文件；
本批 13:36 起的 9 批（含 3 次 `file://` 直开）**内容 0、profile 0**。

### 4.3 监控范围（推翻 C2b 的有效性）

`file_send_limit` 被审计路径前 6 段只有三类根：`/Users/kangll13/aiot/AIOTK/raw`（1060）、
`/Users/kangll13/aiot/AIOTK/validation`（245）、`/Users/kangll13/Downloads`（34）。
**`java-code` 命中 0、`agent-skills` 命中 0** → agent-skills 仓库从未出现在审计日志中。
故 **C2b 的「仓库内」不在已证实的监控范围内，该批不能作为「受监控源码树内 file:// 直开」的证据**。
C3 才是有效对照（产物在 `AIOTK/raw`，与 915 条历史内容告警同类路径），结果仍 0 告警。

### 4.4 作废的初版推理（保留供追溯）

初版曾写：「两次真实告警样本的触发物都是受监控源码树内的 profile 自身文件，从来没有一次是内容文件被 file:// 打开，
故 C 否证了文档『触发点=浏览器打开本地文件』的无条件表述」。
**两处错误**：①「内容文件 0」只对今日 117 块成立，全量有 915 条内容告警；
②C2b 的 agent-skills 路径不在监控范围，不构成有效反例。该断言作废，**不得据此改文档**。

### 4.5 更正后的结论

- **文档「触发点是审计浏览器打开本地文件」的表述有历史证据支持**（915 条内容文件告警，进程全 Chrome，直到 12-09）。
- **今日 3 次 `file://` 直开（`/tmp`、agent-skills、AIOTK）均未复现**，故该表述**未被本批证实为充分条件**，
  但也**未被否证**——历史正例存在，今日反例存在，触发条件**未完全表征**。
- 未隔离的差异变量：headless vs 交互式 Chrome、archify 硬化 flags（`--disable-background-networking` 等）、
  全新临时 profile vs 用户日常 profile、短会话（~8 s）vs 长会话、单产物 vs 多页批量、网络可达 vs 断网。
- **安全要求原样保留，不放宽**：禁直开本地文件、一律回环供页、闸门须用户显式设置、
  browser-check 须显式告知 + 授权 + 整条命令经 `dlp_watch` 包裹、未授权/未包裹记「未覆盖」。
  理由：历史 915 条内容告警是真实正例，今日清洁样本不足以证明安全。
- 是否属规避仍须安全团队裁定，agent 不自称合规。

## 5. 顺带发现（存量/工具，只报不改）

1. **被测页有渲染期自动加载型外联**：`jvm-knowledge-page.html:7` 有
   `<link href="https://fonts.googleapis.com/css2?family=Instrument+Serif...">`，违反本 skill「交付页渲染期自动加载型外联必须为 0」。
   该页是 AIOTK 既有页（2026-11-19），非本批产物 → 只报不改。
   后果：断网参数下该字体永不加载，A3 两遍都用系统回退字体 → `delta=0`
   （脚本提示「预期非零」的前提是基线遍曾加载真实字体；此处两遍同口径断网故为 0，属正常）。
2. **`needsBrowser` 语义须补进文档**：`finalize.mjs:1019` 为 `type !== 'explainer' || browserCheck`
   → **tree/workflow/architecture 等非 explainer 类型即使不加 `--browser-check` 也必启浏览器**。
   SKILL.md:47 只写了「explainer 且未显式要求时不启浏览器」，未写反面，易被误读为「省略 flag 即可避开触发点」。
3. `measure_shell_bottoms.py` 的 `--png-dir`/`--out` 传**绝对路径**可重定向出扫描根（pathlib 绝对路径覆盖 root），
   本批据此把全部 PNG/JSON 落批次目录，未往 AIOTK 写文件。
4. archify 3.3.5 **零 dependencies**，`node bin/archify.mjs` 直接可跑；有独立 `browser-check <artifact> [--out-dir]` 命令，
   `--out-dir` 重定向全部回执写入（`browser-evidence.mjs:156` `sidecarDirectory = outDir || dirname(artifact)`）。
   其 profile 走 `createOwnedTempDirectory('archify-visual-check-profile-')`（仓库外），
   前缀不匹配 dlp_watch 缺省标记，本批已显式 `--marker archify-visual-check-profile-` 纳入归因。
5. **dlp_watch 截断兜底实跑验证**：全量 1340 个 `file_send_limit` 块解析后**截断块 0**
   → `BLOCK_MAX_LINES=200` 对真实日志足够，本轮新增的 `TRUNC_SENTINEL` 路径在真实数据上未触发（合成反例已证其必要）。

## 6. 仍未验证

- **历史 915 条内容告警的确切触发条件**：未隔离（headless/交互、profile、会话长度、批量、网络）。
- 仓库外 profile 长会话 / 多页批量（用户本批未选 B）。
- AIOTK `render.py` 改造 + 实跑（用户本批未选 D）。
- 真实交付页全站零告警外推、JS 运行时动态外联。
- 合规风险等级由安全团队判定。

## 7. 文档补充（用户重新裁决后执行，**不放宽任何要求**）

原批准方案（把触发点改为「profile 自身文件」）基于已作废的 §4.4 推理，**未执行**。
用户重新选择「只做不放宽的两项补充」，已落地：

1. `SKILL.md:47` 补 `needsBrowser` **反面**：`tree`/`workflow`/`architecture` 等非 explainer 类型
   **即使不加 `--browser-check` 也必启浏览器**（`finalize.mjs:1019`），故省略 flag 不能避开触发点；
   并记独立 `archify browser-check <artifact> [--out-dir DIR]` 同样直开本地文件、同样不查闸门，
   `--out-dir` 重定向回执（`browser-evidence.mjs:156`）。
2. `references/offline-env.md` 在「证据边界」前新增一段，记本批 9 次实测样本、监控范围事实
   （`java-code`/`agent-skills` 历史 0 命中 → C2b 无效）、**内容文件 915 条历史正例**、
   今日 3 次 `file://` 未复现 → **触发条件未完全表征**、未隔离变量清单，
   并显式写明**不得据今日清洁样本宣称「`file://` 直开安全」或放宽任何禁令**。

**原有因果表述（offline-env.md:11）与全部安全要求一字未改。**
验证：`selfcheck` 仓库 **180/0**、运行时 **180/0**；`git diff --check` OK；改动仅 2 文件 3+/1−。
镜像：同步前双向 `diff -r` + 逐文件 `git show HEAD:<path> | diff` 确认运行时**纯落后**（== HEAD）→
`rsync -a --exclude=__pycache__ --exclude=_mideameta.json --exclude=.ruff_cache`（**无 `--delete`**）→
`diff -r` **零漂移**。

## 8. 清理与改动边界

- 本批证据、`/tmp/fix9/`、`/private/tmp/fix9/c-workspace/`、`<批次>/c2-inrepo/` **人工确认前禁清理**（memory 裁决）。
- **未改 AIOTK 任何文件**（C3 用 `--out-dir` 重定向回执；C/C2 用复制品）。
- 仓库改动**已提交 `424aa111`**（用户授权：2 文档文件 + 证据目录**全部入库**）：`SKILL.md`、
  `references/offline-env.md`（3+/1−）+ 本批次 23 文件，合计 **25 文件 19456+/1−**；
  三行 message 字符数 124/10/790（限 200/—/1000），secret 扫描 **0 命中**，
  入库 HTML 产物自动加载型外联 **0**（4 处外链均为 `<a target="_blank">` 导航锚点，字体内嵌）。
  提交后 `git status` clean、`ahead origin/main 17`、**未 push**（用户人工执行）。
- 运行时 `~/.agents/skills/robot-aiot-archify-embed-page/` 已同步至上述改动，零漂移。

