#!/usr/bin/env python3
"""渲染批次的零信任看门狗：把「渲染不得触发 file_send_limit 告警」变成可执行检查。

所有 Chrome 渲染批次一律经此入口，跑完立即比对两份客户端日志，命中可归因新增即
失败可见并停批（后续批次不得继续）。跑前日志不可读时**拒绝渲染**；跑后不可读、
或日志被轮转/重写导致增量无法完整核验，同样 exit 1，不得宣称满足。不静默放行。

用法:
    python3 dlp_watch.py [--marker 路径片段 ...] -- <渲染命令...>
    python3 dlp_watch.py --selfcheck

`--selfcheck` 只在 `--` **之前**生效；`--` 之后的同名参数属子命令，原样透传。

闸门：本脚本**不自行授予**渲染授权。须用户显式设 ARCHIFY_RENDER_APPROVED=1
（loopback_serve.require_approval 强制），本脚本只把已有环境透传给子进程。

归因：用户自己的 Chrome 也在跑，会持续产生同类审计；不按路径归因就会把背景噪声
误判成我们的渲染触发。缺省标记 `_probe-`（本 skill 探针副本前缀）与 `_chrome-`
（渲染脚本一次性 profile 前缀；2026-12-10 实证 117 条告警全落该目录、内容文件 0），
交付目录名等须用 --marker 显式追加（**不得为空串**，空串匹配一切）。真实 ES 日志的
`file send audit info` 是多行 JSON、路径在后续行且斜杠被转义为 `\\/`，故先聚成
事件块再归一斜杠匹配，不能先按关键字筛行。ZS 的 reportFileSend 行不含路径也无
request ID，**不可归因**，只作背景计数列出，不参与判定。
边界：缺省标记始终生效，--marker 只**追加**归因范围、不能把其他批次排除出去，
故**批次必须串行**（本工作流即串行，副本用后即删）；并发跑批会把另一批的
`_probe-`/`_chrome-` 告警误归因本批而停批。

日志路径可用 ZT_ES_LOG / ZT_ZS_LOG 覆盖（公司环境缺省值见 env-config.md 读取类）。
证据边界：零可归因新增只证明「本批未观察到」，不外推为所有文件所有场景必不触发。
"""

import os
import re
import subprocess
import sys
from pathlib import Path

ES_LOG = Path(
    os.environ.get(
        "ZT_ES_LOG",
        "/Library/Application Support/com.midea.zerotrust.zerosphere/logs/endpoint_security.log",
    )
)
ZS_LOG = Path(
    os.environ.get(
        "ZT_ZS_LOG",
        str(Path.home() / "Library/Application Support/ZeroSpace/log/ZeroSphere.log"),
    )
)
KEYS = ("open file:", "file send audit info", "reportFileSend")
DEFAULT_MARKERS = ("_probe-", "_chrome-")
TAIL_SCAN_LINES = 3000
EVIDENCE_MAX = 20
EVIDENCE_CHARS = 200
BLOCK_MAX_LINES = 200
TRUNC_SENTINEL = "__dlp_watch_truncated__"
RECORD_START = re.compile(r"^(?:\[\d{4}-|\d{4}-\d{2}-\d{2}T)")


def read_lines(p):
    if not p.is_file() or not os.access(p, os.R_OK):
        return None
    return p.read_text(encoding="utf-8", errors="replace").splitlines()


def log_ident(p):
    """日志身份 (dev, ino)；不可读返 None。轮转换文件后 inode 变更，行数可能反而变多。"""
    if not p.is_file() or not os.access(p, os.R_OK):
        return None
    st = p.stat()
    return (st.st_dev, st.st_ino)


def _join(cur):
    """收块；达 BLOCK_MAX_LINES 兜底截断时留标记，供 new_events 判为无法核验。

    截断块可能把 `"file"` 路径行截掉 → 告警不可归因 → 静默判过，故不得无声截断。
    """
    if len(cur) >= BLOCK_MAX_LINES:
        cur = cur + [TRUNC_SENTINEL]
    return "\n".join(cur)


def event_blocks(lines):
    """把命中关键字的行连同后续行聚成**事件块**，再交给归因。

    真实 ES 日志的 `file send audit info` 是多行 JSON：关键字行本身不含路径，
    `"file" : "..."` 在二十余行之后。先按关键字筛行会把路径行丢掉 → 告警不可归因
    → 静默判过。块止于下一条时间戳记录（ES `[YYYY-`、ZS `YYYY-MM-DDT`）或 JSON
    最外层收尾 `}`（顶格，内层缩进的 `}` 不算），并以 BLOCK_MAX_LINES 兜底截断
    （截断留 TRUNC_SENTINEL，由 new_events 显式告知，不静默判过）。
    """
    blocks, cur = [], []
    for x in lines:
        if any(k in x for k in KEYS):
            if cur:
                blocks.append(_join(cur))
            cur = [x]
            continue
        if not cur:
            continue
        if RECORD_START.match(x) or len(cur) >= BLOCK_MAX_LINES:
            blocks.append(_join(cur))
            cur = []
            continue
        cur.append(x)
        if x.rstrip() == "}":
            blocks.append(_join(cur))
            cur = []
    if cur:
        blocks.append(_join(cur))
    return blocks


def _tail(lines):
    return event_blocks(lines[-TAIL_SCAN_LINES:])


def _trunc_note(blocks):
    if any(TRUNC_SENTINEL in b for b in blocks):
        return "事件块超长截断，无法完整核验增量"
    return ""


def _tail_checked(lines, note):
    blocks = _tail(lines)
    return blocks, _trunc_note(blocks) or note


def new_events(before, after, ident_before=None, ident_after=None):
    """取新增事件块里命中告警关键字的条目。

    轮转/重写**不能只凭行数**判定：轮转后新文件行数可能多于旧文件，按行数切片会
    跳过新文件开头的告警。故须核验 inode 未变且旧内容仍是新内容前缀；任一不成立
    即无法完整核验，退回尾部扫描并显式告知——调用方须失败退出，不得放行。
    基线末行可能正被写入（半行）或正是多行事件的事件头：故前缀比对容让该行，但要求
    新内容对应行以基线末行为前缀（追加完成语义），否则判为原地重写。末行未变时整行
    排除，**除非**它是多行 JSON 事件头且后续行已追加——那须保留事件头作块上下文，
    否则路径行连同事件头一起被丢，跨基线告警漏检。
    """
    if after is None:
        return [], "日志不可读"
    if before is None:
        return _tail_checked(after, "无前置基线")
    if (
        ident_before is not None
        and ident_after is not None
        and ident_before != ident_after
    ):
        return _tail_checked(after, "日志已轮转（inode 变更），无法完整核验增量")
    if len(after) < len(before):
        return _tail_checked(after, "日志行数变短（疑似轮转），无法完整核验增量")
    n = len(before)
    if n == 0:
        blocks = event_blocks(after)
        return blocks, _trunc_note(blocks)
    if after[: n - 1] != before[: n - 1]:
        return _tail_checked(
            after, "日志已重写（旧内容非新内容前缀），无法完整核验增量"
        )
    if not after[n - 1].startswith(before[-1]):
        return _tail_checked(after, "日志已重写（末行非追加完成），无法完整核验增量")
    inc = after[n - 1 :]
    spans = len(inc) > 1 and before[-1].rstrip().endswith("{")
    if inc[0] == before[-1] and not spans:
        inc = inc[1:]
    blocks = event_blocks(inc)
    return blocks, _trunc_note(blocks)


def _norm(s):
    """归一 JSON 转义斜杠：日志里路径写作 `\\/Users\\/...`，含 `/` 的 marker 否则永不命中。"""
    return s.replace("\\/", "/")


def attributed(blocks, markers):
    """只保留能归因到本次探针副本/交付目录的事件块，排除他人 Chrome 的背景噪声。"""
    return [b for b in blocks if any(m in _norm(b) for m in markers)]


def _selfcheck():
    errs = []
    fake = [
        "[t1] app:Chrome open file:/x/a.html",
        "[t2] unrelated line",
        '[t3] file send audit info:{"strategyType":"file_send_limit"}',
        "[t4] reportFileSend return: ok",
    ]
    got, note = new_events(fake[:1], fake)
    if len(got) != 2 or note or any("t1" in x for x in got):
        errs.append(f"new_events 增量过滤错误（基线行须排除）: {got!r} note={note!r}")
    if not new_events(fake, fake[:2])[1]:
        errs.append("new_events 未对日志变短显式告知")
    got, note = new_events(None, fake)
    if len(got) != 3 or "基线" not in note:
        errs.append("new_events 无基线分支错误")
    if new_events(fake, None)[1] != "日志不可读":
        errs.append("new_events 未处理不可读日志")
    mixed = [
        "[t5] open file:/Users/x/other/_probe-tmp-999.html",
        "[t6] open file:/repo/validation/_zt-verify-abc/shell.html",
    ]
    got = attributed(mixed, ["_zt-verify-abc"])
    if len(got) != 1 or "_zt-verify-abc" not in got[0]:
        errs.append(f"attributed 未排除他人探针/背景噪声: {got!r}")
    blk = [
        "[2026-12-09 12:36:04.665] [info] file send audit info:{",
        '  "strategyType" : "file_send_limit",',
        '      "file" : "\\/x\\/_probe-overflow-1.html",',
        "}",
        "[2026-12-09 12:37:00.000] [info] ubs policy",
    ]
    got = new_events([], blk)[0]
    if len(got) != 1 or "_probe-overflow-1.html" not in got[0]:
        errs.append(f"多行 JSON 审计事件未按块聚合（路径行被丢）: {got!r}")
    if not attributed(got, ["/x/"]):
        errs.append("JSON 转义斜杠未归一，含 / 的 marker 不可归因")
    if not new_events(["a", "b"], ["a", "b", "c"], (1, 2), (1, 3))[1]:
        errs.append("inode 变更（轮转后行数变多）未判为无法核验")
    if not new_events(["a", "b"], ["z", "b"])[1]:
        errs.append("原地重写（行数不减）未判为无法核验")
    got, note = new_events(
        ["[b0] pad", "[b1] open file:/x/_probe-"],
        ["[b0] pad", "[b1] open file:/x/_probe-1.html"],
        (1, 2),
        (1, 2),
    )
    if note or not attributed(got, ["_probe-"]):
        errs.append("基线半行被补全后漏检其中的告警")
    head = "[b2] file send audit info:{"
    got, note = new_events(
        ["[b0] pad", head],
        ["[b0] pad", head, '  "file" : "/x/_probe-span.html"', "}"],
    )
    if note or not attributed(got, ["_probe-"]):
        errs.append("跨基线多行事件被整块丢弃（基线末行是事件头）")
    if not new_events(["safe"], ["ordinary"])[1]:
        errs.append("末行原地重写未判为无法核验")
    long = [head] + [f"  pad{i}" for i in range(BLOCK_MAX_LINES + 5)]
    long += ['  "file" : "/x/_probe-long.html"', "}"]
    if "截断" not in new_events([], long)[1]:
        errs.append("事件块超长截断未显式告知")
    if "_chrome-" not in DEFAULT_MARKERS:
        errs.append("缺省归因未覆盖项目渲染 profile 前缀 _chrome-")
    if errs:
        print("=== dlp_watch 自检失败 ===")
        for e in errs:
            print("  FAIL:", e)
        return 1
    print(
        "=== dlp_watch 自检通过（增量过滤 4 分支 + 轮转/重写/末行重写/截断核验 "
        "+ 多行块与跨基线归因 + 路径归因）==="
    )
    return 0


def main():
    sys.stdout.reconfigure(line_buffering=True)
    argv = sys.argv[1:]
    if "--" not in argv:
        if "--selfcheck" in argv:
            return _selfcheck()
        print(__doc__)
        return 2
    i = argv.index("--")
    opts, cmd = argv[:i], argv[i + 1 :]
    if "--selfcheck" in opts:
        return _selfcheck()
    markers = list(DEFAULT_MARKERS)
    for j, a in enumerate(opts):
        if a == "--marker":
            if j + 1 >= len(opts):
                print("[FATAL] --marker 缺值")
                return 2
            if not opts[j + 1].strip():
                print(
                    "[FATAL] --marker 不得为空（空串匹配一切，会把背景噪声全归因本批）"
                )
                return 2
            markers.append(opts[j + 1])
    if not cmd:
        print("[FATAL] -- 之后缺命令")
        return 2
    rc = _selfcheck()
    if rc:
        return rc
    es_b, zs_b = read_lines(ES_LOG), read_lines(ZS_LOG)
    es_ib, zs_ib = log_ident(ES_LOG), log_ident(ZS_LOG)
    if es_b is None or zs_b is None:
        print("[FATAL] 零信任日志不可读，无法履行「不告警」前提；拒绝渲染。")
        return 1
    print(f"[dlp_watch] 基线 ES={len(es_b)} ZS={len(zs_b)} 行；归因标记={markers}")
    print(f"[dlp_watch] 执行: {' '.join(cmd)}")
    child = subprocess.run(cmd, env=dict(os.environ), check=False)
    es_a, zs_a = read_lines(ES_LOG), read_lines(ZS_LOG)
    if es_a is None or zs_a is None:
        print(
            "[dlp_watch][FATAL] 跑后日志不可读，无法核验「零可归因告警」前提；"
            f"不得宣称满足。子进程 exit={child.returncode}"
        )
        return 1
    ev_es, n1 = new_events(es_b, es_a, es_ib, log_ident(ES_LOG))
    ev_zs, n2 = new_events(zs_b, zs_a, zs_ib, log_ident(ZS_LOG))
    for n in (n1, n2):
        if n:
            print(
                f"[dlp_watch][FATAL] {n}；无法核验「零可归因告警」前提，"
                f"不得宣称满足。子进程 exit={child.returncode}"
            )
            return 1
    mine = attributed(ev_es, markers)
    bg = [x for x in ev_es if x not in mine]
    print(
        f"[dlp_watch] 新增 ES={len(es_a) - len(es_b)} "
        f"ZS={len(zs_a) - len(zs_b)}；"
        f"可归因命中={len(mine)} 背景={len(bg)} ZS上报={len(ev_zs)}(不可归因)"
    )
    if mine:
        print("[dlp_watch][STOP] 触发零信任告警，违反工作前提。证据：")
        for b in mine[:EVIDENCE_MAX]:
            ls = b.splitlines()
            print("   " + ls[0][:EVIDENCE_CHARS])
            for x in ls[1:]:
                if any(m in _norm(x) for m in markers):
                    print("     " + x.strip()[:EVIDENCE_CHARS])
        print("[dlp_watch][STOP] 后续渲染批次不得继续；先查因并交用户裁定。")
        return 1
    print(f"[dlp_watch] 前提满足：本批零可归因告警。子进程 exit={child.returncode}")
    return child.returncode


if __name__ == "__main__":
    raise SystemExit(main())
