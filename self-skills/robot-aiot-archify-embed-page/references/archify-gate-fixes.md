# archify 选型与门失败 playbook（嵌入场景）

批量生产实测沉淀（AIOTK LLMentor-handbook 37 页 / 44 artifact，archify 3.2.0 基线 + 3.3.0/3.3.1 增补）。写 candidate 前先过预检，把失败消灭在 finalize 之前。

## 类型选择（嵌入场景专用）

| 材料形态 | 首选 type | 禁忌与回落 |
|---|---|---|
| 泳道流程 / 请求处理 | workflow | — |
| 知识体系分解 / 层级目录 | tree（3.3.0 起） | **3.3.0 实测 tree 已 content-driven**（java-basic-knowledge-map：content_height=1265、graybar=none，内宽 1134 直接嵌入，索引面板 27 节点完整）——3.2.0 的「stage 随视口拉伸 100vh、测高失效、嵌入禁用」结论在 3.3 下失效。仍须测高确认 content-driven 再用；3.2.x 旧版禁默认用 tree，改 workflow 或走 variants.md 静态路线 |
| 系统组件 / 嵌套容器 | architecture | 测高与其他类型同走饱和 scrollHeight 口径（3.3.1 重测 4 图均 saturation、graybar=none）；重生成产物后必须重测高，3.3.1 布局比 3.3.0 高 +82~105px（见版本注意） |
| 数据流 | dataflow | 出现异常高画布（~3200px 白面板居中、上下大片空白）时回落 workflow |
| 时序交互 | sequence | stage min-height:100vh flex 垂直居中，内部滚动是固有行为；测高用 harness 读 scrollHeight（见下） |
| 循环 / 生命周期 | lifecycle 或 workflow | — |
| 时间演进 | timeline | **强制 ISO 日期；材料无日期即编造，禁选**，改 workflow |

## 写 candidate 前预检

1. workflow deliver 节点 col ≤ 5，超则分泳道。
2. canvas 宽 ≤ 1240px（sublabel-readability 门超限报 error），超则**合并节点减列**（实测 6 列 1246px → 合并 stuff+gen 减到 5 列一次过四门）；压 sublabel 字号伤可读性，不采用。
3. return / error 边**不写 route / fromSide / toSide**，交渲染器自动路由（硬写触发 route-preset-conflict、composition/proper-crossing、ambiguous-corridor、clean-flow/endpoint-side-direction）。
4. workflow mainPath 单调前进不得 col 回退；回边改 `role:"branch"` 放 mainPath 外。
5. dataflow 每条 flow 必须有 `label`；route 枚举 3.2.0 为 `auto|straight|vertical-channel|bottom-channel|top-channel`，**3.3.0 新增 up-channel/drop/outside-right/return-left**——按当前安装版本实测为准。
6. 双图页两个 candidate 命名 `candidate-<slugA>.json` / `candidate-<slugB>.json`，防同名互覆。
7. 跨泳道长边自动路由不可控（穿节点/绕路撞节点）：**删边**，语义放 explanation/card；设计时只用相邻泳道短虚线跨边（实测 ch13-2 两条短跨边一次过）。
8. 细节写不下进 explanation（3.3.0 ≤1200 字符），不堆节点；lanes/nodes/edges/cards 无 maxItems（4 泳道合法）。

## 门失败处置

- finalize 失败按报错的 `supportedFixes` 修，不瞎试。
- 换图类型对同一输出路径重跑 finalize，或升级后重 finalize 同图，报 browser-check `evidence-path-conflict`（will not replace the existing unowned evidence path）→ 旧 receipts **移入** `_superseded-<type>/` 保留后再重跑（禁直接删旧 browser-check.json：receipt 是验收真源，仓库与 `~/.agents/` 只允许增改）。
- `finalize <type>` 的 type 是必填第一位置参数，漏掉报 cli/usage。
- 批量生产用 `--quality showcase --json`。
- 非零退出不是成功；四门（validate/deliver/check/browser-check）全过才算出图完成。
- **delivery.json 非确定性产出**（同流程有的 artifact 有、有的没有），不得作为「必产」断言。
- receipt 双目录：全站扫描器只认 `validation/archify/<slug>/`——新 artifact 除 embed 目录外，须另建该目录放 candidate.json（重命名）+ 全部 receipt + **artifact 字节副本**，否则扫描报「sha 与 receipt 不一致 (receipt=None)」。

## sequence 类 harness 测高

角点采样对 100vh 居中产物在任何窗口高都报触底，无干净不动点。改父页 harness：iframe 加载产物 + `getBoundingClientRect` 读 SVGH 与 scrollHeight，Chrome 加 `--virtual-time-budget=4000 --dump-dom`，**经 `loopback_serve` 回环 HTTP 同源供页**（harness 副本由 `probe_copy` 写**独立临时目录**、经 `/__probe__/` 前缀同源供给，iframe src 用 `rel_src` 的根相对 URL → 同源直读 `contentDocument`；**不落交付目录**——固定名会覆盖并删除同名用户文件、只读交付目录写入即失败、且污染扫描发现契约；**禁跨源本地读 flag、禁直开本地文件**，见 offline-env.md）；iframe 定高取 scrollHeight，接受内部滚动（固有行为，非缺陷）。整批经 `dlp_watch.py` 执行，闸门 `ARCHIFY_RENDER_APPROVED=1` 须用户显式设置。

## 版本注意

以上口径基于 archify 3.2.0 实测 + 3.3.0/3.3.1/3.3.2/3.3.4 增补（route 枚举/canvas 修法/交叉边/explanation 容量/tree content-driven，2026-11-25 Java基础 pages 家族 6 图实测；3.3.2/3.3.4 见下）。升级 archify 后 tree 视口行为与门限可能变化，须重测再更新本文件；批量生产期间冻结版本，不中途升级。

### 3.3.1 重测（2026-11-25，LLMentor-handbook 4 个 architecture，test-run/archify-331-20261125/）

- 变更仅限 architecture：auto-placement（列宽对齐/pendant 子树紧凑/label 走廊预留）、label 归属、视觉微调（卡片 10px 圆角、边标签 6px 无边框 pill mask、classic light 填充软化、--arrow-security/--arrow-dashed 变量）；check-render-output 仅修 architecture label-arrowhead mask 算法。**门限不变**，workflow/tree/dataflow/sequence 渲染器与 schemas 无变化，预检规则继续有效。
- 4 图（signal-flow）四门全 pass，测高均 saturation、graybar=none，check_svg_geometry 0 findings。
- **content_height 比 3.3.0 普遍 +82~105px**（内宽 1134：ch05-mcp 1008→1090 / ch13-reactarch 830→913 / ch18-4-multiinst 914→1019 / ch18-funcarch 881→986）。3.3.1 重生成 architecture 产物后必须重测高并更新 iframe 定高；既有页面保留旧产物字节不受影响。

### 3.3.2 升级重测（2026-11-27，Java后端知识体系 14 图：01×6 + 06×8，全 showcase）

- 变更主体是 PR change-review 路径（change-marks 样式/徽章避让）+ WebM sequence 录制 JS + 页内更新提示（delivery 时注入，产物自身永不联网）。**非 review 图 SVG 几何全部不变**；仅 tree emphasis 线宽 3.2→2.4、lifecycle 加 `data-reader-fit-cards`、tree `data-reader-min-text` 7.5→10、generator meta 版本号。lifecycle final-legend 守卫对无显式 legend 配置的图行为不变。
- **3.3.1→3.3.2 高度零变化**（06×8 + 01 新 3 张逐图测高全等旧定高）；**3.2.0→3.3.2 高度变化**（01 旧 3 张：class-loading 1362→1442 / knowledge-map 1267→1434 / jvm-lifecycle 901→1004），跨大版本重生成必须重测高 + 同步 build_pages/shots 两处 HEIGHTS。
- 升级后 installed==latest，重 finalize 不产生更新提示（`update.noticeRequired=false`）；旧静态产物不会被追溯注入横幅。
- finalize 兄弟 receipt 落点：finalize.json/finalize-summary.json 跟 `--receipt` 路径，**delivery.json/browser-check.json 跟 artifact 路径**（以 artifact basename 命名）。artifact 与 receipt 不同目录时（如 pages/archify-x.html + validation/…/x.finalize.json）须手动把前两者归置到 validation 目录。

### 3.3.4 升级（2026-12-02，3.3.2→3.3.4，跳过 3.3.3；工作区 ~/.cache/archify-upgrade-3.3.4/）

- **获取途径**：codeload 全仓 tarball 63MB 且限速（90s 只下 4MB），改用稀疏无 blob 克隆：`git clone --depth 1 --filter=blob:none --sparse --branch v3.3.4 https://github.com/tt-a1i/archify.git` → `git sparse-checkout set archify`，只取 24MB 技能目录。github.com 克隆失败可能是暂时的，先重试再判死。官方 manifest `https://tt-a1i.github.io/archify/skill-updates/archify/stable.json` 始终可达（github.io 与 github.com 连通性独立）。
- **完整性校验**：`git rev-parse HEAD:archify` 必须等于 manifest 的 `source.treeSha`（本次 17e3b5bf…）。manifest 的 `artifact.sha256` 是发行 zip 的哈希，**不能**用来校验仓库 tarball。
- **本地补丁检测**：逐文件 `git hash-object` 对比 `git ls-tree -r <tag> archify` 的 blob sha + exec 位。不要用 `cp -R` 到临时仓再 `git write-tree` 比对——本次内容/权限全等却报 tree hash 不同，是假阳性。
- 变更 71 个路径，主体是 code-analysis（Atlas 导入/verification-history/output 恢复）+ PR review + Explainer。**tree 渲染器只加一行 `layoutReport: buildLayoutReport`，schemas 零变化，assets/template.html 仅 11 行且无 height/layout 相关**→ 已交付产物几何不受影响，无需为升级重生成或重测高（network-map sha e8cd433d… 升级前后一致）。
- **新增布局门禁**：`validate <type> <input.json> --json --with-layout`（另有 `--layout-json`），非破坏性，升级后先跑全量候选回归再决定是否重 finalize。本次 14/14 已交付候选全 PASS（layout.ok=true）。
- **新报错 `lifecycle/too-wide`**：viewBoxWidth 超过按字号算的可读预算（实测 1400px > budgetPx 1395 @9px 文本，6 主路径态 + 4 下排态）。3.3.2 无此门。`supportedFixes`：缩短态标签/子标签、把次要阶段移出 mainPath 或合并相邻阶段、拆成两张图。本次唯一 FAIL 是废弃草稿 lifecycle-tcp-conn（meta.output 指向的 tcp-connection-lifecycle.html 从未生成），不影响交付。
- 3.3.4 把 Explainer 默认改为轻量询问模式（主动出页需 opt-in，on-demand 可 opt-out），不再默认主动生成解释页。
- 从上游替换时保留 `_mideameta.json`（市场安装溯源，非上游内容）：`rsync -a --exclude='_mideameta.json' repo/archify/ ~/.agents/skills/archify/`（增改覆盖）。**禁默认加 `--delete`**——它会删目标侧文件，与「`~/.agents/` 与仓库只允许增改」冲突；上游已移除而本地残留的文件须先列路径清单交用户裁决，授权后才清理。该 meta 仍指向市场 3.3.2 包，与实际的 3.3.4 代码不一致，属已知状态。
- 升级后 `node bin/archify.mjs doctor` 全 ok；installed==latest，重 finalize 不产生更新提示。
- 离线验证改代理黑洞（见 offline-env.md）：`--host-resolver-rules` 的解析尝试仍被零信任客户端捕获，已废弃（2026-11-27 用户纠正）。**代理黑洞对 `file_send_limit` 告警零效果**——该告警触发点是 Chrome 打开本地文件，与外联无关；渲染一律改回环 HTTP 供页 + 闸门 + 看门狗（offline-env.md）。