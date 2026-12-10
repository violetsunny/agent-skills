# 任务流：澄清 → 规格 → 任务图 → 逐票证据 → 验收汇总

precheck 通过后、材料提取前启动本流程。本文件定义页面制作任务的拆分与验收基准；不替代 archify 四门、iframe 字节完整性与 SKILL.md 第 5 步双轨视觉验证，而是给它们提供「验什么、凭什么判过」的规格与证据账。

## 1. 档位（先定档再动手）

- **轻量档**：单页新建、材料单一、无旧版基线、单图或无图。规格与任务合并为一份 `_spec/spec.md`（含验收清单），逐票证据可内联在该文件。
- **完整档**：重建、拆分家族、多页批量、双图页，或材料矛盾/保真要求高/跨页入链复杂的单页。规格 `_spec/spec.md` 与任务图 `_spec/tasks.md` 分开，逐票证据独立落盘。
- 档位不由页数单独决定：高风险单页（verbatim 重建、全站入链依赖）即使一页也走完整档。用户已明确档位时以用户为准。

## 2. 澄清（只问缺失项，已给的不重复问）

必问清单（缺哪项问哪项，question 一次问全）：

1. 材料真源与范围：docx/md 绝对路径、目标章节起止、是否网页剪藏源（需噪声清洗）。
2. 模式与交付形态：新建/重建/拆分/单文件静态；交付目录；是否原地覆盖旧页。
3. 受众与保真级别：verbatim 逐字移植还是允许重组；源文矛盾如何标注。
4. 旧版基线（重建/既有页拆分必问）：git 基线 commit 或旧版目录；全站入链盘点范围。新文档新建家族无旧页时该项记 N/A（依据：无既有页面），改以用户源材料为内容基线，家族内容覆盖与页面间链接仍必检。
5. 图需求：是否新建 archify 图、图类型倾向、双图与否。
6. 验证环境：浏览器/设备宽度、离线限制、人工确认责任人。

拆分场景另按 split-mode.md §1 让用户拍板子页数/切分边界/stub 策略。

## 3. 事实核实（只读，区分类别）

- 材料计数、旧版锚点/外链/代码块数量一律 grep 实测，禁信票面或记忆数值（rebuild-mode.md §1）。
- 每条结论标注类别：**已核实事实**（附来源路径/命令）、**未核实假设**（须用户确认或后续验证）、**用户决策**（附裁决记录）。
- 源文自相矛盾不自行裁决，写 challenge/callout 标注分歧。
- 网络边界：依赖与字体的**下载安装允许**（precheck 自动安装、embed_fonts.py urllib 下载）；**禁任何自动外联上传文件**；交付页渲染期自动加载型外联必须为 0（offline-env.md）。核实材料不得触发上传类外联。

## 4. 交付规格（_spec/spec.md）

必含节：

1. **范围与排除项**：交付页面清单、明确不做什么。
2. **材料基线**：源文件路径、旧版 git commit/清点计数（h2 id 序列、外链 href 条数、代码块数、class 清单）。
3. **模式矩阵**：每页标注模式（新建/重建/拆分母页/拆分子页/无图/双图/单文件静态）与对应必检项（见 §7）。
4. **可测验收标准**：逐项写判据与命令（assets=0、锚点序列=旧版、家族外链并集丢失=0、sha 一致、geometry 0 findings、断网渲染 0 触边等），禁「看起来对」。
5. **证据要求**：每项验收对应的产物路径（截图/JSON/报告）与目视复核责任人。
6. **异常处置**：exit 93 定高人工裁决、存量 FAIL 单独报、覆盖缺口补裁规则。

## 5. 任务图（_spec/tasks.md，完整档）

每票一行/一节，必含：ID、依赖（blocking 边）、输入（材料/基线/前票产物）、输出（页面/artifact/脚本）、验收项（引用 spec 编号）、证据路径。

- 垂直切片：每票贯穿「材料→图→壳→嵌入→验证」可独立演示，禁水平分层（先全部图再全部壳）。
- prefactor（基线清点、CSS 覆盖补齐、切块脚本）排最前。
- 批量票纪律按 rebuild-mode.md §9：PIPELINE 单一真源、已完成基线页仍复核、subagent 无文本返回查产物判进度、每票完成主 agent grep/shasum 抽查再标 done。
- 拆分家族：切块脚本是再生真源，定高/结构改动同步脚本常量（split-mode.md §2）。

## 6. 逐票实施与证据账

- 每票完成即记证据：命令 + 退出码 + 产物绝对路径 + 目视结论（≤15 行），落 `_spec/evidence/<票ID>.md`（轻量档内联 spec）。
- 断点续写第一步核副本 staleness（sha 比对），再续做。
- 票状态只有证据齐全才标 done；无证据的「已完成」视为未验证。
- 逐票 done ≠ 家族 done：全部票完成后仍须跑家族整体验收（§7 家族行 + family_review_checks.py）。

## 7. 验收汇总协议（四态）

| 状态 | 含义 | 判定要求 |
|---|---|---|
| PASS | 必检项实测通过 | 附命令退出码/产物路径/目视结论 |
| FAIL | 实测不通过 | 附证据；存量 FAIL 单独报，不改写为 PASS，是否接受例外须用户裁决 |
| SKIP | 应检未检 | 必检项 SKIP → 总体不得 PASS；须补检或用户显式裁决 |
| N/A | 不适用 | 须写明依据（如新建家族无既有入链页 → --no-inbound；无图页 geometry N/A） |

**总关闭条件**：全部必检项 PASS（或有用户裁决的例外记录）+ 家族/整站验收通过 + 人工确认项清单已交用户。脚本 exit 0 只证明其实际扫描范围，不等于总 PASS。

### 交付前逐项对照（禁凭印象判过）

汇总报告须逐条列出对照结果，每条附证据路径或 N/A 依据：

1. **对 spec.md**：范围与排除项逐项核（做了哪些页、明确不做的有没有被顺手做）；材料基线计数与实测一致；模式矩阵每页必检项都有结论；每条可测验收标准逐条给判据结果（命令+退出码+产物路径）。
2. **对 tasks.md**：全部票据逐票核 ID/依赖/输入/输出/验收项/证据路径；无证据的票不得标 done；prefactor 与切块脚本常量是否同步产物。
3. **未完成项**：单列清单（未做的票、未跑的检、未补的证据），不得混入 PASS。
4. **N/A 项**：逐条写依据（新建家族无旧页、无图页 geometry、无既有入链页 --no-inbound、expect.na 理由）。
5. **例外与人工待验证**：存量 FAIL、用户裁决接受的例外、断网/DLP 流量未实测、渲染终审须人工（WPS/浏览器）等，单列交用户，不得记为已验证。
6. **INFO/WARN 逐项裁决**：脚本输出的每条 INFO（新增节/未匹配候选节/重复节标题/重复节 id/未闭合 h2/全候选含 stub 标记/节前内容不一致/新增链接）与 `audit_iframe_overflow.py --require-pages` 的每条 WARN（页存在但无 iframe）须逐条记录裁决结论与依据（属规格允许的新增、属预期母页 stub、须回改 HTML、该页本应含产物等），汇总「待人工裁决 INFO: N」/「待人工裁决 WARN: N」未清零前不得记总 PASS。

### 模式证据矩阵（必检项）

| 模式 | archify 四门+sha | 测高+灰条 | 双轨截图 | fidelity/锚点 | 家族并集+index | 备注 |
|---|---|---|---|---|---|---|
| 新建单页（有图） | 必检 | 必检 | 必检 | N/A（无旧版） | N/A（无家族） | 单页无 index 时 --require-index 不加 |
| 新建单页（无图） | N/A | N/A | shell 轨必检 | N/A | N/A | geometry N/A |
| 重建 | 必检 | 必检 | 必检 | 必检（--require-baseline） | 站点交付必检 | 旧版基线先核实 |
| 拆分家族（既有页） | 每图必检 | 每 iframe 必检 | 每页必检 | 家族块级必检（fidelity_check.py --family） | 必检（--require-index + 完整 expect） | 旧整页 vs 母页+子页并集逐节比对，禁拿母页整页对旧版（stub 化必然 DIFF）；新建子页须 --new-page 声明 |
| 拆分家族（新文档新建） | 每图必检 | 每 iframe 必检 | 每页必检 | N/A（无旧页）；家族对源材料完整性必检 | 必检（--require-index + 完整 expect） | 内容基线=用户源材料；入链无既有页时 --no-inbound 显式 N/A |
| 双图页 | 每 artifact 独立必检 | 每 iframe 独立必检 | 必检 | 按所属模式 | 按所属模式 | 第二 iframe 独立 CSS 类 |
| 单文件静态 | N/A（不走 iframe） | N/A | 合成页必检 | 按所属模式 | 按所属模式 | 不声称保留 archify 交互/字节完整性，验证移植后合成页 |

### 脚本退出码口径

- `wrap_up_scan.py`：重建必带 `--require-baseline`，家族/站点交付必带 `--require-index`；新建页（含拆分子页）须逐个 `--new-page` 声明，未声明的基线缺失按 problem。基线源本身先验有效性（`--baseline-dir` 须存在且是目录，`--git-ref` 须能解析为提交），无效即 problem，`--new-page` 不豁免；带任一必检声明时扫描到 0 个页面也判 problem（防 `--pages-glob` 拼错/排除全部页后空扫描判 PASS）。其余未声明的 SKIP 须人工判 N/A 依据。**渲染期自动加载型外联**扫描覆盖页面 + `archify-*` artifact + `index.html`：`script/img/link/iframe/source/embed/video/audio/object/input/track/base` 与 SVG `image/use/feImage` 的 `src/href/data/poster/srcset/imagesrcset/xlink:href`、`iframe srcdoc` 内嵌 HTML（递归，深度上限 4，超限记 problem 不静默）、`meta http-equiv=refresh` 的 url、`<style>` 块与 `style` 属性内 CSS `url()`/`@import` 的远程值（`http`/`https`/协议相对 `//`，@import 按 URL 去重故无尾分号不双计）均记 problem；`<a href>` 文本链接、`link` 的**纯**元数据 rel（canonical/alternate/author/license/help/search/prev/next/bookmark；混合 rel 如 `canonical stylesheet` 仍计，`alternate stylesheet` 例外豁免）、HTML 注释、`pre`/`code` 内示例文本、`template` 子树、`data:`/`blob:`/`file:`/相对路径不计（完整口径与 JS 动态请求已知边界见 offline-env.md「URL 分类口径」）。h2 锚点序列、锚点断链、index 收录与 archify iframe 提取均复用 `fidelity_check` 解析器（`scan_src`/`anchor_links`/`html_targets`/`iframe_srcs`/`link_path`）：属性顺序、单/双/无引号、实体均覆盖，注释与 template 内 h2/id/href/iframe 不计——旧正则只认 `<h2 id="sNN"` 首属性双引号会让两侧同为空而 `ids_match` 静默判真，只认双引号 href/iframe 会漏检单引号断锚与单引号 iframe 目标缺失、把注释内 href 误判断链。跨页锚点与 archify iframe 目标页判定走 **`link_path`（剥 fragment → `unquote` → 剥 query）+ 大小写不敏感 `.html` 后缀**（`a.html?x=1#s01`、`a.html%3Fx=1#s01`、`a.HTML#s01` 都是真实深链，`archify-x.html?v=1`/`#f`/`.HTML` 不得逃过目标存在性检查，与 `html_targets`/`hrefs_family` 同口径；先剥 query 后 unquote 会让编码 query 整条漏判）；外链/锚点断链/index 断链/iframe 目标四条存在性检查路径**同口径按归一后真实路径查**（`my%20page.html#s01` 指向实存 `my page.html` 不得误报；`a.html%3Fx=1` 解码后为 `a.html?x=1`，无此文件即报断链，不得静默跳过）。
- `family_review_checks.py`：家族复核必给 `--expect` 且完整——每页 `ids`、每子页 `content_sections`、每页 `fig`/`artifact`/`doclist_count`；本页每个 h2 须登记进 `content_sections`（子页）或 `stub_sections`（母页）。不适用项须在该页 `na` 字典显式声明（键=检查名或节 id，值=非空理由），缺期望值又缺 na 理由记必检 SKIP；空 `{}`、字段类型非法、na 键拼错、`na` 不是字典（含 `[]`/`false`/`0`/`""` 等假值）、`--expect` 文件缺失或 JSON 非法、页面缺 `<body>…</body>` 边界同样记必检 SKIP。类型非法的 expect 字段校验后即删除（消毒），下游按「缺期望值」处理，不得拿非法值继续运算。h2 节 id、节块切分、id 存在性、href/iframe 提取直接复用 `fidelity_check` 解析器（`scan_src`/`snn_ids`/`all_section_ids`/`anchor_links`/`iframe_srcs`/`class_hrefs`，同目录 sibling import），口径真正一致：属性顺序、单/双/无引号、实体均覆盖，**注释/script/template 内的 h2 与 id 不计**；`svg` **渲染**——其 `a[href]` 与 id 照收，但不计章节 h2（否则「整节被注释掉」仍判内容无丢失 PASS、`data-id`/注释里的 id 冒充锚点存在、注释内 href 假断链、单引号 href/iframe 漏检）。章节覆盖必检认**全部** h2 id（不限 sNN），非 sNN 节同样须登记或给 na 理由。结构检查（导航 chips/入链/doclist/figcap/iframe/深链/标签平衡）用剥注释后的文本；**节内容启发式（`sections()` 内部）与全页 table/pre 分布再剥 `template`/`svg` 等不渲染子树**（`strip_hidden`）——template 内 h2 不计章节后不再充当节边界，其 table/pre/长文本会并入前一真实节，使真实渲染内容不足的子页误判内容无丢失 PASS，且与 `fidelity_check.section_text` 口径分裂；secret/远程字体/裸 assets 扫描仍用原始全文，不得因剥注释而漏检。标签平衡含 `h2`（未闭合 h2 兜底）。secret 命中**只输出数量与行号**，且 `log()` 出口统一脱敏——清单逐字输出、深链 href、N/A 理由等任何含令牌原文的行替换为 `[REDACTED]`，stdout 与 `--out` 报告均不得出现原文；令牌边界用 ASCII 字母数字 lookbehind 而非 `\b`（`\b` 在令牌紧贴中文时不成立，会同时漏检与脱敏失效）。无既有入链页时显式 `--no-inbound` 声明 N/A；必检 SKIP → exit 1。
- `fidelity_check.py`：整页重建用 `<old> <new> --href-multiset`；拆分家族用 `<old> <母页> --family 子页... [--href-multiset]`，按 h2 标题逐节比对旧整页与家族并集。h2 与 `a[href]` 用 HTMLParser 提取（属性顺序、单双引号、字符实体、无 id 的 h2 均覆盖），跳过块按标签栈跟踪深度（嵌套同名标签不提前结束跳过）。**旧页或家族识别到 0 个 h2 判 FAIL，不得空扫描通过**；整页模式旧页纯文本为空同样判 DIFF。同名节按**多重集消费**候选：先找文本精确相等且未被消费者，无则优先取不含 stub 标记的全文块再取最长；一个候选只能抵扣一个旧节，**份数不守恒判 MISSING**（重复同名同文节少一份不得静默判过）。节块**延伸到下一个 h2**（末节到文件尾），不在壳层起点截断——截断会让壳层边界之后到下一 h2 之间的正文落在所有比对块之外，两侧同结构时删除该段仍判 IDENTICAL（静默丢失）；壳层子树（`nav`/`footer`/`div.pagenav`）文本改由 `section_text` 跳过，壳层之后的正文保留比对。`template` 子树**不渲染**，其内 h2、`a[href]`、元素 id 一律不计；`svg` 子树**渲染**，其 `a[href]` 与元素 id 照收（svg 内 `<a>` 是真实链接、id 可被 `#frag` 定位），但不计章节 h2，h2 标题文本也不吸收 svg/script/style 内文本（无障碍 `<title>` 非可见正文）；未闭合 h2 按下一 h2 起点或文件尾强制闭合收录并列 INFO，不静默丢弃整节。节标题须保留（id 可重编号），家族内锚点按**目标页**标题归一（resolve() 路径查表、tgt 走 `link_path`：剥 fragment → unquote → 剥 query、fragment 先 unquote）；只判旧链接丢失为差异。首节之前的正文比对旧页 vs 母页，不一致列 INFO（**子页节前属壳层，不参与比对**）。新增导航/深链、新增节、同标题多余全文块（仅**母页**含 stub 标记的剩余免列，子页含标记的多余块仍列）、同页重复 h2 标题（含无 id）、重复节 id（归一取首个，浏览器 `#frag` 语义）、未闭合 h2、全候选含 stub 标记、节前内容不一致列 INFO，末尾汇总「待人工裁决 INFO: N」；**exit 0 只证明机械检查通过，每条 INFO 须按 §7 逐条裁决并记录依据后才可关闭**。节标题改写或家族内无同名节 → DIFF/MISSING，exit 1。**固有限制**：svg 子树可见文本（`<text>` 等）不参与纯文本比对（剥文本时整体跳过 svg，与 a[href]/id 照收口径不同），svg 内文字增删须靠 check_svg_geometry.py 与截图目视兜底；未闭合的 skip-class/`svg`/`template` 块会吞掉其后正文与 h2（畸形 HTML），两侧同畸形时删除静默，须靠 family_review_checks.py 标签平衡与 `snn_ids==chips` 兜底。`strip_hidden()` 另给按原始标签计数的检查（family 节内容启发式）提供渲染后 HTML，与 a[href]/id 照收的 `scan_src` 口径不同。
- `measure_iframe_height.sh`：`graybar=unknown`（iframe 合成盲区）不得判 PASS，须换第三上下文或人工目视补证。exit 94 = 未获用户渲染授权（闸门），不得自行设 env 绕过。
- `audit_iframe_overflow.py`：交付必检带 `--require-pages`——指定页不存在或 `--glob` 零匹配记 ERROR 并 exit 1，不得空扫描判过；未声明时只 SKIP 且 exit 0，须人工确认是漏检还是 N/A。「页存在但无 iframe」在必检下记 WARN（不改 exit code），汇总「待人工裁决 WARN: N」须按 §7 第 6 条逐条裁决。结果提取取**最后一个** `<div id="p">…</div>`（最终 DOM 状态）并实体解码，**不用宽松 `RESULT::([^<]+)`**（wrapper 脚本源码含该字面量会误匹配脚本碎片）；NO_ACCESS/PENDING 显式归因（不输出脚本碎片），畸形 FRAME 行（缺键/非数值/无 `=` 分隔）降级 ERROR 不崩溃。
- **渲染前提（三个 Chrome 脚本 + 手动截图一律适用）**：禁直开本地文件——零信任 `file_send_limit` 的触发点是「审计浏览器打开本地文件」这一动作，与外联无关，代理黑洞/隔离 profile/裁剪导出/去跨源 flag 均零效果。一律经 `loopback_serve` 回环 HTTP 供页（供页根=页面与 artifact 共同父目录，bypass 只窄化放行自己的随机端口），批次经 `dlp_watch.py` 执行并核查日志零可归因新增，命中即 exit 1 停批、日志不可读拒绝渲染；闸门 `ARCHIFY_RENDER_APPROVED=1` 须用户显式设置，agent 与看门狗均不得自行授予。取证日志 tee 到 `<交付根>/_review/`（env-config.md），**须先 `set -o pipefail` 再管道并核对退出码**——普通管道返回 tee 的 0，会把看门狗 STOP 吞成成功。**无该日志不得宣称满足「渲染不告警」前提**；样本级实证不外推，管控意图争点须安全团队裁定。详见 offline-env.md。
- 家族「内容无丢失」的 family_review_checks.py 检查是节结构/长度启发式，**不能替代** fidelity_check.py 逐字比对与 HEAD 内容包含审计；两者都跑才关闭该项。
- 脚本口径回归自检：`python3 <skill-dir>/scripts/selfcheck.py`（正反例断言退出码与报告内容，用例数见脚本输出；改上述脚本后必跑）。

## 8. 产物路径

规格/任务/证据落 `<交付根>/_spec/`，验证截图与报告落 `<交付根>/_review/`（路径唯一真源 env-config.md）。量化脚本默认把报告写在扫描根目录，交付时须显式 `--out <交付根>/_review/<name>.json|txt` 归档，散落在扫描根不算已归档。人工确认前禁清理；确认后清理口径以 SKILL.md「输出目录与清理」为准。
