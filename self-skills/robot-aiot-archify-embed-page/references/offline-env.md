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

**修复 = 回环 HTTP 供页**（`scripts/loopback_serve.py`，三个渲染脚本共用，禁各自复制）：页面与 iframe 资源由仅绑定 `127.0.0.1` 的一次性静态服务（随机端口）经 HTTP 供给，Chrome 不再打开本地文件；文件读取发生在 python 进程，客户端对进程文件访问的可见性不变，**监控不被关闭、不被致盲**。wrapper 与 artifact 同源 → `contentDocument` 直读，**不再需要跨源本地读 flag**。外部出站仍代理黑洞封死。bypass 缺省 `<-loopback>`（连回环也走黑洞）；传入本次端口时该 token 被替换，Chromium 的**隐式回环例外**随之恢复——放行的不止本次端口而是全部回环地址，故「只窄化放行自己的端口」这一旧说法不成立（外部出站仍封死，离线保真口径不变）。收紧为 `<-loopback>;<addr>` 的浏览器实际语义**未经 Chrome 实测**，改错会让自己的供页端口也被黑洞吞掉（404 错误文档被当正常页），故保持现状并登记为待验证边界。

供页根由 `serve_root_for(page)` 解析：按页面自身 `src`/`href` 里 `../` 的最大层数向上扩，覆盖上级目录资源（assets/字体/嵌套 iframe），否则回环供页返回 404 错误文档而浏览器视其为正常页 → 静默判过。**嵌套 iframe 内部**的 `../` 不在扫描范围，须用 `audit_iframe_overflow.py --serve-root DIR` 显式指定。探针副本（`_probe-*` 前缀）由 `probe_copy` 写**独立临时目录**（`mkstemp` O_EXCL 随机名），经同一服务的 `/__probe__/` 前缀同源供给，用后即删——**不落交付目录**：固定名 `_probe-*-<pid>.html` 会覆盖并删除同名用户文件（数据丢失），交付目录只读时写入即失败，且副本会污染扫描发现契约。iframe src 用 `rel_src` 给出的**根相对 URL**（URL 编码 + HTML 转义），资源仍按 artifact 自身 URL 解析，故副本与 artifact 不同目录不再断裂相对资源。服务**禁目录列表、禁符号链接越界**（供页根可能是交付根甚至其上级）。**禁把待渲染文件搬进 Chrome profile 目录来规避审计。**

**Chrome profile 目录禁落仓库/交付目录内（2026-12-09 18:08 起日志实证）**：`--user-data-dir` 指向受监控源码目录时，Chrome 打开**自己的 profile 内部文件**（`Variations`、`Default/shared_proto_db/CURRENT`、`MANIFEST-000001`、`Session Storage`、`GPUCache/data_0`）同样被判 `file_send_limit`——实测 `/Users/kangll13/aiot/AIOTK/validation/_chrome-uke_ovpj/` 产生 371 行命中、18 点后 127 个审计块，而同一时段经回环供页的手册内容 **0 内容审计**。即回环供页只消除「打开待渲染内容」这一触发点，**不覆盖 Chrome 自身 profile I/O**。三个渲染脚本均**不设 `--user-data-dir`**（用默认 profile，实测增量 0），此设计由 selfcheck 静态守卫锁定；要改为独立临时 profile 须先受控实测该目录是否同样被判审计，未实测禁改。看门狗 `--marker _chrome-` 命中属**按设计正确捕获**，不得放宽。

**证据边界**：样本级实证（受控合成样本 + 全站审计 + 多轮重复零可归因告警、几何等价），**不外推**为「所有文件所有场景必不触发」；也不能断言文件正文未外传（历史报告含截图引用）。管控意图争点须**安全团队裁定**，不由 agent 判定；若判属规避须停止渲染。

**工作前提（用户裁定）**：渲染不得触发零信任告警。批次一律经 `scripts/dlp_watch.py` 执行——跑前快照两份日志 → 跑后比对新增 → 按路径归因（排除用户自己 Chrome 的背景噪声）→ 命中即打印证据 exit 1 停批，后续批次不得继续；**日志不可读时拒绝渲染**，不静默放行。**增量无法完整核验时同样 exit 1**：轮转（inode 变更，新文件行数可能反而变多）或原地重写（旧内容非新内容前缀）都不得按行数切片判过，即使尾部扫描零告警也不得宣称前提满足。真实 ES 日志的 `file send audit info` 是**多行 JSON**、路径在二十余行后的 `"file"` 字段且斜杠转义为 `\/`，故先聚成**事件块**再归一斜杠匹配——先按关键字筛行会把路径行丢掉，告警不可归因即静默判过。`--marker` **不得为空串**（空串匹配一切，会把背景噪声全归因本批）。ZS 的 `reportFileSend` 行不含路径也无 request ID，**不可归因**，只作背景计数。缺省 `_probe-` 标记无法区分**并发**的另一批次探针（本工作流批次串行、副本用后即删），并发跑批须用 `--marker` 指定本批唯一目录。

**渲染闸门**：须用户显式设 `ARCHIFY_RENDER_APPROVED=1`，未设则三个脚本拒绝渲染（CLI 均 exit 94；两个 .py 内部抛 RuntimeError，在渲染调用点捕获后干净退出，不抛 traceback）。agent 不得自行设置；`dlp_watch.py` 也不自行授予，只透传已有环境。闸门是互锁，不是解决方案。

```bash
ARCHIFY_RENDER_APPROVED=1 python3 <skill-dir>/scripts/dlp_watch.py \
  --marker <交付目录名> -- python3 <skill-dir>/scripts/audit_iframe_overflow.py <root>/ch*.html --require-pages
```

### 仍然成立的外联纪律（属离线保真与外发禁令，不是 file_send_limit 的成因）

1. 交付页渲染期自动加载型外联必须为 0（用户 2026-12-04 裁决）。旧记「外联尝试即触发告警，无论加载成败」的**因果归因已被上文更正**；保留的事实是：Google Fonts 被公司网络阻断从未加载成功过，页面一直用系统回退字体而无人察觉——离线保真问题独立存在。
2. headless 验证不加断网参数时，Chrome 后台联网（组件更新/Safe Browsing/DNS 预取/遥测）产生真实外联信号；批量自动化短时间访问多文件更像异常外发模式。
3. 被告警点名的文件未必是外联源——先区分自动加载型与文本型 URL 再定位。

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
- 回环供页时 bypass 传 `--proxy-bypass-list=127.0.0.1:<本次随机端口>`（`loopback_serve.chrome_args(..., bypass=...)` 已按此实现，禁手改回宽放行）。**注意**：该写法替换掉了 `<-loopback>`，Chromium 的隐式回环例外随之恢复，放行的不止本次端口而是全部回环地址；外部出站仍封死，故离线保真口径不变。改成 `<-loopback>;<addr>` 组合的浏览器实际语义**未经实测**，未实测禁改（改错会把自己的供页端口也吞进黑洞）。

measure_iframe_height.sh / measure_shell_bottoms.py / audit_iframe_overflow.py 已经 `loopback_serve` 内置断网参数全套 + 回环供页 + 闸门。手动 Chrome 截图/渲染验证时同样全套带上，且**同样禁直开本地文件**——手动验证也须走回环供页并经 dlp_watch.py。**手动命令同样禁把 `--user-data-dir` 指向仓库/交付目录内**（Chrome 自身 profile I/O 会被判审计，见上文 18:08 实证）；不设该参数即用默认 profile。

## 离线化后验证

- 全部页面断网渲染 0 失败 0 触边。脚本：`scripts/measure_shell_bottoms.py <root>` 先记基线 → 内嵌后 `--offline --baseline <基线json>` 比对（两遍均带断网参数全套 + 回环供页；角落像素口径仅适用白底 shell，artifact 定高禁走像素口径）。**两遍都须用户设 `ARCHIFY_RENDER_APPROVED=1` 并经 `dlp_watch.py` 执行**，基线与离线同口径才可比。
- bottom 与联网基线的小幅偏差（实测 -108~+19px）判定为**真实字体首次生效**，不是回归——此前远程字体从未加载成功，所谓「联网基线」其实就是系统回退。
- 视觉抽查混合中英文页、衬线标题页、callout 页：无漏字无破图。
- 对照实验禁把页面壳单独抽到子目录（iframe 相对路径断裂会破图，易误判为字体问题）；临时对照文件放根目录，验收通过后按 SKILL.md 清理纪律处置（当前保守执行限制：只清理未跟踪的可再生副本，已跟踪文件一律保留）。
- 收尾扫描加远程字体引用回归守卫（grep `fonts.googleapis.com`）与渲染期自动外联守卫（`wrap_up_scan.py` 的 `autoload_remote` 覆盖页面/artifact/index，命中即 problem）。
- iframe 溢出审计交付必检带 `audit_iframe_overflow.py --require-pages`：指定页不存在或 `--glob` 零匹配判 ERROR exit 1，不得空扫描判过；「页存在但无 iframe」记 WARN（不改 exit code，母页可能本就无产物），汇总「待人工裁决 WARN: N」须逐条裁决。结果提取取**最后一个** `<div id="p">…</div>`（最终 DOM 状态），不用宽松 `RESULT::([^<]+)`——wrapper 自身脚本源码含该字面量会误匹配脚本碎片；NO_ACCESS/PENDING 显式归因（不输出脚本碎片），畸形 FRAME 行降级 ERROR 不崩溃。
- **供页方式变更后须复核几何等价，不是只看零告警**：archify overflow-settle 是带滚动条反馈的**双稳态**迭代，读数可能在两个吸引子间跳（实测 ±15px 滚动条宽度差，overflowX 由 −15 变 0 而 flag 仍 OK）；单页差异须先归因双稳态再判回归，禁把双稳态当供页回归。**禁脱离真实 iframe 嵌套单独直渲 artifact 定高**——脱离嵌套会落到不同吸引子，读数不是页面实际渲染态。多 iframe 页的截图分段须逐页复核。
- 基线 json 里旧供页方式捕获的读数保留作历史，不覆盖；新读数另存并在报告里标明供页方式，避免把两种口径混算 delta。