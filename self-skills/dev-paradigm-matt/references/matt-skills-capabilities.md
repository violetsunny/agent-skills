# matt-skills 能力说明附录

dev-paradigm-matt 路由目标的能力 catalog。路由选型拿不准某个目标 skill 能做什么、何时触发、产出什么时，先查本附录再决定是否路由。

触发分两类：

- **用户调用型**：仅用户 slash 命令触发（frontmatter `disable-model-invocation: true`），负责编排，模型不能自动调用。
- **模型调用型**：用户可点名，agent 也能按 description 匹配自动触发，承载可复用纪律。

主流程：`grill-with-docs → to-spec → to-tickets → implement / implement-spec → retro`。三条旁路入口：`triage`（外来 issue）、`diagnosing-bugs`（修 bug）、`wayfinder`（超大迷雾工程）。

主流程有分支，不是固定串行链：单会话能谈清的任务直接原上下文 `implement`，不走 to-spec/to-tickets；只需 Spec 止于 `to-spec`，不自动接 `to-tickets`；需运行验证的设计问题先经 `prototype`（双向 `handoff`）再回主线。`triage` 只处理外来原始 issue/PR，`to-tickets` 产出的 agent-ready 票据不再 triage。

分类计数：engineering 20（用户调用 11 + 模型调用 9）、productivity 7（用户调用 5 + 模型调用 2）、misc 4、in-progress 9（Beta）、deprecated 空归档。

---

## 一、Engineering — 用户调用型（11）

### ask-matt
- 定位：仓库路由器，回答"我这情况该用哪个 skill / 哪条流程"。
- 触发：用户 slash `/ask-matt`。
- 流程：先读目标 SKILL.md 再给建议；判断用户处于主流程哪个阶段或三条旁路之一；主流程分支——需运行验证的问题走 prototype 双向 handoff，单会话任务直接 implement，多会话才 to-spec→to-tickets；阶段边界按 PHASE-BOUNDARIES.md 决策树选 Continue/clear/handoff/subagent/compact。
- 机制：主流程+旁路汇流地图；上下文卫生——多会话路线的 grilling→to-tickets 保持同一窗口，逼近 smart zone（约 150k token，经验值非跨模型硬阈值）时在阶段边界 compact；逐票 implement 每票全新上下文，单会话短路径直接原上下文 implement。
- 产物：无文件，输出流程建议与路由决策。

### grill-with-docs
- 定位：主流程起点，拷问式访谈 + 同步沉淀领域文档。
- 触发：用户 slash `/grill-with-docs`。
- 流程：本体仅一行，组合加载 grilling + domain-modeling。设计建模为决策树按轮推进，每轮问完当前 frontier（前置已定的全部问题），每题附推荐答案、答 yes 即采纳；事实由 agent 派 subagent 自查，决策留给用户；术语一落定即刻写 GLOSSARY.md，不批处理。
- 机制：决策树+frontier 轮次制；有状态；ADR 须同时满足难逆转、无上下文会令人惊讶、真实权衡三条件才提议。
- 产物：单上下文为仓库根 GLOSSARY.md（纯术语，禁实现细节）+ docs/adr/；多上下文（根有 GLOSSARY-MAP.md）各上下文 src/<context>/GLOSSARY.md 与 docs/adr/，根 docs/adr/ 只放系统级决策；懒创建。

### triage
- 定位：把 issue / 外部 PR 推过状态机，产出 agent 可直接执行的 brief。
- 触发：用户 slash `/triage` + 自然语言意图。
- 流程：展示三桶待办（未打标/needs-triage/报告者有新回复的 needs-info）最旧优先→读全文做冗余检查与 prior rejection 检查（.out-of-scope/）→给类别+状态建议等维护者指示→验证声明（bug 复现、PR checkout 跑测试）→需要时调 grilling+domain-modeling 访谈→落地。
- 机制：2 类别（bug/enhancement）× 5 状态（needs-triage/needs-info/ready-for-agent/ready-for-human/wontfix）状态机；PR 视为"带代码的 issue"走同一机器，外部 PR 是否纳入队列取决于 tracker 配置（默认 off），显式点名的 PR 一律 triage；wontfix 三种情形均关闭 issue（拒 enhancement 另写 .out-of-scope/ 并链接）；AI 评论强制带免责声明前缀；支持"move #42 to X"快速覆写。
- 产物：tracker 标签变更、agent brief / triage notes 评论；被拒 enhancement 写入 .out-of-scope/。

### improve-codebase-architecture
- 定位：扫描代码库找"深化机会"（浅模块→深模块），可视化 HTML 报告呈现候选，选中后访谈细化。
- 触发：用户 slash `/improve-codebase-architecture`。
- 流程：先定范围（用户指定或 git log 热点）→派全新上下文 subagent 探索摩擦点、对可疑浅模块做 deletion test→生成 HTML 报告（Tailwind/Mermaid 走 CDN，每候选一张卡：文件/问题/方案/收益/前后对比图/推荐徽章）写 OS 临时目录并自动打开→用户选中后调 grilling 细化。
- 机制：强制 codebase-design 词汇（module/interface/depth/seam/adapter/leverage/locality）；选候选前禁提接口方案（Do NOT propose interfaces yet），用户选定后才进 grilling/codebase-design 设计接口；与 ADR 冲突的候选标注警告；承重拒绝记 ADR 防复荐；报告不落仓库。是勘测不是救援。
- 产物：`<tmpdir>/architecture-review-<timestamp>.html`；后续 GLOSSARY.md 更新与 ADR。

### setup-matt-pocock-skills
- 定位：一次性仓库初始化（issue tracker、triage 标签、领域文档布局），其他 engineering skill 的前置。
- 触发：用户 slash `/setup-matt-pocock-skills`，每仓一次。
- 流程：探索现状（git remote、AGENTS.md、GLOSSARY、monorepo 信号）→逐节反问（选 tracker：GitHub/GitLab/本地 markdown/自定义，远端须验证 gh/glab 可达；triage 标签；文档布局）→展示草稿确认→写入。选 GitHub/GitLab 且无对应 remote 时向用户要 URL 并 git remote add origin（如需先 git init）；发现 legacy CONTEXT.md/CONTEXT-MAP.md 提议 git mv 重命名为 GLOSSARY 名并改写 docs/agents/domain.md 引用（offer 非强制）。
- 机制：prompt 驱动非确定性脚本；探索已定的节直接跳过。
- 产物：docs/agents/issue-tracker.md、domain.md、triage-labels.md（条件性）+ CLAUDE.md/AGENTS.md 的 Agent skills 块 + tracker 标签。

### to-spec
- 定位：把当前对话综合成 spec 发到 tracker，不做访谈只做合成。
- 触发：用户 slash `/to-spec`。
- 流程：先探索代码库（用术语表词汇、尊重 ADR）→勾画测试 seam（复用既有、尽量高层、越少越好理想为 1）并向用户确认（唯一反问点）→按模板写 Problem/Solution/编号 User Stories/Implementation Decisions/Testing Decisions（只测外部行为）/Out of Scope→发布打 ready-for-agent 标签。
- 机制：明确禁止访谈用户；正文禁写文件路径和代码片段（易过期），prototype 决策密集片段例外；产出即 agent-ready，无需再 triage。发布受外发授权门约束：远程 tracker 须先确认，用户禁止上传时改本地文件或仅对话内输出。
- 产物：tracker 上一条带 ready-for-agent 标签的 spec issue。

### to-tickets
- 定位：把计划/spec 拆成 tracer-bullet 垂直切片票，每张声明 blocking 边。
- 触发：用户 slash `/to-tickets`。
- 流程：从对话取材（传引用则拉全文和评论）→可选探索找 prefactor 机会→拆垂直切片（每片贯穿 schema/API/UI/tests 全层、独立可演示、单个新上下文窗口装得下，prefactor 排最前）→编号列表呈现反问粒度/阻塞边→迭代到批准→按依赖序发布。
- 机制：宽重构例外——全库机械改动走 expand–contract 三段（新增并存→分批迁移→删旧），批间保 CI 绿；批次自身无法保绿时保留顺序、共享集成分支，全部批次 block 最终 integrate-and-verify 票，绿仅在该票承诺。禁写易过期路径/代码片段，prototype 决策密集片段（state machine/reducer/schema/type shape）例外须注明来源、只留决策部分非可运行 demo；禁关闭或修改父 issue。
- 产物：本地 `.scratch/<slug>/issues/NN-*.md`（依赖序编号）或 tracker 带阻塞关系的子 issue 集。

### implement
- 定位：逐票执行器，单上下文实现一块工作。
- 触发：用户 slash `/implement`。
- 流程：拉 ticket 先报标题（歧义反问）→在预约定 seam 上调 tdd 红绿推进→定期跑类型检查和单测、结束跑全量→调 code-review 双轴评审→仅用户授权时提交当前分支，修复追加 commit。
- 机制：SKILL.md 仅 17 行极简骨架，重活委派 tdd + code-review；多会话逐票路线票间 /clear、每票全新窗口，单会话短路径直接原上下文实现。顺序以 SKILL.md 为准：先 code-review 后 commit；commit 受提交授权门约束，未授权不提交、保留工作树。
- 产物：评审后的实现 commit + 评审修复 commit（均以用户授权提交为前提）。

### implement-spec
- 定位：编排器模式，一次实现整个 spec。
- 触发：用户 slash `/implement-spec`。
- 流程：读任务图算 frontier（阻塞全清的可选票）→建集成分支→每票派全新上下文 implementer subagent（各自独立 worktree+分支，调 tdd，报告前把集成分支 tip 合回自己）→merger subagent 专职合入→首次合并后即开 draft PR（tracker 以 PR 结项或用户要求时；无领先 commit 的分支开不了 PR）→frontier 变化即启动新 implementer 保持最大并发→全部完成后对集成分支跑 code-review、问题交单个新 implementer 修完→draft 转 ready→清理 worktree。
- 机制：任务图+frontier 调度、worktree 隔离、merger 专职合并；implementer 开工前确认 worktree 基于集成分支（否则 reset onto it）；与 subagent 只传 context pointer 不复制信息。
- 产物：一条集成分支（含全部 ticket 实现）、可选 draft→ready PR、tracker 关单。

### wayfinder
- 定位：为超出单会话容量的大工程绘"共享地图"（tracker 上的决策 ticket 图），产出决策而非交付物。
- 触发：用户 slash `/wayfinder`；带松散想法=绘地图，带地图 URL/编号=推进地图。
- 流程（绘图）：grilling 钉死 destination→广度优先铺 frontier（无迷雾则停下反问）→建 wayfinder:map 地图 issue（五节）→建子票接阻塞边→research 票并行派 subagent 解决（成果落一次性 research/<name> 分支，不开 PR 不合并；push 由用户人工执行）→停，绘图会话不亲手解票。（推进）：每会话最多解一票（research 票除外），按 wayfinder:<type> 标签（research/prototype/grilling/task）处理，答案发 resolution comment、关票、地图追加指针；决策使其他票失效时更新或删除那些票，超出 destination 的票关闭并记 Out of scope。
- 机制：fog of war——问题能精确表述才建票；assignee 即 claim 支持多会话并发；地图是索引不是存储；全程用名字引用禁裸 id。
- 产物：tracker 地图 issue+决策子票+resolution 评论、research 分支（push 由用户人工执行）；地图清空后交接 /to-spec。副作用含更新/删除失效票据，受外发授权门约束；agent 禁 push。

### retro
- 定位：会话复盘，改进的是 agent 环境（导航/检查/规范/steering/工具）不是代码。
- 触发：用户 slash `/retro`。
- 流程：调 writing-for-agents 取写作指南→读会话一手材料→按七类找候选（Navigation/Automated checks/Coding standards/Global AGENTS.md/Tool economy/No-ops/Information access）→按严重度排序呈现，不擅自落盘。
- 机制：机械性违规一律建确定性检查（linter/pre-commit/CI），CODING_STANDARDS.md 只留判断性规则；实现 agent 上下文压力最大、评审 agent 只看 diff 压力最小，故规范由评审侧执行。
- 产物：按严重度排序的改进候选清单。

---

## 二、Engineering — 模型调用型（9）

### prototype
- 定位：一次性原型回答一个具体设计问题。
- 触发：模型自动（验证状态模型手感或探索 UI 外观）。
- 流程：双分支门控——LOGIC（状态/逻辑对不对）→隔离成可移植纯模块（reducer/状态机）+单文件 HTML（自由按钮+分 tab 场景演练）；UI（该长什么样）→默认 3 个上限 5 个结构截然不同的变体，挂现有路由 `?variant=` 切换+底部浮动切换条；确无现有页面可嵌时才按项目路由约定新建 throwaway 临时路由（最后手段，路径/文件名含 prototype，选前须再自查确无可嵌页面）。
- 机制：默认无持久化无测试无抽象；验证后决策折入真实代码，原型整体提交 main 之外的 throwaway 分支留一手资料（受提交授权门约束）；结论（verdict+所解决问题）写入 implementation issue 或 commit，issue 留指向该分支的 context pointer。
- 产物：LOGIC 为双击即开单 HTML；UI 为同路由多变体+切换组件；main 只留验证后的决策。

### diagnosing-bugs
- 定位：疑难 bug / 性能回归的六阶段纪律，核心"先建反馈回路再假设"。
- 触发：模型自动（diagnose/debug、报错、失败、变慢）。
- 流程：P1 建回路（10 手段按序：失败测试→curl→CLI diff→无头浏览器→trace 回放→最小 harness→fuzz→bisect→差分→HITL 脚本），标准已跑过/能变红/确定性/秒级/agent 可独立运行；P2 复现并裁剪到最小仍红；P3 生成 3–5 个可证伪排序假设展示给用户；P4 插桩，每探针对应一个预测、一次只改一个变量；P5 有 seam 先写回归测试再修，无 seam 本身作为发现记录；P6 清理（原始复现转绿、grep 删 [DEBUG-xxxx] 日志、commit 写明正确假设）。
- 机制：无红回路禁止进入假设阶段；无法建回路时停下明说、列已尝试项，向用户要可复现环境访问/脱敏捕获物（HAR/日志/core dump/带时间戳录屏）/临时生产插桩许可；非确定性 bug 目标是拉高复现率；输出先脱敏。
- 产物：可复跑反馈回路命令、最小化复现、回归测试（或 seam 缺失记录）、修复 commit/PR。

### research
- 定位：调研委派给后台全新上下文 agent，只认高信任一手来源。
- 触发：模型自动（研究主题、收集文档/API 事实、委派阅读性工作）。
- 流程：启动后台 agent 主 agent 不阻塞→只对照一手来源（官方文档/源码/规范/第一方 API），每条论断追溯到拥有它的源头，拒二手转述→写成单个 Markdown 逐条带引用→落仓库既有笔记惯例位置。
- 机制：后台+新鲜上下文委派；一手来源强制；每条 claim 必须带引用。全文仅 12 行。
- 产物：一个带逐条来源引用的 Markdown 调研文件。

### tdd
- 定位：红→绿循环参考规范，产出"值得保留的测试"。
- 触发：模型自动（test-first、red-green-refactor、集成测试）。
- 流程：读 GLOSSARY.md 使测试命名匹配领域语言→写任何测试前先列待测 seam 并与用户确认（每 seam 附"能抓住什么/漏掉什么"），未确认不写测试→每周期一个 seam、一个测试、一个最小实现，垂直切片。
- 机制：seam 预确认门控；三大反模式——实现耦合（重构即碎）、同义反复（断言按代码同样方式重算期望值）、水平切片（先写全部测试再写全部实现）；重构不属本循环，归 code-review。
- 产物：公共接口 seam 上、读起来像规格说明的行为测试+最小实现。细则 tests.md/mocking.md。

### domain-modeling
- 定位：主动构建和打磨项目领域模型。
- 触发：模型自动（讨论术语、编写/修改 GLOSSARY.md、记录/修改 ADR）；只读词汇表不算。
- 流程：用户用词与词汇表冲突立即指出要求裁决→模糊/过载术语提精确规范名→用边界场景压测领域关系→陈述与代码矛盾时交叉核对摆出冲突→术语确定即时更新 GLOSSARY.md 不攒批。
- 机制：ADR 三重门控（难逆转+缺上下文会惊讶+真实权衡）；文件懒创建；GLOSSARY.md 严禁混入实现细节；支持 monorepo 多上下文（GLOSSARY-MAP.md）。
- 产物：GLOSSARY.md 与 docs/adr/NNNN-*.md；多上下文按 GLOSSARY-MAP.md 定位各 src/<context>/，根 docs/adr/ 仅系统级决策。

### codebase-design
- 定位：深模块设计的共享词汇与原则库（小接口背后藏大量行为）。
- 触发：模型自动（设计/改进模块接口、找加深机会、定 seam、提升可测性）；也被 tdd 等作词汇参考。
- 流程：固定术语 Module/Interface/Implementation/Depth/Seam/Adapter/Leverage/Locality，禁漂移到 component/service/API→接口三问（能否减方法、简参数、藏更多复杂度）→deletion test 判模块价值→可测性三原则（接受依赖不创建、返回结果不产副作用、小表面积）。
- 机制：depth 定义为接口处的杠杆；"一个 adapter 是假想 seam，两个才是真 seam"；深入场景走 DEEPENING.md 或 DESIGN-IT-TWICE.md（并行 3+ subagent 各带不同约束产出截然不同接口方案再对比推荐）。
- 产物：无固定文件，输出接口设计方案与词汇一致的架构讨论。

### code-review
- 定位：双轴评审固定点到 HEAD 的 diff——Standards（仓库规范+Fowler 坏味道基线）与 Spec（是否忠实实现原始 issue/spec）。
- 触发：模型自动（评审分支/PR/进行中改动、"review since X"）；依赖 issue tracker 配置。
- 流程：用户未给固定点先问→git rev-parse 验证引用可解析且 diff 非空（坏引用/空 diff 主流程立即失败，不进并行子代理）→三点 diff `git diff <point>...HEAD`→spec 来源按序找（commit issue 引用→用户路径→docs/specs→问用户）→两个全新上下文 subagent 并行、各限 400 词、互相隔离→按两节原样聚合，每轴独立报发现数与最严重问题。
- 机制：双轴并行隔离防互相污染；禁合并或跨轴重排；无 spec 时先问用户，确认没有则跳过 Spec 子代理并在报告注明 no spec available；仓库规范覆盖坏味道基线；基线永远是判断题非硬违规。编排器兜底：无独立 Spec 时由编排器以已确认需求补审 Spec 轴，最终报告不得缺该轴；纯工作树改动不调用本 skill，由编排器直接两轴审查。
- 产物：双轴并列评审报告（对话内呈现）。

### pr
- 定位：PR 正文三段式模板。
- 触发：模型自动（写 PR body）。
- 流程：Summary（选最小可视化视图讲清变更——伪代码/调用树/组件树/文件树/Mermaid/diff 形状）→Evidence（before/after 对照，截图 S 级、执行证据 A 级）→Merge Danger（单向门/双向门+一词爆炸半径）。
- 机制：视图选型判断，几乎不会全用；用 GLOSSARY.md 领域语言，跳过铺垫。
- 产物：三段式 PR body Markdown（Summary/Evidence/Merge Danger）。

### wizard
- 定位：生成交互式 bash 向导，带人类完成只有人能做的操作（开基础设施、配凭证/CI secrets、走第三方控制台、一次性迁移）。
- 触发：模型自动（上述人工流程场景）；禁用于 agent 自己能执行的步骤。
- 流程：读仓库界定 stage 清单（.github/workflows 里每个 secrets.*（gh secret set）与 vars.*（gh variable set，非密）引用都是必须产出的值）→stage 清单向用户展示确认，可增删重排→每 stage 写精确人类路径（开哪个 URL→点什么→值填哪），禁编造→复制 template.sh 只改 STAGES 区，用库 helper（ask_secret/write_env/set_secret/confirm）→bash -n + shellcheck 验证，静态追踪每个值落点与 CI 引用精确匹配，不端到端自跑。
- 机制：模板库区永不手改；先开 URL 再要值、机密隐藏输入、不可逆动作前 confirm；默认一次性放 scratch 用完删，仅用户要可重复 setup 路径才 commit。
- 产物：一个可执行 bash 向导脚本；每个捕获值可写 .env、GitHub secret/variable、两者或无处（纯动作 stage），不必然全部落 .env+secrets。

---

## 三、Productivity（7）

### grill-me（用户调用）
- 定位：零逻辑路由，本体一条指令转发到 grilling。
- 机制：用户只需记口语化入口，能力集中在可自动触发的 grilling。
- 产物：无独立产物，输出即 grilling 的多轮问答。

### grilling（模型调用）
- 定位：可复用访谈原语，被 grill-me/grill-with-docs/triage/wayfinder/improve-codebase-architecture 共用。
- 流程：议题建模为设计树→算 frontier→一轮编号列出全部可问题、每题附推荐答案（答 yes 即采纳）→重算 frontier 循环→frontier 空且用户确认共识才结束。
- 机制：事实与决策分离——查事实派 subagent，决策必须用户拍板。
- 产物：无文件，逐轮编号问答与最终共识。

### handoff（用户调用）
- 定位：当前会话压缩成交接文档给新 agent。
- 流程：含 suggested skills 节；已有产物（spec/plan/ADR/commit/diff）只引用路径不复制；脱敏 key/密码/PII；按用户参数裁剪侧重。
- 机制：存 OS 临时目录，禁写工作区。
- 产物：一份 Markdown 交接文档，落系统临时目录。

### teach（用户调用）
- 定位：当前目录变有状态多会话教学工作区。
- 流程：先追问学习动机写 MISSION.md→搜集高信任资源登记 RESOURCES.md（禁依赖参数化知识）→读 learning-records 算最近发展区选"刚好够挑战"的下一课→每课产出一个 HTML 文件（先教后练），链接共享 stylesheet 与 assets/ 可复用组件（非孤立自包含，复用是默认）→沉淀 reference/*.html 速查。
- 机制：用检索练习/间隔/交错制造"合意困难"；测验选项等词数、答案位置随机。
- 产物：MISSION.md、RESOURCES.md、NOTES.md、lessons/*.html、reference/*.html、learning-records/*.md、assets/*。

### to-questionnaire（用户调用）
- 定位：独自答不了的决策变成给他人异步填的问卷。
- 流程：核心"Grill the send, not the subject"——只访谈发送侧（收件人是谁、要拿回什么），不问主题本身。
- 机制：按重要性降序（异步可能只有一轮）、每题单一意图、题下留作答桩、易误读处附 why this matters。
- 产物：当前目录 to-questionnaire-<slug>.md。

### wait-what（用户调用）
- 定位：没听懂 agent 上一条消息时的紧急刹车。
- 机制：本体是一段注入的"用户台词"，要求补上下文重述，强制 ASD-STE100 简化技术英语 + GLOSSARY.md 统一术语（多词汇表按 GLOSSARY-MAP.md 定位）。
- 产物：无文件，输出符合简化英语与术语表的重述消息。

### writing-for-agents（模型调用）
- 定位：写给 agent 消费的文档（skill/AGENTS.md/指针 doc）的方法论。
- 流程：权衡 context load（常驻 token）与 cognitive load（人的记忆索引）；信息阶梯 in-file step > in-file reference > 指针后 disclosed reference；每步写高要求完成判据防 premature completion；leading word 收拢复述、正向表述替代否定禁令；单一真源、删 no-op 整句。
- 机制：SKILL-MECHANICS.md 渐进披露——model-invoked（有 description、常驻上下文）与 user-invoked（零上下文负载）的取舍，router skill 收敛记忆负担。
- 产物：无直接产物，指导产出更可靠的 skill/规则文档。

---

## 四、Misc（4，均模型调用）

### git-guardrails-claude-code
- 定位：装 PreToolUse 钩子拦截危险 git 命令（所有 git push 变体含 --force、reset --hard、clean -f/-fd、branch -D、checkout . / restore .）。
- 流程：问安装范围→复制 block-dangerous-git.sh→合并进 settings.json→喂 JSON 验证 exit 2。
- 机制：执行前硬门禁。
- 产物：目标位置的 block-dangerous-git.sh + settings.json hook 配置。

### migrate-to-shoehorn
- 定位：测试文件 `as` 断言迁移为 @total-typescript/shoehorn。
- 流程：`as Type`→fromPartial()（部分数据仍类型检查）、`as unknown as Type`→fromAny()（故意错数据保补全）、fromExact 强制完整→迁移后跑 type check 验证。
- 机制：铁律仅限测试代码，禁生产代码。
- 产物：迁移后的测试文件 + 新增依赖。

### scaffold-exercises
- 定位：按课程计划批量生成练习目录骨架（exercises/XX-section/XX.YY-exercise/）；每练习至少一个变体子目录，lint 要求 problem/、explainer/、explainer.1/ 至少其一，stub 默认 explainer/，非三种必须齐全。
- 流程：内嵌 lint 规则作验收，跑 `pnpm ai-hero-cli internal lint` 迭代到通过后提交。
- 机制：移动必须 git mv 保历史。
- 产物：exercises/ 目录树与 readme stub + lint 通过后的 commit。

### setup-pre-commit
- 定位：JS/TS 仓库一键装 Husky+lint-staged+Prettier。
- 流程：按 lockfile 探测包管理器→husky init→pre-commit 先 lint-staged（只作用 staged 的快速格式化）再全量 typecheck/test→提交本身穿过新钩子即冒烟测试。package.json 无 typecheck 或 test 脚本时省略 hook 对应行并告知用户，不无条件全量跑。
- 产物：.husky/pre-commit、.lintstagedrc、.prettierrc（按需）、package.json prepare 脚本、一条验证性 commit。

---

## 五、In-progress（9，Beta 试验区，不入 plugin 分发，须单独安装）

### chief-of-staff（用户调用）
- 定位：主 agent 当"幕僚长"，工作委派 subagent、只传 context pointer。
- 机制：维护带日期互链 wiki（只写历史不写现状，每条断言带日期/commit 引用，变更标 superseded）；约 1/5 会话做复盘，复盘候选由本 agent 自行裁决并直接推进（替代 retro 呈用户步骤）；变更自身环境/工具须先 offer 给用户，接受后才委派。
- 产物：互链 markdown wiki（index.md + 单主题页）。

### claude-handoff（用户调用）
- 定位：handoff 摘要存临时目录后直接 `claude --bg` 启动后台 agent 立即接手，必须 -n/--name 给描述性名称（决定 job list/session picker/终端标题显示名）。
- 机制：传文件防 shell 展开；摘要会成为 agent prompt，须脱敏 API key/密码/PII；区别于 handoff 只产文档。
- 产物：临时目录摘要文件 + 一个后台会话。

### loop-me（用户调用）
- 定位：拷问式访谈把生活重复模式提炼成实现者零提问的 workflow 规格；访谈推进中可创建/编辑/删除 workflow spec。
- 机制：共享词汇 Trigger（事件优于定时）/Checkpoint（人审点）/Push right（人审后置一次问全）/Brief；不强制任何结构——无 AI、无 checkpoint、无 schedule 亦可，除非访谈表明需要。
- 产物：workflows/*.md + NOTES.md。

### perfect-docs（唯一可模型触发的 beta）
- 定位：库文档站目标态标尺（quick starts/Learn/Guides/Reference 四区）；触发含编写/重组文档与添加检查。
- 机制：每个事实只有一个 home 其余只链接；无环学习图禁 forward mention；5 项 CI 检查违规即 fail build（示例代码过编译、每 export 有手写 entry 双向覆盖、Learn/Guides 的 export 提及链到 entry 且 entry 链回 Learn、内链锚点可达、离开 URL 清单的页面或锚点须有 redirect/alias）。
- 产物：文档站审计 findings。

### setup-ts-deep-modules（用户调用）
- 定位：接 dependency-cruiser 强制 TS 包成深模块——实现藏子目录、外部只经根级入口。
- 机制：4 条 error 规则（入口边界/包内自由/测试走入口/禁循环）；证明规则生效（干净通过→加深层 import 必须 fail→还原）；反对 barrel 文件。副作用：安装 dependency-cruiser devDependency；lint:boundaries 并入既有 umbrella check 命令（无 umbrella 则告知用户自接 CI，禁动 tsconfig/path aliases）；在 CLAUDE.md（否则 AGENTS.md，均无则创建）加 packages README 指针。
- 产物：.dependency-cruiser.cjs、lint:boundaries 脚本、example 包、packages README。

### software-factory（用户调用）
- 定位：设计"软件工厂"（ticket/PR/定时任务→已合并代码的 agent 系统）的规范语言。
- 机制：Task/Trigger/Run/Runner + 五类服务槽位；Start slow 一次加一个触发器限流，三道刹车（自动检查/自动评审/人工评审）；原则"买服务、建任务"；Run 从不等人类。
- 产物：白板设计非代码。完成条件=每个服务槽位选定产品（observability 平台可显式 none）且每个 task/ticket source 答全五问（什么触发/读写哪些服务/后继触发什么/人在哪重新介入/什么阻止两个 run 重复工作），ticket source 另答防重复开票。

### writing-beats（用户调用）
- 定位：写作 exploit 阶段，把固定原材料堆组装成"beat 之旅"；先确认读者已有知识，输出独立文章文件。
- 机制：grounding——概念先被 ground 才能被后续 beat 依赖；每轮出 2–3 个候选下一 beat 用户选一、只写一个即停、写前重读磁盘保留用户编辑；旅程自然结束而非堆料用尽。
- 产物：逐拍追加的文章文件。

### writing-fragments（用户调用）
- 定位：写作 explore 阶段，拷问访谈挖异构碎片（金句/半成型想法/vignette/引语/抱怨）追加单一文档，禁任何结构承诺。
- 机制：最有价值的是 leading word——为反复出现的想法铸承重隐喻词（如 tracer bullets），决定后续结构与标题；写前重读磁盘、绝对保留用户编辑；只追加原材料碎片文档，不产独立文章。
- 产物：`---` 分隔的碎片文档。

### writing-shape（用户调用）
- 定位：写作 exploit 阶段，任意格式原材料逐段塑造成文章。
- 机制："倒转的 grilling"——追问段落存在价值、拒绝弱过渡；每块形态（段落/列表/表格/callout/代码块）与用户出声辩论；堆是采石场不是剧本，可拆并改写，缺料点名让用户补或砍节。原材料对本 skill 只读，输出独立文章文件；先确立读者已有知识；写前重读、保留用户编辑。
- 产物：逐段生长的文章文件。

---

## 六、Deprecated

空归档。退役 skill 直接删除，由删除它的 changeset 说明替代者，不留尸体。