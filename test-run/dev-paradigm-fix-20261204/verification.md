# dev-paradigm 修复验收 2026-12-04 17:58

## 长度门
commands/dev-paradigm.md 行数:      182
docs/dev-paradigm.md 字符:     1999
docs/dev-paradigm.md 行数:       35

## 副本一致性
repo command == self-skills command
repo command == runtime command
repo command == runtime skill command
skill 全目录零漂移（除 _mideameta.json）

## 隔离测试
repo 副本: 38/38 通过, exit 0（bootstrap-tests.txt）
runtime 副本: 38/38 通过, exit 0（bootstrap-tests-runtime.txt）
RED 基线: 修复前 21 通过/17 失败，失败集中在 T2-T7

## 空白检查
git diff --check 无输出

## 未端到端验证项（显式标注）
- 真实 npx skills 安装链：测试用模拟 npx，未触网、未真装任何 skill；真实网络/lock 路径行为 not measured。
- 远程 tracker 发布确认门：未真连 GitHub/Linear 跑 to-spec/to-tickets，实际发布拦截效果 not measured，仅核验条文存在。
- 路由语义：命令/SKILL/摘要为文档规则，无自动化端到端执行验证；靠 grep 核验五项裁决+外发门存在、旧无条件串票与 -d 判定残留为 0。
- 摘要语义偏差修正：人工逐条比对 command 原文，未做自动化语义校验。
- 静态检查：shellcheck 未安装，仅 bash -n 语法检查通过。

## 改动清单
- self-skills/dev-paradigm-matt/scripts/bootstrap-deps.sh：已装判定改 SKILL.md；捕获 npx 退出码；日志名带源 slug 防同秒覆盖；FAILED 文案含退出码。
- self-skills/dev-paradigm-matt/scripts/test-bootstrap-deps.sh：新增隔离回归测试（12 组 38 断言）。
- commands/dev-paradigm.md：依赖判定改 SKILL.md；提交授权门扩为提交与外发授权门；规格层拆「只要 Spec」与「需要 tickets」。
- self-skills/dev-paradigm-matt/SKILL.md：同上三项 + DONE/FAILED/MARKET 复查口径 + 路径 B 票据条件化 + 出口条件化。
- self-skills/dev-paradigm-matt/references/matt-skills-capabilities.md：implement 顺序纠正为先 review 后 commit（原文误称上游冲突）；to-spec 机制补外发门。
- docs/dev-paradigm.md：重写为 1999 字符速查，标明非独立执行指令；修正 7 处语义偏差；保留五项裁决+外发门。
- 同步副本：~/.agents/commands/dev-paradigm.md、~/.agents/skills/dev-paradigm-matt/（SKILL.md、dev-paradigm-command.md、scripts/、references/）。
