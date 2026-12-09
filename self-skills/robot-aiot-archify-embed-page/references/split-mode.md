# 拆分模式：长章拆概览+子页家族 / 新文档新建家族

适用：既有单页过长需拆分，或新文档体量≈整章需新建子页家族。实测来源：LLMentor-handbook ch19 拆分（用户「太长了，可以拆分出两个」）与 ch13 家族新建（14 篇 AgentScope 文档）。新建/重建模式走 SKILL.md 与 rebuild-mode.md；本文件是拆分场景的完整约束，与 rebuild-mode.md 叠加生效（verbatim/sha/assets/量化验收同样适用）。

## 1. 触发与决策（question 让用户拍板，不自行定粒度）

两条路径：

- **新建家族**：新文档体量≈整章 → 母页保留概述 + 新建 N 个子页。选项给「两子页（推荐）/单子页/原地扩充」。
- **拆概览+子页**：既有单页过长 → 母页压 stub + 内容搬子页。

决策依据可量化：字符数 / 篇数 / 自然语义边界（如 LangChain|LangGraph 分界）/ 全站入链盘点。question 至少覆盖三个决策点：① 子页数与切分边界；② 母页 stub vs 删节（推荐 stub，入链不断）；③ 是否为子页新建 archify 图（助手可推荐不新建，用户拍板）。

## 2. 程序化 verbatim 切节（禁重打文字）

切块脚本放交付项目 `.scratch/`（过程性工具，不进 skill），核心纪律：

1. `re.split(r'(?=<div class="section">)')` 按节切原页 HTML，逐字搬运。
2. **切块前先把 body 截到 `<div class="pagenav">` 之前**——否则末块吞掉 pagenav/footer/`</body></html>`，搬进子页又留在母页，div 失衡 + 页尾重复（实测 ch19 概览 div 18/19）。
3. 执行前逐项核实脚本假设：日期常量、CSS 选择器正则（如 `.diagram-frame.frame-2`）、死代码行。
4. 执行输出三页 chars/ids/iframe 计数，供验收比对。
5. **脚本是再生真源**：定高/结构改动必须同步脚本常量（实测高度 1880→1920 改了产物没改脚本，重跑会回退）。

## 3. 母页 stub 与锚点

- 母页被搬走的节压 stub：保留 `<h2 id="sNN">` 原标题 + 1–2 句摘要 + 「完整内容见 ChX-N」深链。**母页全部原 id 保留**，跨页入链（如 ch20→ch19.html#s02）不断。
- 母页保留节（知识地图/学习路径/文档清单）不动。
- 子页锚点从 s01 重新编号（ch19-2 的 s01 = 原 s05）；子页 anchor-chips 与新 id 一一对应。
- 节间引用改跨页深链：原「（见第 06 节）」→ `ch19-2.html#s02`。

## 4. 图号惯例

- **母页 = 图 X-0，子页 = 图 X-1..N**。拆分时母页原图号让位（19-1→19-0）。
- 改号前 grep 全站确认引用范围才动。
- 回查既有家族有无重复图号遗留（实测 ch13 母页与 ch13-1 都叫「图 13-1」，两张不同的图——早期未确立惯例的遗留，发现即报用户）。

## 5. 家族导航与 index

- 子页 topnav：brand + 页名 + 目录 / ← 本章首页 / 下一页 →；末页 pagenav 指向下一章；eyebrow「Chapter X · 主题 · Step NN/MM」。
- 母页：topnav 加增量入口，s01 加学习路径卡（链子页），相关节加交叉深链，doclist 扩充收录新篇。
- index 导航页：章卡改家族样式「CHX · 概览+N 细节页」+ 子页编号链接行；统计篇数同步。改卡用 `assert count==1` 精确替换。index 是 assets 禁令唯一例外（导航页自身 + assets/style.css，存量不阻塞）。

## 6. 拆分专属验收（替换逐页相等口径）

- **外链守恒改家族并集**：`fam_root = re.sub(r'-\d+$', '', page)`，家族 = 根页 + 同名 `-N` 子页；外链在家族内不丢失即通过。逐页 href 条数相等会误报（拆分把外链搬子页，母页归零属正确行为）。
- 文件名变更归一化：源文件改名（如加 ✅ 前缀）后旧 href 更新属正确行为，比对前归一化前缀；URL-encoded 链接先 `urllib.parse.unquote`（外链/锚点断链/index 断链三条存在性检查路径同口径）；跨页锚点与 archify iframe 目标页判定走 `link_path`（剥 fragment → `unquote` → 剥 query）+ 大小写不敏感 `.html` 后缀：`a.html?x=1#s01`、`a.html%3Fx=1#s01`、`a.HTML#s01`、`archify-x.html?v=1`/`#f` 均须参与断链/目标存在性判定（存在性按归一后真实路径查，实存目标不误报缺失）。
- **内容保真改家族块级比对**：`scripts/fidelity_check.py <旧整页> <母页> --family 子页1.html 子页2.html --href-multiset`。h2 与 `a[href]` 用 HTMLParser 提取（属性顺序、单双引号、字符实体、无 id 的 h2 均覆盖），跳过块按标签栈跟踪深度（嵌套同名标签不提前结束跳过）。按 h2 标题逐节比对旧整页与「母页+子页并集」，同名节按**多重集消费**候选：**先找文本精确相等且未被消费者**（子页新增更长同名节时不会误选），无精确匹配再优先取不含 `--stub-marker`（默认「完整内容见」，在剥标签后文本上匹配，内联标签拆开仍识别）的全文块、取最长者；**一个候选只能抵扣一个旧节，份数不守恒判 MISSING**（旧页重复同名同文节、新家族只保留一份时不得静默判过）。**旧页或家族识别到 0 个 h2 判 FAIL，不得空扫描通过**。节块**延伸到下一个 h2**（末节到文件尾），**不在壳层起点截断**——截断会让壳层边界之后到下一 h2 之间的正文落在所有比对块之外，两侧同结构时删除该段仍判 IDENTICAL（静默丢失）；壳层子树（`nav`/`footer`/`div.pagenav`）文本由 `section_text` 跳过，壳层之后的正文保留比对。`template` 子树**不渲染**（h2、`a[href]`、id 全不计）；`svg` 子树**渲染**（`a[href]` 与 id 照收，但不计章节 h2，h2 标题不吸收 svg/script/style 文本）；未闭合 h2 强制闭合收录并列 INFO，不静默丢弃整节。节标题须保留，id 可重编号（子页 s01 = 原 s05）。首节之前的正文比对旧页 vs 母页，不一致列 INFO（**子页节前属壳层，不参与比对**）。**禁拿母页整页对旧版跑整页相等**——母页 stub 化后必然 DIFF，不是回归。**节块边界须两侧一致**：doclist 等清单在旧页落某节内、在新家族落节外（或反之）会计入不同节文本而报 DIFF，须人工裁决或统一布局。
- 家族 href 口径：家族内锚点按**目标页**节标题归一（旧 `#s05` == 新 `ch19-2.html#s01`；目标页按 `resolve()` 绝对路径查表，旧页与家族页同名时不串表，tgt 走 `link_path`（剥 fragment → `unquote` → 剥 query）、fragment 先 `unquote`），只判「旧链接丢失」为差异；新增家族导航/深链、新增节、同标题多余全文块（仅**母页**含 stub 标记的剩余免列，子页含标记的多余块仍列）、同页重复 h2 标题（含无 id；按标题归一无法区分指向，**恒列 INFO，不依赖 `--href-multiset`**）、重复节 id（归一取首个，浏览器 `#frag` 语义）、未闭合 h2、全部同名候选都含 stub 标记（无法自动选块）、首节前正文不一致列 INFO，末尾汇总「待人工裁决 INFO: N」，须按 task-flow.md §7 逐条裁决并记录依据后才可关闭。家族外链接两侧原样比对（相对路径前缀差异须人工裁决）。intentional miss 白名单（subtitle 重写/figcap 改号/外链改名/节间引用改深链）之外丢失 = 0。
- **新建家族（新文档，无旧页）**：旧版基线项记 N/A（依据：无既有页面），内容基线改为用户源材料，家族对源材料的章节覆盖与页面间链接仍必检；入链检查用 `--no-inbound` 显式 N/A。
- 结构校验：ids==chips、标签平衡（含 `h2`；缺 `<body>` 边界记必检 SKIP，不得空扫描判过）、assets 0、渲染期自动外联 0、深链全通。h2 节 id、节块切分、id 存在性与 href/iframe 提取复用 `fidelity_check` 解析器（`scan_src`/`snn_ids`/`all_section_ids`/`anchor_links`/`iframe_srcs`/`class_hrefs`）：属性顺序、单/双/无引号、实体均覆盖，**注释/script/template 内的 h2 与 id 不计**，`svg` **渲染**（`a[href]`/id 照收，不计章节 h2）；章节覆盖认全部 h2 id（不限 sNN）；否则整节被注释掉仍判内容 PASS、`data-id`/注释里的 id 冒充锚点存在、注释内 href 假断链、单引号 href/iframe 漏检；结构检查用剥注释后文本，**节内容启发式（`sections()` 内部）与全页 table/pre 分布再剥 `template`/`svg` 等不渲染子树**（`strip_hidden`，否则 template 内 table/长文本并入前一真实节，真实渲染内容不足的子页误判内容 PASS），secret/远程字体/裸 assets 扫描仍用原始全文。secret 命中只报数量与行号，且 `log()` 出口统一脱敏（清单/深链/N-A 理由含令牌原文一律替换 `[REDACTED]`），stdout 与 `--out` 报告均禁出现原文；令牌边界用 ASCII 字母数字 lookbehind 而非 `\b`（紧贴中文时 `\b` 不成立会漏检）。
- 其余按 rebuild-mode.md §6（sha/geometry/bottom）+ SKILL.md 第 5 步双轨验证。

executable：`scripts/wrap_up_scan.py`（家族并集口径内置；`--require-baseline` 下基线源无效或必检扫描零页面均判 problem，新建子页须逐个 `--new-page` 声明后记 SKIP；渲染期自动外联扫描覆盖页面+archify artifact+index）+ `scripts/fidelity_check.py ... --family ...`（家族块级保真）+ `scripts/family_review_checks.py <root> --pages 母页.html 子页... --expect expect.json`（ids==chips/规则合规/深链/标签平衡恒跑；锚点序列/内容分布/doclist 逐字并集/图号映射走 expect，每页 fig/artifact/doclist_count 与每个 h2 的章节登记必给，不适用项在该页 `na` 字典写非空理由，缺则必检 SKIP → exit 1；`--expect` 读取/解析失败、字段类型非法、`na` 非字典同样必检 SKIP；index 自身 assets 是唯一存量例外）+ `scripts/audit_iframe_overflow.py ... --require-pages`（交付必检：缺页/glob 零匹配判 ERROR exit 1；页存在但无 iframe 记 WARN 须逐条裁决；经 `loopback_serve` 回环 HTTP 供页 + 闸门 `ARCHIFY_RENDER_APPROVED=1` 须用户显式设置，批次经 `scripts/dlp_watch.py` 执行）。脚本口径回归自检：`scripts/selfcheck.py`。