# 公司受限网络环境：零外联与离线保真

## 外联边界（用户裁决 2026-12-04）

- **允许**：依赖与字体的下载类自动安装（precheck_deps.sh 的 git clone/npx、embed_fonts.py 的 urllib 下载）——属 inbound 下载，非文件外发。
- **禁止**：任何自动外联**上传**文件（外发类操作）；交付页渲染期自动加载型外联（远程 font/css/js/img）必须为 0。
- 下文零信任坑针对浏览器渲染期的文件外发审计与交付页自动加载型外联，不否定安装类下载。

## 零信任 file_send_limit：真实触发点与修复（2026-12-09 日志实证，更正 2026-11-23 旧归因）

**触发点 = Chrome 被分类为审计浏览器（`isAuditBrowser result:1`）后「打开本地文件」这一动作。** 与是否外联无关，与文件内容/路径/体积无关（891B–4.17MB 样本全命中；非交付目录、无关项目同样命中；截图 PNG 被打开同样命中）。审计由零信任客户端自身上报（**不经 Chrome**），弹窗是**禁止性处置通知**（「不允许从公司电脑外传文件，此行为已被系统记录」），不是中性审计。

**旧归因已证伪**：2026-11-23 记的「Chrome 读本地文件 + 出站连接」把出站连接当成必要条件，错。下列各项对 file_send_limit **零效果**，不得宣称其能消除告警：

- 代理黑洞——只管网络层，本审计在文件/进程层。
- 隔离 profile + 禁扩展、裁剪 dump-dom 导出形状、去跨源本地读 flag——三项重设计后当天仍 727 次打开文件、301 条审计、301 次上报成功（HTTP 200）。

**修复 = 回环 HTTP 供页**（`scripts/loopback_serve.py`，三个渲染脚本共用，禁各自复制）：页面与 iframe 资源由仅绑定 `127.0.0.1` 的一次性静态服务（随机端口）经 HTTP 供给，Chrome 不再打开本地文件；文件读取发生在 python 进程，客户端对进程文件访问的可见性不变，**监控不被关闭、不被致盲**。wrapper 与 artifact 同源 → `contentDocument` 直读，**不再需要跨源本地读 flag**。外部出站仍代理黑洞封死。bypass 缺省 `<-loopback>`（连回环也走黑洞）。旧「只列本次端口」写法会替换掉该 token、恢复 Chromium **隐式回环例外**——放行全部回环地址（比必要更宽），**已废弃**。`<-loopback>;<addr>` 组合写法**已于 2026-12-10 受控实测确认可真正窄化**：本次端口可达、**另一个回环端口被黑洞吞掉**、外部出站仍封死（`fetch(mode:'no-cors')` 三目标判据，非目视），原「改错会吞掉自己供页端口」的担忧**已证伪**。**代码已按此收紧**（`chrome_args` 内统一输出 `<-loopback>;<本次端口>`，三个调用方仍只传 `bypass=f"127.0.0.1:{port}"`，selfcheck 用例 + 变异 ZT-2/ZT-30 锁定）；缺省 `<-loopback>`（不传 bypass）实测连自己的供页端口也加载不到（`--dump-dom` 空输出），故回环供页必须传 bypass。

供页根由 `serve_root_for(page)` 解析：按页面自身 `src`/`href` 里 `../` 的最大层数向上扩，覆盖上级目录资源（assets/字体/嵌套 iframe），否则回环供页返回 404 错误文档而浏览器视其为正常页 → 静默判过。路径先**百分号解码 + `posixpath` 归一**再数层，故 `assets/../../x`、`%2e%2e/x`、裸 `..` 同样计入（只认 `../` 前缀会漏扩根 → 资源 404 静默判过）。扩根**有上界（`MAX_UP=8`）且拒绝扩到文件系统根**：两者都会把整盘文件经回环暴露给任意本机进程，超限一律显式报错（三入口干净 exit 94，不抛 traceback），**不静默截断层数**（截断同样造成 404 静默判过），须改用 `--serve-root` 指定共同父目录。**嵌套 iframe 内部**的 `../` 不在扫描范围，须用 `audit_iframe_overflow.py --serve-root DIR` 显式指定。探针副本（`_probe-*` 前缀）由 `probe_copy` 写**独立临时目录**（`mkstemp` O_EXCL 随机名），经同一服务的 `/__probe__/` 前缀同源供给，用后即删——**不落交付目录**：固定名 `_probe-*-<pid>.html` 会覆盖并删除同名用户文件（数据丢失），交付目录只读时写入即失败，且副本会污染扫描发现契约。iframe src 用 `rel_src` 给出的**根相对 URL**（URL 编码 + HTML 转义），资源仍按 artifact 自身 URL 解析，故副本与 artifact 不同目录不再断裂相对资源。`rel_src` **两侧都 resolve**：`serve_root_for` 返回已 resolve 的根，而 `.sh` 入口用 `abspath`（不解析符号链接），macOS `/tmp`→`/private/tmp` 下跨命名空间算 relpath 会产出 `../../../../tmp/...`，浏览器归一后 404 错误文档被当正常页 → 测高/审计静默判过（2026-12-10 实测抓到并修复，selfcheck 符号链接用例 + 变异 ZT-29 锁定）。服务**禁目录列表、禁符号链接越界**（供页根可能是交付根甚至其上级）。**禁把待渲染文件搬进 Chrome profile 目录来规避审计。**

**Chrome profile 目录禁落仓库/交付目录内（2026-12-09 18:08 起日志实证）**：`--user-data-dir` 指向受监控源码目录时，Chrome 打开**自己的 profile 内部文件**（`Variations`、`Default/shared_proto_db/CURRENT`、`MANIFEST-000001`、`Session Storage`、`GPUCache/data_0`）同样被判 `file_send_limit`——实测 `/Users/kangll13/aiot/AIOTK/validation/_chrome-uke_ovpj/` 产生 371 行命中、18 点后 127 个审计块，而同一时段经回环供页的手册内容 **0 内容审计**。即回环供页只消除「打开待渲染内容」这一触发点，**不覆盖落在受监控目录内的 Chrome profile I/O**。**2026-12-10 10:16–10:19 复现（第二样本）**：项目渲染脚本把 profile 建在 `validation/_chrome-*` 内，~3 分钟会话产生 **117 个审计块，117/117 全是该 profile 内部文件**（GPUCache/Variations/History/各 LevelDB CURRENT+MANIFEST/Favicons/Local State），**内容文件 0**——再次确证触发点是 profile 落受监控源码树、与渲染内容无关，且**较长会话同样触发**（非仅短渲染）。

**触发是路径依赖，不是 profile I/O 本身（2026-12-10 对照实测）**：同一回环供页 fixture，唯一变量为是否设 `--user-data-dir`——默认 profile 与**仓库外**临时 profile（`/tmp/zt-verify3-*/t2profile`）两遍 **ES 新增均 0 行、0 审计块、0 profile 关键字命中**。故 18:08 事件的成因是 profile **落在受监控源码目录内**（`AIOTK/validation/`），而非「Chrome 读写自身 profile」这一动作普遍触发。**单样本边界**：新建 profile、单次短渲染，不外推为「仓库外 profile 长会话/多页批量必不触发」（18:08 那批是 127 块的较长会话）。

三个渲染脚本均**不设 `--user-data-dir`**（用默认 profile，实测增量 0），此设计由 selfcheck 静态守卫锁定；**禁把 profile 指向仓库/交付目录内**这条禁令不变。改为仓库外独立临时 profile 已有单样本零审计证据，但是否切换须用户裁决 + 安全团队裁定，未裁决禁改。看门狗缺省归因标记**已含 `_chrome-`**（渲染脚本一次性 profile 前缀），命中属**按设计正确捕获**，不得放宽或删除。

**2026-12-10 下午 Chrome 实测补充（9 批零可归因告警；触发条件仍未完全表征）**：批次 `test-run/zt-chrome-verify-20261210-133609/`（REPORT.md + 逐批取证日志 + ES 全量解析在该目录）。①本 skill 渲染链 6 批（iframe 溢出审计 / 嵌套探针读真实内宽 / 饱和测高 6 探针 + 高窗口截图 / bottoms 基线与离线两遍）在真实交付页 `AIOTK/raw/notes/jvm-diagram-pilot-20261119/b-iframe-embed/` 上全部 ES/ZS 零可归因新增——这是 bypass 收紧为组合形后**首次整页 Chrome 复测**；内宽实测 1119（窗口 1200，纵向滚动条占 15px），再次印证禁公式推算。②另 3 批故意以 `file://` 直开内容产物（archify `browser-check`，`visual-check-browser.mjs:486` `pathToFileURL` + `Page.navigate`，receipt 证明 4 视口 + light/dark 真实渲染非跳过）：产物分别在 `/tmp`、`agent-skills/test-run/`、**`AIOTK/raw`（受监控路径）**，三批 ES 新增均 0。③**监控范围事实**：全量解析 ES 日志得 1340 个 `file_send_limit` 块，被审计路径根只有 `AIOTK/raw`（1060）、`AIOTK/validation`（245）、`Downloads`（34）；**`java-code`/`agent-skills` 历史 0 命中**，故该仓库内的对照批**不构成「受监控源码树内」的有效证据**，不得据其推断路径无关性。④**内容文件确实会触发**：1340 块中 **AIOTK 内容文件 915 条**（`ch11.html`、`assets/style.css`、`handbook.js`、验证 PNG 等）、profile/探针 390 条，进程全为 Chrome；按日期内容告警自 11-17 持续到 **12-09（179 条）**，今日 0（今日 117 条全是 10:16 项目脚本那批的 profile 文件）。⑤故上文「触发点 = 打开本地文件」**有历史正例支持**，但今日 3 次 `file://` 直开（含受监控 `AIOTK/raw` 路径）**均未复现** → 该动作**不是已证实的充分条件**，触发条件**未完全表征**。未隔离变量：headless vs 交互式 Chrome、archify 硬化 flags、全新临时 profile vs 用户日常 profile、短会话（~8s）vs 长会话、单产物 vs 多页批量、网络可达 vs 断网。**不得据今日清洁样本宣称「`file://` 直开安全」或放宽本文任何禁令**——历史 915 条内容正例仍在，禁直开本地文件 / 回环供页 / 闸门 / 看门狗 / browser-check 记「未覆盖」等要求**原样保留**。⑥全量 1340 块解析后**截断块 0** → `BLOCK_MAX_LINES=200` 对真实日志足够（`TRUNC_SENTINEL` 分支由合成反例锁定，真实数据未触发）。

**证据边界**：样本级实证（受控合成样本 + 全站审计 + 多轮重复零可归因告警、几何等价），**不外推**为「所有文件所有场景必不触发」；也不能断言文件正文未外传（历史报告含截图引用）。管控意图争点须**安全团队裁定**，不由 agent 判定；若判属规避须停止渲染。

**工作前提（用户裁定）**：渲染不得触发零信任告警。批次一律经 `scripts/dlp_watch.py` 执行——跑前快照两份日志 → 跑后比对新增 → 按路径归因（排除用户自己 Chrome 的背景噪声）→ 命中即打印证据 exit 1 停批，后续批次不得继续；**日志不可读时拒绝渲染**，不静默放行。**增量无法完整核验时同样 exit 1**：轮转（inode 变更，新文件行数可能反而变多）、原地重写（旧内容非新内容前缀）、**末行原地重写**（新内容对应行不以基线末行为前缀，即非追加完成）、**事件块超长截断**（`BLOCK_MAX_LINES` 兜底可能把 `"file"` 路径行截掉）都不得按行数切片判过，即使尾部扫描零告警也不得宣称前提满足。基线末行正是多行事件头（以 `{` 收尾）且后续行已追加时，须**保留事件头作块上下文**——整行排除会把路径行连同事件头一起丢掉，跨基线告警漏检。真实 ES 日志的 `file send audit info` 是**多行 JSON**、路径在二十余行后的 `"file"` 字段且斜杠转义为 `\/`，故先聚成**事件块**再归一斜杠匹配——先按关键字筛行会把路径行丢掉，告警不可归因即静默判过。`--marker` **不得为空串**（空串匹配一切，会把背景噪声全归因本批）。`--selfcheck` 只在 `--` **之前**生效，`--` 之后的同名参数属子命令、原样透传（否则子命令被自检截获、渲染根本没跑却 exit 0）。ZS 的 `reportFileSend` 行不含路径也无 request ID，**不可归因**，只作背景计数。缺省标记 `_probe-`（探针副本）与 `_chrome-`（渲染 profile）**始终生效**，`--marker` 只**追加**归因范围、不能把其他批次排除出去，故**批次必须串行**（本工作流即串行、副本用后即删）；并发跑批会把另一批的 `_probe-`/`_chrome-` 告警误归因本批而停批。

**渲染闸门**：须用户显式设 `ARCHIFY_RENDER_APPROVED=1`，未设则三个脚本拒绝渲染（CLI 均 exit 94；两个 .py 内部抛 RuntimeError，在渲染调用点捕获后干净退出，不抛 traceback）。agent 不得自行设置；`dlp_watch.py` 也不自行授予，只透传已有环境。闸门是互锁，不是解决方案。

```bash
ARCHIFY_RENDER_APPROVED=1 python3 <skill-dir>/scripts/dlp_watch.py \
  --marker <交付目录名> -- python3 <skill-dir>/scripts/audit_iframe_overflow.py <root>/ch*.html --require-pages
```

### 仍然成立的外联纪律（属离线保真与外发禁令，不是 file_send_limit 的成因）

1. 交付页渲染期自动加载型外联必须为 0（用户 2026-12-04 裁决）。旧记「外联尝试即触发告警，无论加载成败」的**因果归因已被上文更正**；保留的事实是：Google Fonts 被公司网络阻断从未加载成功过，页面一直用系统回退字体而无人察觉——离线保真问题独立存在。
2. headless 验证不加断网参数时，Chrome 后台联网（组件更新/Safe Browsing/DNS 预取/遥测）产生真实外联信号；批量自动化短时间访问多文件更像异常外发模式。
3. 被告警点名的文件未必是外联源——先区分自动加载型与文本型 URL 再定位。

## 项目渲染脚本诊断与候选改造（用本 skill 渲染项目页时）

本 skill 自有渲染链（`loopback_serve.py` + 三个渲染脚本）已按上述实测修复：回环供页、不设 `--user-data-dir`（默认 profile）、bypass 收窄、经 `dlp_watch.py`。**项目自有渲染脚本**（非本 skill 链）常把 Chrome profile 建在受监控源码树内 → 触发自身 profile I/O 审计（上文 18:08 与 2026-12-10 117 块实证）。用本 skill 渲染项目页前，先**只读诊断**项目渲染脚本，把诊断结论与下述候选改造方案交**用户裁决**；**获授权后**才动手改造，改后实跑验证。未授权禁改项目脚本——与上文「是否切换 profile 须用户裁决 + 安全团队裁定，未裁决禁改」同一口径。

**诊断（只读）**：grep 项目渲染脚本的 profile 创建点与 Chrome 参数——`TemporaryDirectory(...dir=...)`、`mkdtemp(dir=...)`、`--user-data-dir=`、`isolated_profile` 类 helper。若 profile 目录落在**项目源码树或交付目录内**（如 `<repo>/validation/_chrome-*`）→ 非合规，须改造。同时核查：是否回环供页（禁 `file://` 直开）、bypass 是否宽放行、是否经看门狗。

**候选改造模式（须用户授权后动手；保留隔离，最小改动）**：把 profile 建到**系统临时目录**（受监控源码树外），保留 `TemporaryDirectory` 上下文自动清理（无 git 残留、不散落）：

```python
# 触发点：profile 落受监控源码树
with tempfile.TemporaryDirectory(prefix="_chrome-", dir=str(REPO / "validation")) as td:
    ...
# 候选改造：系统临时目录，自动清理不变
with tempfile.TemporaryDirectory(prefix="_chrome-", dir=tempfile.gettempdir()) as td:
    ...
```

或去掉 `--user-data-dir` 用默认 profile（本 skill 现设计，默认 profile 在 `~/Library/Application Support/Google/Chrome`，源码树外）。两者均把浏览器自身临时缓存移出受监控源码树，且交付内容仍经回环 HTTP 供页、由 python 进程读取、客户端对进程文件访问的可见性不变，监控不被关闭、不被致盲。**是否属规避不由 agent 判定**：管控意图争点须安全团队裁定（见上文证据边界），裁定前不得宣称「合规」「已消除告警」，只能陈述实测到的零可归因新增及其样本边界。

**不变量（改造后仍须满足）**：① 交付内容回环供页，Chrome 不打开本地文件；② bypass 收窄 `<-loopback>;<本次端口>`（禁宽放行）；③ 批次经 `dlp_watch.py` fail-visible，闸门 `ARCHIFY_RENDER_APPROVED=1` 须用户显式设置；④ 探针副本写独立临时目录、用后即删，不落交付目录。

**验证（改后必做）**：经 `dlp_watch.py` 实跑渲染批，核查 ES/ZS 零可归因新增。**命中可归因告警即 exit 1 停批、打印证据、报告用户，不得宣称成功**；增量无法完整核验（轮转/重写/不可读）同样停批。仓库外 profile 零审计目前是单样本（新建 profile + 短渲染），**不外推**长会话/多页批量必不触发——须以实跑结果为准。

**禁**：改零信任客户端配置/规则/开关；把待渲染内容搬进 profile 目录规避审计；逆向客户端找检测盲区；放宽看门狗归因或把 FATAL 降 WARN；未实测宣称「已消除告警」。残留告警的正当出路是申报渲染白名单（IT 工单/DevOps/主管），不是规避。

## URL 分类口径

- **自动加载型外联**（渲染即 fetch，必须为 0）：`script/img/link/iframe/source/embed/video/audio/object/input/track/base` 与 SVG `image/use/feImage` 的 `src/href/data/poster/srcset/imagesrcset/xlink:href` 远程值、`iframe srcdoc` 内嵌 HTML（递归扫，深度上限 4，超限记 problem 不静默）、`meta http-equiv=refresh` 的 `url`、`<style>` 块与 `style` 属性内的 `@import` 与 CSS `url(http)`（@import 命中 URL 记入集合、url() 侧跳过同一 URL，**按 URL 去重**故无尾分号不双计）；协议相对 `//host` 同样计。`link` 的**纯**元数据 rel（canonical/alternate/author/license/help/search/prev/next/bookmark）不发起内容请求，不计；**混合 rel（如 `canonical stylesheet`）仍计**（浏览器会 fetch stylesheet），`alternate stylesheet` 例外豁免（非用户选择不 fetch）；`preconnect`/`dns-prefetch` 会建立连接，计。`srcset`/`imagesrcset` 按逗号拆候选逐个判（本地 `src` + 远程 `srcset` 仍属外联）；`base href` 远程会把全部相对路径变成远程，必计。机械守卫：`scripts/wrap_up_scan.py` 的 `autoload_remote` 用 HTMLParser 扫描，覆盖**页面 + archify-* artifact + index.html**，命中记 problem（exit 1）。
- **不计入自动外联**（不渲染或须点击）：`<a href>` 文本链接、**HTML 注释内的标签与 CSS**、**`pre`/`code` 内的 CSS 示例文本**、`template` 子树、SVG `xmlns` 命名空间、`data:`/`blob:`/`about:blank`/`file:`/相对路径。CSS 正则只作用于 `<style>` 块与 `style` 属性——扫代码块示例会与下文「代码块纯文本保留不动 + artifact 字节禁改」形成**误报死锁**（报了又不能改）。
- **文本型 URL**（永不 fetch，保留不动）：`<a href>`（点击才导航）、代码块纯文本、SVG xmlns 命名空间、署名链接。artifact 内的文本型 URL 受字节不可改铁律保护，删除零收益且违规。
- **已知边界（静态扫不到）**：JS 运行时动态发起的请求（`fetch(...)`、`new Image().src=...`、动态 `import(...)`、运行时注入的 `<link>`）。`autoload_remote` 是静态守卫，不解析 JS 语义；要证明这类零外联须靠下文受控环境流量观测，未观测时记「待人工验证」。

## shell 字体策略

模板默认零外联（系统字体栈）。需要品牌字体保真时：

1. 先做字体画像：每个族在页面的实际作用域与码点数。零引用族直接丢弃（实测 Noto Sans SC/TC 全站零引用）；CJK 衬线若只作用于 h1 + .callout，每页仅 12–59 码点，按此取需子集。
2. 用 `scripts/embed_fonts.py`（urllib CLI 下载 Google 原版 woff2，**非浏览器，不产生 Chrome 外发信号**）：
   ```bash
   python3 <skill-dir>/scripts/embed_fonts.py analyze <page.html>...   # 先看子集与体积
   python3 <skill-dir>/scripts/embed_fonts.py embed <page.html>...     # 替换远程 link 或注入 </head> 前，幂等
   ```
3. 保留 unicode-range + font-display:swap；每页 base64 增量约 295KB–1.5MB 属正常。
4. 批量改造盘点**全部页面含 index/目录页**（曾漏掉 index 真外联）；内嵌前的陈旧副本已失去离线复核价值，标记或清理。
5. **已嵌页重嵌**（内容新增码点时）：embed_fonts.py 有 MARKER 幂等检查，已嵌页直接跑会报「已内嵌，跳过」，新码点进不了子集。须先把 `<style>/* offline embedded fonts…</style>` 整块正则替换回远程 `<link href="https://fonts.googleapis.com/...">`，再跑 embed；新页直接写远程 link。

## headless 断网参数（验证一律加；下为无回环供页时的缺省形）

```
--proxy-server=127.0.0.1:1 '--proxy-bypass-list=<-loopback>'
--disable-background-networking --disable-component-update --disable-sync
--disable-domain-reliability --disable-breakpad --no-first-run --no-default-browser-check
--disable-features=Translate,OptimizationHints,MediaRouter,DomainReliability
```

`--proxy-bypass-list=<-loopback>` 在 shell 里**必须加引号**（`<` `>` 是重定向符，裸写会语法错误）；脚本内用参数数组传递不受影响。

代理黑洞的作用边界：把 Chrome 的常规 HTTP/HTTPS 请求导向本机死端口，并关掉后台联网/组件更新/遥测等已知外发信号，**降低渲染期外联风险**。它**不是安全隔离边界**，且**对 file_send_limit 告警零效果**（见上文，审计在文件/进程层，不经网络）：

- 不保证「一切请求零出站」——WebRTC、非代理感知的组件或系统级流量可能绕过；`127.0.0.1:1` 若被本机代理占用，请求会被真实转发（用前先确认该端口无监听）。
- 要**证明**零外联，须在实际网络隔离/受控环境里做流量观测（抓包或出站日志）；未做观测时该项结论只能记「待人工验证」，不得写成已验证的零出站。
- **禁 `--host-resolver-rules="MAP * ~NOTFOUND"`**——解析/连接尝试本身仍被零信任客户端捕获（2026-11-27 用户纠正，旧口径已废弃）。
- 回环供页时 `loopback_serve.chrome_args(..., bypass=f"127.0.0.1:{port}")` 输出 `--proxy-bypass-list=<-loopback>;127.0.0.1:<本次随机端口>`（组合形，**禁手改回只列端口的宽放行**）。该组合保留回环黑洞、只额外放行本次端口：2026-12-10 实测另一回环端口被吞、外部出站仍封死，故离线保真口径不变。旧「只列端口」写法会恢复 Chromium 隐式回环例外（放行全部回环，比必要更宽），已废弃。不传 bypass 则自己的供页端口也被吞（页面加载不到）。

measure_iframe_height.sh / measure_shell_bottoms.py / audit_iframe_overflow.py 已经 `loopback_serve` 内置断网参数全套 + 回环供页 + 闸门。手动 Chrome 截图/渲染验证时同样全套带上，且**同样禁直开本地文件**——手动验证也须走回环供页并经 dlp_watch.py。**手动命令同样禁把 `--user-data-dir` 指向仓库/交付目录内**（Chrome 自身 profile I/O 会被判审计，见上文 18:08 实证）；不设该参数即用默认 profile。

## 离线化后验证

- 全部页面断网渲染 0 失败 0 触边。脚本：`scripts/measure_shell_bottoms.py <root>` 先记基线 → 内嵌后 `--offline --baseline <基线json>` 比对（两遍均带断网参数全套 + 回环供页；角落像素口径仅适用白底 shell，artifact 定高禁走像素口径）。**两遍都须用户设 `ARCHIFY_RENDER_APPROVED=1` 并经 `dlp_watch.py` 执行**，基线与离线同口径才可比。
- **角落像素口径的具体失效形（2026-12-10 实测）**：`bottom_of` 取 `px[2,2]` 当背景色，故①渐变背景每行都异于角落色 → bottom=画布高；②**内容贴左上角（body 无 padding/margin，首个色块从 y=0 起）会采到内容色** → 其下白底反被判为「异于背景」→ bottom=画布高。两者都报**触边 + exit 1**（fail-visible，须人工裁决），不静默判过；但**不得把这类误报当真实布局塌陷**。判据：加大 `--canvas-h` 复测，bottom 随画布增长即属口径失效，bottom 稳定在内容真实高度即属真实触边（实测 25000px 内容在 20000 画布下报触边，30000 画布下得 25020 且 exit 0）。白底 shell 须留 padding 让角落回归背景色。
- bottom 与联网基线的小幅偏差（实测 -108~+19px）判定为**真实字体首次生效**，不是回归——此前远程字体从未加载成功，所谓「联网基线」其实就是系统回退。
- 视觉抽查混合中英文页、衬线标题页、callout 页：无漏字无破图。
- 对照实验禁把页面壳单独抽到子目录（iframe 相对路径断裂会破图，易误判为字体问题）；临时对照文件放根目录，验收通过后按 SKILL.md 清理纪律处置（当前保守执行限制：只清理未跟踪的可再生副本，已跟踪文件一律保留）。
- 收尾扫描加远程字体引用回归守卫（grep `fonts.googleapis.com`）与渲染期自动外联守卫（`wrap_up_scan.py` 的 `autoload_remote` 覆盖页面/artifact/index，命中即 problem）。
- iframe 溢出审计交付必检带 `audit_iframe_overflow.py --require-pages`：指定页不存在或 `--glob` 零匹配判 ERROR exit 1，不得空扫描判过；「页存在但无 iframe」**仅 `--require-pages` 必检模式**记 [WARN]（不改 exit code，母页可能本就无产物），汇总「待人工裁决 WARN: N」须逐条裁决；未声明必检时只打印「无 iframe」、WARN 计数 0（2026-12-10 实测确认，旧文档未限定必检模式属口径错误）。结果提取取**最后一个** `<div id="p">…</div>`（最终 DOM 状态），不用宽松 `RESULT::([^<]+)`——wrapper 自身脚本源码含该字面量会误匹配脚本碎片；NO_ACCESS/PENDING 显式归因（不输出脚本碎片），畸形 FRAME 行降级 ERROR 不崩溃。
- **供页方式变更后须复核几何等价，不是只看零告警**：archify overflow-settle 是带滚动条反馈的**双稳态**迭代，读数可能在两个吸引子间跳（实测 ±15px 滚动条宽度差，overflowX 由 −15 变 0 而 flag 仍 OK）；单页差异须先归因双稳态再判回归，禁把双稳态当供页回归。**禁脱离真实 iframe 嵌套单独直渲 artifact 定高**——脱离嵌套会落到不同吸引子，读数不是页面实际渲染态。多 iframe 页的截图分段须逐页复核。
- 基线 json 里旧供页方式捕获的读数保留作历史，不覆盖；新读数另存并在报告里标明供页方式，避免把两种口径混算 delta。