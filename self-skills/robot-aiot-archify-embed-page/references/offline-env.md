# 公司受限网络环境：零外联与离线保真

## 外联边界（用户裁决 2026-12-04）

- **允许**：依赖与字体的下载类自动安装（precheck_deps.sh 的 git clone/npx、embed_fonts.py 的 urllib 下载）——属 inbound 下载，非文件外发。
- **禁止**：任何自动外联**上传**文件（外发类操作）；交付页渲染期自动加载型外联（远程 font/css/js/img）必须为 0。
- 下文 DLP 坑针对浏览器渲染期外发信号与交付页自动加载型外联，不否定安装类下载。

## DLP 环境坑（实测 2026-11-23）

零信任客户端把「Chrome 读本地文件（iframe 加载 artifact）+ 出站连接」按文件外发启发式判定，告警记的是当时读到的本地文件名。三条铁律：

1. **外联尝试即触发告警，无论加载成败**。Google Fonts 被公司网络阻断从未加载成功过，但远程 `<link>` 的尝试本身照样触发告警。页面一直用系统回退字体而无人察觉。
2. headless 验证不加断网参数时，Chrome 后台联网（组件更新/Safe Browsing/DNS 预取/遥测）加重信号；批量自动化短时间访问多文件更像异常外发模式。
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

## headless 断网参数（验证一律加）

```
--proxy-server=127.0.0.1:1 '--proxy-bypass-list=<-loopback>'
--disable-background-networking --disable-component-update --disable-sync
--disable-domain-reliability --disable-breakpad --no-first-run --no-default-browser-check
--disable-features=Translate,OptimizationHints,MediaRouter,DomainReliability
```

`--proxy-bypass-list=<-loopback>` 在 shell 里**必须加引号**（`<` `>` 是重定向符，裸写会语法错误）；脚本内用参数数组传递不受影响。

代理黑洞的作用边界：把 Chrome 的常规 HTTP/HTTPS 请求导向本机死端口，并关掉后台联网/组件更新/遥测等已知外发信号，**降低**渲染期外联与 DLP 误报风险。它**不是安全隔离边界**：

- 不保证「一切请求零出站」——WebRTC、非代理感知的组件或系统级流量可能绕过；`127.0.0.1:1` 若被本机代理占用，请求会被真实转发（用前先确认该端口无监听）。
- 要**证明**零外联，须在实际网络隔离/受控环境里做流量观测（抓包或出站日志）；未做观测时该项结论只能记「待人工验证」，不得写成已验证的零出站。
- **禁 `--host-resolver-rules="MAP * ~NOTFOUND"`**——解析/连接尝试本身仍被零信任 DLP 捕获（2026-11-27 用户纠正，旧口径已废弃）。

measure_iframe_height.sh / measure_shell_bottoms.py / audit_iframe_overflow.py 已内置。手动 Chrome 截图/渲染验证时同样全套带上。

## 离线化后验证

- 全部页面断网渲染 0 失败 0 触边。脚本：`scripts/measure_shell_bottoms.py <root>` 先记基线 → 内嵌后 `--offline --baseline <基线json>` 比对（两遍均带断网参数全套；角落像素口径仅适用白底 shell，artifact 定高禁走像素口径）。
- bottom 与联网基线的小幅偏差（实测 -108~+19px）判定为**真实字体首次生效**，不是回归——此前远程字体从未加载成功，所谓「联网基线」其实就是系统回退。
- 视觉抽查混合中英文页、衬线标题页、callout 页：无漏字无破图。
- 对照实验禁把页面壳单独抽到子目录（iframe 相对路径断裂会破图，易误判为字体问题）；临时对照文件放根目录，验收通过后按 SKILL.md 清理纪律处置（当前保守执行限制：只清理未跟踪的可再生副本，已跟踪文件一律保留）。
- 收尾扫描加远程字体引用回归守卫（grep `fonts.googleapis.com`）与渲染期自动外联守卫（`wrap_up_scan.py` 的 `autoload_remote` 覆盖页面/artifact/index，命中即 problem）。
- iframe 溢出审计交付必检带 `audit_iframe_overflow.py --require-pages`：指定页不存在或 `--glob` 零匹配判 ERROR exit 1，不得空扫描判过；「页存在但无 iframe」记 WARN（不改 exit code，母页可能本就无产物），汇总「待人工裁决 WARN: N」须逐条裁决。结果提取取**最后一个** `<div id="p">…</div>`（最终 DOM 状态），不用宽松 `RESULT::([^<]+)`——wrapper 自身脚本源码含该字面量会误匹配脚本碎片；NO_ACCESS/PENDING 显式归因（不输出脚本碎片），畸形 FRAME 行降级 ERROR 不崩溃。