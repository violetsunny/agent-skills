#!/bin/bash
# bootstrap-deps.sh 隔离回归测试：临时 HOME + 模拟 npx，不触网、不写真实 ~/.agents
# 用法: bash test-bootstrap-deps.sh    退出码 0=全过 1=有失败
# 覆盖: 安装成功/npx 非零退出/空目录/缺 SKILL.md/多来源日志独立/幂等免 npx/MISS/MARKET/用法/HOME/失败残留重试
set -u

SUT="$(cd "$(dirname "$0")" && pwd)/bootstrap-deps.sh"
[ -f "$SUT" ] || { echo "FATAL: 找不到被测脚本 $SUT"; exit 1; }

pass=0; fail=0; tmpdirs=""
NPMODE=full; NPRC=0
ok()  { pass=$((pass+1)); printf '  ok   %s\n' "$1"; }
bad() { fail=$((fail+1)); printf '  FAIL %s\n' "$1"; }
has()   { case "$2" in *"$3"*) ok "$1";; *) bad "$1 [缺 $3]";; esac; }
hasnt() { case "$2" in *"$3"*) bad "$1 [不应含 $3]";; *) ok "$1";; esac; }
eq()    { if [ "$2" = "$3" ]; then ok "$1"; else bad "$1 [期望 $3 实得 $2]"; fi; }

cleanup() { for d in $tmpdirs; do [ -n "$d" ] && rm -rf "$d"; done; }
trap cleanup EXIT

new_home() {
  TH=$(mktemp -d "${TMPDIR:-/tmp}/dep-test.XXXXXX") || exit 1
  tmpdirs="$tmpdirs $TH"
  mkdir -p "$TH/bin" "$TH/.agents/skills"
  cat > "$TH/bin/npx" <<'FAKE'
#!/bin/bash
echo "fake-npx: $*"
mode="${FAKE_NPX_MODE:-full}"; rc="${FAKE_NPX_RC:-0}"; collect=0
for a in "$@"; do
  case "$a" in
    --skill) collect=1; continue;;
    -g|-y) collect=0; continue;;
  esac
  [ "$collect" = 1 ] || continue
  d="$HOME/.agents/skills/$a"
  case "$mode" in
    full) mkdir -p "$d"; printf '# %s\n' "$a" > "$d/SKILL.md";;
    dir-only) mkdir -p "$d";;
    partial) mkdir -p "$d"; printf 'readme\n' > "$d/README.md";;
    none) : ;;
  esac
done
exit "$rc"
FAKE
  chmod +x "$TH/bin/npx"
  NPMODE=full; NPRC=0
}

run_sut() {
  OUT=$(HOME="$TH" PATH="$TH/bin:$PATH" FAKE_NPX_MODE="$NPMODE" FAKE_NPX_RC="$NPRC" bash "$SUT" "$@" 2>&1)
  RC=$?
}

echo "T1 安装成功（npx exit 0 + SKILL.md 落地）"
new_home
run_sut grill-me
has "报 DONE" "$OUT" "[DEP-INIT-DONE] grill-me"
eq "退出码 0" "$RC" "0"
if [ -f "$TH/.agents/skills/grill-me/SKILL.md" ]; then ok "SKILL.md 已落地"; else bad "SKILL.md 未落地"; fi

echo "T2 npx 非零退出不得报成功（即使产物齐全）"
new_home
NPRC=1
run_sut grill-me
has "报 FAILED" "$OUT" "[DEP-INIT-FAILED] grill-me"
hasnt "不得报 DONE" "$OUT" "[DEP-INIT-DONE]"
eq "退出码 1" "$RC" "1"

echo "T3 已存在空目录不算已装，应补装"
new_home
mkdir -p "$TH/.agents/skills/grill-me"
run_sut grill-me
hasnt "空目录不判 OK" "$OUT" "[DEP-INIT-OK]"
has "触发安装" "$OUT" "[DEP-INIT-RUN]"
has "装成报 DONE" "$OUT" "[DEP-INIT-DONE] grill-me"

echo "T4 目录有文件但缺 SKILL.md 不算已装"
new_home
mkdir -p "$TH/.agents/skills/grill-me"
printf 'readme\n' > "$TH/.agents/skills/grill-me/README.md"
run_sut grill-me
hasnt "缺 SKILL.md 不判 OK" "$OUT" "[DEP-INIT-OK]"
has "触发安装" "$OUT" "[DEP-INIT-RUN]"
has "装成报 DONE" "$OUT" "[DEP-INIT-DONE] grill-me"

echo "T5 安装后仍是空目录必须 FAILED"
new_home
NPMODE=dir-only
run_sut grill-me
has "报 FAILED" "$OUT" "[DEP-INIT-FAILED] grill-me"
hasnt "不得报 DONE" "$OUT" "[DEP-INIT-DONE]"
eq "退出码 1" "$RC" "1"

echo "T6 安装后缺 SKILL.md 必须 FAILED"
new_home
NPMODE=partial
run_sut grill-me
has "报 FAILED" "$OUT" "[DEP-INIT-FAILED] grill-me"
hasnt "不得报 DONE" "$OUT" "[DEP-INIT-DONE]"
eq "退出码 1" "$RC" "1"

echo "T7 多来源同秒安装日志互不覆盖"
new_home
run_sut grill-me ponytail
has "源1 DONE" "$OUT" "[DEP-INIT-DONE] grill-me"
has "源2 DONE" "$OUT" "[DEP-INIT-DONE] ponytail"
logs=$(printf '%s\n' "$OUT" | grep 'DEP-INIT-RUN' | sed 's/.*日志: //; s/）.*//')
eq "两条 RUN 各带日志" "$(printf '%s\n' "$logs" | grep -c .)" "2"
l1=$(printf '%s\n' "$logs" | sed -n 1p)
l2=$(printf '%s\n' "$logs" | sed -n 2p)
if [ -n "$l1" ] && [ "$l1" != "$l2" ]; then ok "日志路径互异"; else bad "日志路径冲突 [$l1] [$l2]"; fi
if [ -s "$l1" ]; then ok "日志1非空"; else bad "日志1空或缺失"; fi
if [ -s "$l2" ]; then ok "日志2非空"; else bad "日志2空或缺失"; fi
if grep -q 'mattpocock/skills' "$l1" 2>/dev/null; then ok "日志1保留本源输出"; else bad "日志1内容被覆盖"; fi
if grep -q 'DietrichGebert/ponytail' "$l2" 2>/dev/null; then ok "日志2保留本源输出"; else bad "日志2内容被覆盖"; fi

echo "T8 已装幂等跳过，且不因缺 npx 报 FATAL"
new_home
mkdir -p "$TH/.agents/skills/grill-me"
printf '# grill-me\n' > "$TH/.agents/skills/grill-me/SKILL.md"
OUT=$(HOME="$TH" PATH="/usr/bin:/bin" bash "$SUT" grill-me 2>&1); RC=$?
has "已装报 OK" "$OUT" "[DEP-INIT-OK] grill-me"
hasnt "不触发安装" "$OUT" "[DEP-INIT-RUN]"
hasnt "缺 npx 不 FATAL" "$OUT" "[DEP-INIT-FATAL]"
eq "退出码 0" "$RC" "0"

echo "T9 无源映射报 MISS 且退出 1"
new_home
run_sut no-such-skill-xyz
has "报 MISS" "$OUT" "[DEP-INIT-MISS] no-such-skill-xyz"
eq "退出码 1" "$RC" "1"

echo "T10 内部市场 skill 只提示不计失败"
new_home
run_sut zh-code-reviewer
has "报 MARKET" "$OUT" "[DEP-INIT-MARKET] zh-code-reviewer"
eq "退出码 0" "$RC" "0"

echo "T11 用法错误退出 90"
new_home
OUT=$(HOME="$TH" PATH="$TH/bin:$PATH" bash "$SUT" 2>&1); RC=$?
eq "无参数退出 90" "$RC" "90"
OUT=$(HOME="$TH" PATH="$TH/bin:$PATH" bash "$SUT" --all grill-me 2>&1); RC=$?
eq "--all 混用退出 90" "$RC" "90"

echo "T12 HOME 未设报 FATAL 退出 90"
OUT=$(env -u HOME PATH="/usr/bin:/bin" bash "$SUT" grill-me 2>&1); RC=$?
has "报 FATAL" "$OUT" "[DEP-INIT-FATAL]"
eq "退出码 90" "$RC" "90"

echo "T13 失败残留后重试必须重装，不得凭残留 SKILL.md 误判已装"
new_home
NPRC=1
run_sut grill-me
has "首装报 FAILED" "$OUT" "[DEP-INIT-FAILED] grill-me"
if [ -f "$TH/.agents/skills/grill-me/SKILL.md" ]; then ok "失败但残留 SKILL.md（构造前提）"; else bad "前提不成立：无残留"; fi
NPRC=0
run_sut grill-me
hasnt "重试不得判 OK" "$OUT" "[DEP-INIT-OK]"
has "重试触发重装" "$OUT" "[DEP-INIT-RUN]"
has "重装成功报 DONE" "$OUT" "[DEP-INIT-DONE] grill-me"
eq "重试退出码 0" "$RC" "0"
run_sut grill-me
has "成功后幂等 OK" "$OUT" "[DEP-INIT-OK] grill-me"
hasnt "成功后不再重装" "$OUT" "[DEP-INIT-RUN]"

printf '\n通过 %d / 失败 %d\n' "$pass" "$fail"
[ "$fail" -eq 0 ] || exit 1
exit 0
