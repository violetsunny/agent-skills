---
name: robot-aiot-archify-embed-page
description: "用 archify 出校验过的交互图、diagram-design 出 editorial 页面壳，以 iframe 原样嵌入合成完整知识页：保留 archify 全部交互（主题切换/动效/折叠/缩放/节点索引），页面壳含标题、副标题、信息卡与页脚。适用于把 docx/md 章节、知识体系、系统说明做成单页展示物，也适用于重建替换既有页面（verbatim 全内容移植+锚点保留+量化验收）与长章拆分（概览+子页家族，程序化切节+图号 X-0+家族并集验收）。执行第一动作是 precheck_deps.sh 校验两个基础 skill 与测高工具链，缺失自动安装。公司受限网络禁自动外联上传文件（依赖/字体下载安装允许，交付页渲染零自动加载外联，字体内嵌离线保真）。不适用于需要单文件自包含交付的场景（改走静态 SVG 移植路线，见 references/variants.md）。"
---

# Archify Embed Page

archify 出图（过完它自己的全部校验门）→ diagram-design 出页面壳 → archify 产物以 iframe 原样嵌入页面。两 skill 各干各的，不互相改写产物。

## 硬门（执行第一动作）

```bash
bash <skill-dir>/scripts/precheck_deps.sh
```

exit≠0 立即中止，不得降级、不得跳过。脚本校验 `~/.agents/skills/archify` 与 `~/.agents/skills/diagram-design`（缺失按 github 源自动安装后复检），以及测高工具链（Chrome、python3+PIL+numpy）。委派 subagent 执行本 skill 时，precheck 输出落盘 `_gen/precheck-robot-aiot-archify-embed-page.txt`。

## 任务流（precheck 通过后、材料提取前）

先读 `references/task-flow.md`：澄清缺失项 → 事实核实（只读，区分已核实/假设/用户决策）→ 交付规格 `_spec/spec.md` → 任务图 `_spec/tasks.md`（完整档）→ 逐票证据账 → 验收汇总。档位分轻量（单页新建低风险）与完整（重建/拆分/多页/双图/高风险单页），不由页数单独决定。验收四态 PASS/FAIL/SKIP/N/A：必检项 SKIP/unknown/证据缺失不得判总 PASS，N/A 须写依据，存量 FAIL 单独报不改写。模式证据矩阵与脚本退出码口径见该文件。

## 模式路由（先读再动手）

- **新建模式**（默认）：新目录两文件交付，页面壳=标题+信息卡+iframe+页脚。走下面主流程。
- **重建模式**：替换已被引用的既有页面（原地覆盖、全章 verbatim 移植、锚点保留、量化验收）。先读 `references/rebuild-mode.md` 再动手，主流程第 3/5/6 步以该文件为准。
- **拆分模式**：长章拆概览+子页家族，或新文档体量≈整章新建家族。先读 `references/split-mode.md` 再动手，与重建模式约束叠加生效。
- **单文件自包含**：用户明确要求时不走 iframe，改走 `references/variants.md` 静态 SVG 移植路线。
- **公司受限网络**：禁任何自动外联**上传**文件；依赖与字体的下载类自动安装允许（precheck git clone/npx、embed_fonts.py urllib）。交付页渲染期自动加载型外联必须为 0。**任何 Chrome 渲染（含手动截图）禁直开本地文件**——零信任 `file_send_limit` 的触发点是「审计浏览器打开本地文件」这一动作，与是否外联无关，代理黑洞对它零效果；一律经 `scripts/loopback_serve.py` 回环 HTTP 供页，批次经 `scripts/dlp_watch.py` 执行并核查日志零可归因新增，且须用户显式设 `ARCHIFY_RENDER_APPROVED=1`（agent 不得自行设置，看门狗也不自行授予）。字体保真、断网参数、告警机制与证据边界见 `references/offline-env.md`。**用本 skill 渲染项目页时，项目自有渲染脚本若把 Chrome profile 建在受监控源码树内（如 `<repo>/validation/_chrome-*`）须先只读诊断、把候选改造交用户裁决，获授权后才改造再渲染**：profile 移系统临时目录（保留隔离 + `TemporaryDirectory` 自动清理）或去 `--user-data-dir` 用默认 profile，交付内容仍回环供页、监控可见性不变；是否属规避须安全团队裁定，agent 不得自称合规。改后必经 `dlp_watch.py` 实测、命中即停批不宣称成功。诊断 / 候选改造 / 不变量 / 验证 / 禁令见 offline-env.md「项目渲染脚本诊断与候选改造」。

## 路线边界

- iframe 内是 archify 原生配色与交互；页面壳是 diagram-design tokens。两者只做到**近似统一**（同为 light 或同为 dark），不做像素级统一。
- 交付为**两文件**：页面 html + 同目录 archify 产物 html。iframe 用相对路径 src，移动目录必须整目录移动；**单独移动/复制页面壳做对照或验证必断 iframe**（破图灰框易误判为其他缺陷），临时对照文件放页面同目录。

## 流程

### 1. 材料提取

docx 用 `textutil -convert txt -output <tmp> <file.docx>`；md 直接读。定位目标章节起止行，截取章节全文作为图与卡片的内容源。禁止凭记忆补内容。重建模式另做旧版清点（rebuild-mode.md 第 1 节）。

网页剪藏源另做保真处理（rebuild-mode.md §2 有完整配方）：噪声清洗（BOM/零宽/语言标签/卡片预览/UI 噪声图/CDN 图占位，脚本 `scripts/clean_export_md.py`）；控制字符防误删——`strip(" \t")` 不用默认 strip（U+001F 分隔符会被吃掉）；真实 apiKey 一律脱敏后逐字注入（HTML 转义，脚本 `scripts/inject_code_blocks.py` + blocks.json 行号表）；源文自相矛盾不自行裁决，写 challenge/callout 标注分歧。

### 2. archify 出图

按 archify SKILL.md 原生流程：选 type → 写 candidate.json（`meta.locale` 跟随材料语言）→ `finalize <type>` 过 validate/deliver/check/browser-check 四门。非零退出不是成功，按 archify 修复流程处理。

**browser-check 门不在本 skill 闸门与看门狗覆盖范围内**：archify 的 `visual-check-browser.mjs` 用 `pathToFileURL(artifactPath)` 以本地文件协议直开产物（外部 skill 只读，**禁改**），不经 `loopback_serve` 回环供页、不查 `ARCHIFY_RENDER_APPROVED`。故跑 `finalize` 前须向用户显式说明该门会直开本地文件（即 `file_send_limit` 触发点）并取得授权，且整条 `finalize` 命令经 `dlp_watch.py --marker <交付目录名> -- ...` 执行以核查告警；未授权或未包裹时该门记**「未覆盖」**，不得宣称零告警。`type=explainer` 且未显式要求 browser-check 时 archify 不启浏览器（`finalize.mjs:1019` 的 `needsBrowser = type !== 'explainer' || browserCheck`），可避开该触发点。**反面同样须记**：`tree`/`workflow`/`architecture` 等**非 explainer 类型即使不加 `--browser-check` 也必启浏览器**（同一表达式），故**省略该 flag 不能避开触发点**，只有 `type=explainer` 且未显式要求时才不启。另有独立 `archify browser-check <artifact> [--out-dir DIR]` 命令同样直开本地文件、同样不查闸门，`--out-dir` 可把回执重定向出产物目录（`browser-evidence.mjs:156`）。

**嵌入场景选型与预检先读 `references/archify-gate-fixes.md`**：优先 workflow/architecture；tree 在 3.2.0 下视口拉伸禁默认用于嵌入；dataflow 异常高画布回落 workflow；timeline 强制 ISO 日期=编造陷阱；return/error 边不写 route；col≤5、canvas≤1240 写 candidate 前预检。

产物放交付目录的 `archify-source/` 子目录（candidate.json、<slug>.html、各 receipt 都在内）。双图页 candidate 命名 `candidate-<slug>.json` 防互覆。

### 3. 页面壳

以 `templates/iframe-page.html` 为骨架（diagram-design full editorial：衬线标题、无衬线正文、信息卡、页脚；默认系统字体栈零外联，品牌字体用 `scripts/embed_fonts.py` 内嵌）。tokens 用 diagram-design 默认或用户指定品牌；信息卡 3–4 张，宽度不等（如 `1.1fr 1fr 0.9fr 0.9fr`），内容全部取自材料原文，禁止编造。

全内容 shell（全章逐字移植+节锚点+组件族）是重建模式标准形态，见 rebuild-mode.md。

### 4. iframe 嵌入与定高

1. 把 archify 产物 html 复制到页面同目录，**复制即核 sha256 与源一致**。
2. 定 iframe 内宽：**禁公式推算**（旧「容器宽−边框=1198」口径已证伪——body/container padding 都减内宽，本模板窗口 1200 下实为 1134）。用探针在真实页面上下文读 `iframe.clientWidth`（临时 wrapper 复刻 shell 的 padding/container，或在页面临时副本注入探针）。
3. 测内容真实高度（饱和 scrollHeight 法）：

   ```bash
   # 闸门 env 须由用户显式设置（agent 不得自行设置）；渲染批次一律经看门狗执行
   python3 <skill-dir>/scripts/dlp_watch.py --marker <交付目录名> -- \
     bash <skill-dir>/scripts/measure_iframe_height.sh <archify-html> <内宽> 24000 <交付目录>/_review/measure-<slug>.png
   ```

   脚本用 wrapper iframe 读 scrollHeight，从矮壳高向上扫取最后溢出值作内容估计，建议高度=估计+2（vh 联动跳档自动迭代）；再自动做高窗口（≥12000）wrapper 截图 + 右缘灰条扫描验证，有滚动条自动加高重验。输出 `content_height` 与 `suggested_height`。wrapper 与 artifact 经**同一回环端口同源供页**（Chrome 不打开本地文件），故 `contentDocument` 直读、无跨源本地读 flag；wrapper 副本由 `probe_copy` 写**独立临时目录**（`_probe-height-*`/`_probe-verify-*`，不落交付目录），经 `/__probe__/` 前缀同源供给，用后即删；iframe src 用 `rel_src` 的根相对 URL，供页根由 `serve_root_for` 按页内 `../` 层数上扩（细则见 offline-env.md）。
4. exit 93 = 须人工裁决：tree 100vh 拉伸 → 改 workflow 重出图；**不饱和 reader-area 类**（scrollH=壳高+常数，加高溢出不变）→ 禁改 height，报用户按现状交付。禁止拍脑袋定高。exit 94 = 未获用户渲染授权（闸门），不得自行设 env 绕过。
5. 填入模板 `{{IFRAME_HEIGHT}}`。sequence 类 100vh 居中产物用 harness 读 scrollHeight（gate-fixes.md）。拆分脚本是再生真源：定高改动须同步脚本常量（split-mode.md §2）。

### 5. 验证（双轨，不依赖 headless iframe 合成）

headless 对 iframe 的合成行为随 Chrome 版本变化（实测结论反转过两次），整页截图里 iframe 区域可能空白——**不得把整页截图当 iframe 内容的唯一判据**。双轨：

**两轨的手动 Chrome 命令同样禁直开本地文件**（否则触发零信任 `file_send_limit`）：供页根用 `loopback_serve.serve_root_for(<页面>)`（按页内 `../` 层数上扩，非固定共同父目录），需 wrapper 探针时用 `probe_copy(prefix, html)` 写独立临时目录并传 `local_server(root, probe_dir=...)`，URL 用 `page_url(port, name)`（探针页名为 `PROBE_PREFIX + 副本名`），参数用 `chrome_args(w, h, budget, bypass=f"127.0.0.1:{port}")`，整批经 `dlp_watch.py` 执行；闸门 env 须用户显式设置。**同样禁把 `--user-data-dir` 指向仓库/交付目录内**——profile 落受监控源码目录内时其内部文件被判审计（2026-12-09 18:08 实证）；触发是路径依赖，仓库外临时 profile 单样本实测零审计（2026-12-10），但是否切换须用户裁决 + 安全团队裁定。不设该参数即用默认 profile。

1. **artifact 单独渲染**：按 iframe 精确尺寸（内宽×定高）单独截图产物，Read 目视验图语义与节点索引完整。
2. **shell 分段 crop**：整页截图（宽=容器宽，`--virtual-time-budget=6000` + offline-env.md 断网参数全套）后裁非 iframe 区段切片，目视验排版、cards/footer 在 container 内。长页必须分段切片，不许只看缩略整页。

截图存 `<交付目录>/_review/`。偶发空白渲染（仅滚动条边缘带）重试；bottom 触画布边加大 `--window-size` 重拍。分段切片相邻 band 重叠裁切保证整页覆盖；**band 没拍到组件主体只能报「覆盖缺口」补裁，不能猜 PASS/FAIL**。滚动条判定用右缘灰条像素扫描（客观判据，测高脚本已内置高窗口第三上下文验证），不靠目视。重建/拆分模式另过 rebuild-mode.md §6 量化验收（锚点/外链家族并集/assets/sha/geometry/bottom/HEAD 内容包含审计）。几何扫描 exit 0 不等于视觉通过，须与截图联合判定。委派目视复核 subagent 时：清单化（A–H 项）+ 报告落盘 + 回复 ≤15 行 + 修复后闭环补记。

量化验收脚本入口（均在 `scripts/`，输出默认落扫描根目录，交付时须 `--out` 归档到 `<交付根>/_review/`，路径真源见 `env-config.md`）。脚本 exit 0 只证明其实际扫描范围，总 PASS 须按 `references/task-flow.md` 四态协议汇总（必检 SKIP/unknown 不得判过，graybar=unknown 须补证）：

```bash
python3 <skill-dir>/scripts/wrap_up_scan.py <root> [--require-baseline] [--require-index] [--new-page NAME]...  # 全站一致性：锚点/家族并集/assets/渲染期自动外联/sha receipt/geometry/index，problems 非空 exit 1；重建必带 --require-baseline，家族/站点必带 --require-index（必检 SKIP 升级为 problem）；基线源无效（--baseline-dir 不存在/--git-ref 不可解析）与必检下零页面同样判 problem，--new-page 不豁免基线源；新建页（含拆分子页）须逐个 --new-page 声明，否则基线缺失也升级为 problem；自动外联扫描覆盖页面+archify artifact+index（HTMLParser 扫 script/img/link/iframe/base 与 SVG image/use/feImage 的 src/href/data/poster/srcset/imagesrcset/xlink:href、srcdoc 递归（深度上限 4，超限记 problem）、meta refresh、style 块与 style 属性内 CSS url()/@import 的远程值（按 URL 去重）），<a href> 文本链接、link 纯元数据 rel（混合 rel 仍计、alternate stylesheet 豁免）与注释/pre-code 示例/template 子树不计；完整清单与 JS 动态请求边界见 offline-env.md
python3 <skill-dir>/scripts/check_svg_geometry.py <root> --include-artifacts   # SVG 遮盖/箭头埋入
python3 <skill-dir>/scripts/fidelity_check.py <old> <new> --href-multiset      # 整页 verbatim 文本 + 链接多重集（旧页纯文本为空判 DIFF）
python3 <skill-dir>/scripts/fidelity_check.py <old> <母页> --family 子页... [--href-multiset]  # 拆分家族块级保真：HTMLParser 取 h2/href，按标题逐节多重集消费比对旧整页与家族并集（禁拿 stub 化母页整页对旧版）；节块延伸到下一 h2（不在壳层起点截断），template 不渲染（h2/a/id 全不计）、svg 渲染（a/id 照收但不计章节 h2）；零节判 FAIL、份数不守恒判 MISSING、重复节标题/重复节 id/未闭合 h2 恒列 INFO；exit 0 后每条 INFO 仍须逐条裁决
python3 <skill-dir>/scripts/audit_iframe_overflow.py [页面...] [--require-pages] [--serve-root DIR]  # 既有页 iframe 溢出批量审计（建议值须按测高 .sh 复测定高）；交付必检带 --require-pages，缺页/glob 零匹配判 ERROR exit 1；页存在但无 iframe **仅 --require-pages 必检模式**记 [WARN] 并单列「待人工裁决 WARN: N」（不改 exit code，须逐条人工裁决），未声明必检时只打印「无 iframe」不计数；回环供页 + 闸门，须用户设 ARCHIFY_RENDER_APPROVED=1 并经 dlp_watch.py 执行；供页根缺省按页内 ../ 上扩，嵌套 iframe 内部的 ../ 须 --serve-root DIR 显式指定
python3 <skill-dir>/scripts/measure_shell_bottoms.py <root> [--offline --baseline <json>]  # 整页 bottom / 离线比对；回环供页 + 闸门，须用户设 ARCHIFY_RENDER_APPROVED=1 并经 dlp_watch.py 执行（基线与离线两遍同口径）
python3 <skill-dir>/scripts/dlp_watch.py [--marker 路径片段]... -- <渲染命令...>  # 零信任看门狗：跑前快照两份客户端日志→跑后比对新增→按路径归因（排除用户自己 Chrome 的背景噪声）→命中即打印证据 exit 1 停批；日志不可读拒绝渲染；轮转（inode 变更）/原地重写/末行原地重写/事件块超长截断致增量无法完整核验时同样 exit 1（即使尾部零告警）；ES 多行 JSON 先聚事件块再归一 \/ 斜杠匹配路径，基线末行是事件头时保留头作块上下文（否则跨基线告警漏检）；缺省归因标记 _probe-（探针副本）+ _chrome-（渲染 profile）始终生效，--marker 只追加范围禁空串，故批次必须串行；不自行授予闸门 env；--selfcheck 仅在 -- 之前生效（-- 之后同名参数属子命令原样透传）；日志路径可用 ZT_ES_LOG/ZT_ZS_LOG 覆盖
python3 <skill-dir>/scripts/family_review_checks.py <root> --pages 母页 子页... --expect expect.json [--no-inbound]  # 拆分家族独立复核；必检 SKIP（缺 expect/expect 读取解析失败/每页 ids/每子页 content_sections/每页 fig+artifact+doclist_count/章节覆盖遗漏/字段类型非法/na 非字典/缺 body 边界/缺导航/缺入链且未声明 --no-inbound）exit 1；不适用项须在该页 na 字典写非空理由，缺期望值又缺理由不得静默判 N/A；节/锚点/id/href/iframe 复用 fidelity_check 同一解析器（注释内整节与 data-id 不冒充存在，svg 渲染 a/id 照收但不计章节 h2，章节覆盖认全部 h2 id 不限 sNN）；节内容启发式与全页 table/pre 分布再剥 template/svg 不渲染子树（防 template 内 table/长文本冒充真实节内容判 PASS）；secret 命中只输出数量与行号，log() 出口统一脱敏，stdout 与 --out 禁出现令牌原文
python3 <skill-dir>/scripts/selfcheck.py   # 上述脚本口径回归自检（正反例断言退出码与报告内容，用例数见脚本输出）；改脚本后必跑
```

### 6. 交付说明

回复给：页面链接、archify 源产物链接、artifact sha256 前 8 位、iframe 定高与 content_height、验收清单（人工核对卡片文字与原文、iframe 交互可用）、已知边界（非单文件、近似统一、合成页不受 archify 校验门覆盖）。重建/拆分模式按 rebuild-mode.md / split-mode.md 汇报各项计数。

## 输出目录与清理

见 `env-config.md`（五类路径唯一真源）。用户指定交付目录时以用户为准，内部子目录结构不变。

清理纪律（**验收通过 + 人工确认后**才启动，未通过/未确认禁清理）：先列待清理清单（绝对路径 / 用途 / `git ls-files` 跟踪状态）交用户确认，再动手。**当前保守执行限制**（本 skill 自定的收紧口径，非用户裁决原意）：范围只含**未跟踪**的可再生验证/review 截图与临时对照副本，保留 py 脚本/html 探针副本/woff2 缓存；**已跟踪文件一律保留，禁 `git rm`**（仓库规则：`~/.agents/` 与 `agent-skills/` 只允许增改）。用户裁决 2026-12-04「验收通过后可删除旧文件」是删除许可的上位依据，本 skill 在其上额外收紧到未跟踪可再生副本，**不据此删** receipt/candidate/已跟踪文件；命中跟踪即跳过并显式报「保留（已跟踪）」；`archify-source/` 的 candidate 与 receipts 是图源真源，**禁整目录删除**；内容素材（assets/images）与验证截图严格区分。副本同步用增改覆盖（`rsync -a --exclude=...`），**禁默认 `--delete`**；确需删除须先列清单取得用户授权。用户另有裁决时以用户为准（可放宽上述保守限制）。批量重建后提交须精确暂存本次产物路径，防暂存区预存无关文件混入；**提交前 secret 扫描**（staged diff grep key 前缀；检测脚本自身禁用完整 key 作模式，防密钥扩散进新文件；命中只报数量与行号，禁把令牌原文写进报告）。

## 禁止

- 禁止改写 archify 产物 html 的任何字节（iframe 依赖其完整性；其内文本型 URL 永不 fetch，不是外联）。
- 禁止在页面壳里内联 archify 的 SVG/脚本（那是 variants.md 的静态路线）。
- 禁止跳过 finalize 直接用 candidate 渲染。
- 禁止 precheck 未过就开工。
- 禁止 shell 自动加载型外联（远程字体/css/js/img）；headless 验证禁止不带断网参数。