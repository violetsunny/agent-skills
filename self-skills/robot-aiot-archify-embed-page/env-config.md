# env-config — robot-aiot-archify-embed-page

本 skill 目录结构与路径的唯一真源。新增/改路径只改本文件，其他文件仅引用。

## 输出（交付物）

- 交付根：用户指定目录优先；未指定时 `<cwd>/archify-embed-<slug>-<YYYYMMDD-HHMMSS>/`
- 页面：`<交付根>/<slug>-page.html`
- archify 产物副本（iframe src 目标）：`<交付根>/<slug>-tree.html`（命名跟随 archify 产物原名）

## 生成（中间产物）

- `<交付根>/archify-source/`：candidate.json、archify finalize 产物 html、finalize/delivery/browser-check receipts
- `<交付根>/_spec/`：spec.md（交付规格）、tasks.md（任务图，完整档）、evidence/<票ID>.md（逐票证据账）；轻量档规格与任务合并单文件、证据可内联。见 references/task-flow.md
- **渲染探针副本**：`<系统临时目录>/archify-probe-*/_probe-height-*.html`、`_probe-verify-*.html`（measure_iframe_height.sh）、`_probe-overflow-*.html`（audit_iframe_overflow.py）、`_probe-selfcheck-*.html`（selfcheck）。由 `loopback_serve.probe_copy` 用 `mkstemp`（O_EXCL 随机名）写入**独立临时目录**、用后即删，经回环服务的 `/__probe__/` 前缀同源供给。**不落交付目录**：固定名 `_probe-*-<pid>.html` 会覆盖并删除同名用户文件，交付目录只读时写入即失败，且污染扫描发现契约；`_probe-` 前缀仍供 dlp_watch 归因。副本与 artifact 不同目录**不再**断裂相对资源——iframe src 用 `rel_src` 的根相对 URL，资源按 artifact 自身 URL 解析。**禁搬进 Chrome profile 目录规避审计**
- **供页根**：由 `loopback_serve.serve_root_for(page)` 按页面自身 `../` 引用层数向上扩（覆盖上级目录资源），非固定等于交付根；路径先百分号解码 + `posixpath` 归一再数层（`assets/../../x`、`%2e%2e/x`、裸 `..` 同样计入）；扩根**有上界 `MAX_UP=8` 且拒绝文件系统根**，超限显式报错（三入口干净 exit 94），不静默截断层数。嵌套 iframe 内部的 `../` 须用 `audit_iframe_overflow.py --serve-root DIR` 显式指定。服务禁目录列表、禁符号链接越界
- **Chrome profile**：三个渲染脚本均**不设 `--user-data-dir`**（用默认 profile），由 selfcheck 静态守卫锁定。**禁把 profile 目录指向仓库/交付目录内**——profile 落受监控源码目录内时其内部文件（Variations/shared_proto_db/Session Storage/GPUCache）被判 `file_send_limit`（2026-12-09 18:08 实证 371 行/127 块）。**触发是路径依赖**：2026-12-10 对照实测默认 profile 与仓库外临时 profile（`/tmp` 下）ES 新增均 0，故非 profile I/O 普遍触发；单样本不外推长会话。是否切换仓库外独立 profile 须用户裁决 + 安全团队裁定，未裁决禁改（见 references/offline-env.md）

## 验证

- `<交付根>/_review/`：Chrome headless 整页截图（page-<ts>.png）、artifact 单独渲染截图、shell 分段切片、测高截图（measure-<slug>.png，measure_iframe_height.sh 第 4 参指定）
- 量化验收脚本输出（wrap_up_scan.json / shell_bottoms.json / offline_bottoms.json / family_review_output.txt）默认落扫描根目录；**交付时须显式 `--out <交付根>/_review/<name>` 归档**，散落在扫描根不算已归档。bottom 截图 `--png-dir` 默认 `_bottoms`/`_bottoms_offline`（相对扫描根）
- **渲染批次取证日志**：`dlp_watch.py` 的 stdout（基线行数/归因标记/新增与背景计数/STOP 证据）须 tee 到 `<交付根>/_review/dlp-watch-<批次>.log` 作「零可归因告警」的证据；无该日志不得宣称满足「渲染不告警」前提。**tee 会掩盖看门狗退出码**（普通管道返回 tee 的 0，STOP 被吞成成功），故须先 `set -o pipefail` 再管道，并显式核对该退出码（`echo "watchdog exit=$?"`）；非 0 即停批，不得只看日志文本
- **渲染闸门**：`ARCHIFY_RENDER_APPROVED=1` 须**用户显式设置**，agent 与 dlp_watch 均不得自行授予；未设时三个脚本 CLI 均 exit 94（measure_iframe_height.sh 直接退出；两个 .py 内部抛 RuntimeError，在渲染调用点捕获后干净退出，不抛 traceback）。回环服务端口由 `local_server` 随机分配（绑 127.0.0.1），禁写死
- 清理须**验收通过 + 人工确认后**才启动：先列清单（绝对路径/用途/`git ls-files` 跟踪状态）交用户确认，再按 SKILL.md 清理纪律执行。**当前保守执行限制**（本 skill 自定收紧口径，非用户裁决原意）：范围只含未跟踪的可再生验证/review 截图与临时对照副本；用户裁决 2026-12-04「验收通过后可删除旧文件」是删除许可的上位依据，本 skill 在其上额外收紧，不据此删 receipt/candidate/已跟踪文件；已跟踪文件一律保留（禁 git rm，仓库与 `~/.agents/` 只允许增改），保留 py 脚本/html 探针副本/woff2 缓存；archify-source/ 回执与 candidate 是真源禁整目录删除；副本同步用增改覆盖，禁默认 `rsync --delete`；用户另有裁决时以用户为准（可放宽上述保守限制）

## 读取

- 用户提供的源材料（docx/md 绝对路径）
- `~/.agents/skills/archify/`、`~/.agents/skills/diagram-design/`（precheck 校验对象，只读）
- **零信任客户端日志**（dlp_watch.py 只读取证，公司环境缺省值，可用 env 覆盖）：
  - `/Library/Application Support/com.midea.zerotrust.zerosphere/logs/endpoint_security.log`（覆盖：`ZT_ES_LOG`）
  - `~/Library/Application Support/ZeroSpace/log/ZeroSphere.log`（覆盖：`ZT_ZS_LOG`）
  - 两份均不可读时 dlp_watch **拒绝渲染**，不静默放行；**跑后不可读、轮转（inode 变更）、原地重写、末行原地重写、事件块超长截断致增量无法完整核验时同样 exit 1**，即使尾部扫描零告警也不得宣称前提满足
- 系统 Chrome：`/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`（覆盖：`CHROME_PATH`）

## 临时

- `/tmp/` 仅放过程性临时文件（如 textutil 转出的 txt、embed_fonts.py 的 woff2/css 缓存默认 `/tmp/embed-fonts-cache`，可用 EMBED_FONTS_CACHE 覆盖）；验证产物（含测高 png）禁放 /tmp，一律落 `<交付根>/_review/`
- **渲染探针临时目录**：`<系统临时目录>/archify-probe-*/`（`tempfile.TemporaryDirectory`，路径登记见「生成」段）。属**过程性副本**非验证产物，故落临时目录不违反上一条；用后即删，禁把探针副本或取证日志当验证产物留在此处
