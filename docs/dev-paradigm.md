# dev-paradigm 路由速查

非独立执行指令；详见 commands/dev-paradigm.md。判层→最短路径→调首个 skill。缺 skill 跑 bootstrap-deps.sh 补装（判定 SKILL.md），失败转人工。

## 0 前置
初始化=根 CLAUDE/AGENTS.md 含 ## Agent skills + docs/agents/issue-tracker.md+domain.md（装 triage 加 triage-labels.md）。缺任一先 setup-matt-pocock-skills。只读/审查或禁写入只报缺口，不写仓库。

## 1 需求层
事实疑问先调查再定层；模糊想法→idea-refine。
小=目标单一+单模块+无跨人跨天+无新概念，任一不满足→中大型。清晰=对象+行为+验收+无分歧全；样例范围不明先问。
模糊：小→grill-me；中大型→grill-with-docs；需显式确认门→interview-me；概念混乱→domain-modeling。

## 2 规格层
任一进入：跨模块顺序依赖/跨天/多人跟踪/列不出边界验收。
只要 Spec→to-spec 不自动拆票；需 tickets/优先级阻塞管理→to-spec→to-tickets（triage 只外来 issue）。远程 tracker 发布前须确认，禁上传改本地文件。
分流：太大→planning-and-task-breakdown（已有计划禁覆盖）；数字质量门/批量→constraint-driven-development；API 契约/兼容性→api-and-interface-design；新模块/大重构→codebase-design；陌生/超大→wayfinder；不可逆/爆炸半径大→定稿前 doubt-driven-development（≤3轮）。范围集中验收明确可跳过。

## 3 实现层
入口：边界清晰+已决定是否需 Spec/tickets/架构+可执行改动。prototype/implement 前叠 ponytail（full；要求完整不叠）；超300行/跨文件加 incremental-implementation。
POC→prototype；生产→implement；高风险→tdd；权威出处→source-driven-development。
批量：Spec 或已确认执行计划+干净基线+明确审批缺一即停；仅授权才独立提交，禁 push。
根因不明/现象不稳/性能并发时序→diagnosing-bugs；merge 冲突交用户逐项裁决，未裁决不改不 stage 不 continue 不提交不 abort。

## 4 校验层
超1000行先拆再审。code-review+ponytail-review（只列可删复杂度）+lint/typecheck/tests/build；需动手简化才用 code-simplification。未提交改动同样审（git diff、--cached、未跟踪文件），不为跑 review 擅自提交。
超300行/跨模块/认证支付数据部署可扇出评审，Critical NO-GO。Java 加 java-code-review，中文报告加 zh-code-reviewer。出口附证据，未实测标 not measured；人工验证未回贴不宣布完成。
回流：缺陷→implement；根因不清→diagnosing-bugs；边界错→需求/规格。

## 5 收尾层
昂贵决策→documentation-and-adrs；交接→handoff；发版→/dev-commit→changelog-generator→maven-dependency-audit（大升级 java-migration）；架构整治→improve-codebase-architecture；审计→ponytail-audit；台账→ponytail-debt；下线迁移→deprecation-and-migration；静默降级→observability-and-instrumentation；复盘→retro；调研→research。
技术栈命中才叠不改层序：Java 主入口 spring-boot-patterns，前端 frontend-ui-engineering，余见 command。

## 输出/约束
先报层级/路径/叠加/首个 skill；性质变化重报；≥3 决策项编号清单。
禁止：强转 Spec/重复 grill/跳验证宣布完成/prototype 当生产/重叠 skill 并列/未授权 commit 或外发/push/改 CI/CD。
