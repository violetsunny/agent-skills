# env-config — robot-aiot-archify-embed-page

本 skill 目录结构与路径的唯一真源。新增/改路径只改本文件，其他文件仅引用。

## 输出（交付物）

- 交付根：用户指定目录优先；未指定时 `<cwd>/archify-embed-<slug>-<YYYYMMDD-HHMMSS>/`
- 页面：`<交付根>/<slug>-page.html`
- archify 产物副本（iframe src 目标）：`<交付根>/<slug>-tree.html`（命名跟随 archify 产物原名）

## 生成（中间产物）

- `<交付根>/archify-source/`：candidate.json、archify finalize 产物 html、finalize/delivery/browser-check receipts
- `<交付根>/_spec/`：spec.md（交付规格）、tasks.md（任务图，完整档）、evidence/<票ID>.md（逐票证据账）；轻量档规格与任务合并单文件、证据可内联。见 references/task-flow.md

## 验证

- `<交付根>/_review/`：Chrome headless 整页截图（page-<ts>.png）、artifact 单独渲染截图、shell 分段切片、测高截图（measure-<slug>.png，measure_iframe_height.sh 第 4 参指定）
- 量化验收脚本输出（wrap_up_scan.json / shell_bottoms.json / offline_bottoms.json / family_review_output.txt）默认落扫描根目录；**交付时须显式 `--out <交付根>/_review/<name>` 归档**，散落在扫描根不算已归档。bottom 截图 `--png-dir` 默认 `_bottoms`/`_bottoms_offline`（相对扫描根）
- 清理须**验收通过 + 人工确认后**才启动：先列清单（绝对路径/用途/`git ls-files` 跟踪状态）交用户确认，再按 SKILL.md 清理纪律执行。**当前保守执行限制**（本 skill 自定收紧口径，非用户裁决原意）：范围只含未跟踪的可再生验证/review 截图与临时对照副本；用户裁决 2026-12-04「验收通过后可删除旧文件」是删除许可的上位依据，本 skill 在其上额外收紧，不据此删 receipt/candidate/已跟踪文件；已跟踪文件一律保留（禁 git rm，仓库与 `~/.agents/` 只允许增改），保留 py 脚本/html 探针副本/woff2 缓存；archify-source/ 回执与 candidate 是真源禁整目录删除；副本同步用增改覆盖，禁默认 `rsync --delete`；用户另有裁决时以用户为准（可放宽上述保守限制）

## 读取

- 用户提供的源材料（docx/md 绝对路径）
- `~/.agents/skills/archify/`、`~/.agents/skills/diagram-design/`（precheck 校验对象，只读）

## 临时

- `/tmp/` 仅放过程性临时文件（如 textutil 转出的 txt、embed_fonts.py 的 woff2/css 缓存默认 `/tmp/embed-fonts-cache`，可用 EMBED_FONTS_CACHE 覆盖）；验证产物（含测高 png）禁放 /tmp，一律落 `<交付根>/_review/`
