#!/usr/bin/env python3
"""渲染批次的零信任看门狗：把「渲染不得触发 file_send_limit 告警」变成可执行检查。

所有 Chrome 渲染批次一律经此入口，跑完立即比对两份客户端日志，命中可归因新增即
失败可见并停批（后续批次不得继续）。跑前日志不可读时**拒绝渲染**；跑后不可读则
**前提无法核验**，同样 exit 1，不得宣称满足。不静默放行。

用法:
    python3 dlp_watch.py [--marker 路径片段 ...] -- <渲染命令...>
    python3 dlp_watch.py --selfcheck

闸门：本脚本**不自行授予**渲染授权。须用户显式设 ARCHIFY_RENDER_APPROVED=1
（loopback_serve.require_approval 强制），本脚本只把已有环境透传给子进程。

归因：用户自己的 Chrome 也在跑，会持续产生同类审计；不按路径归因就会把背景噪声
误判成我们的渲染触发。缺省标记 `_probe-`（本 skill 探针副本前缀），交付目录名等
须用 --marker 显式追加。ZS 的 reportFileSend 行不含路径也无 request ID，
**不可归因**，只作背景计数列出，不参与判定。

日志路径可用 ZT_ES_LOG / ZT_ZS_LOG 覆盖（公司环境缺省值见 env-config.md 读取类）。
证据边界：零可归因新增只证明「本批未观察到」，不外推为所有文件所有场景必不触发。
"""

import os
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
DEFAULT_MARKERS = ("_probe-",)
TAIL_SCAN_LINES = 3000
EVIDENCE_MAX = 20
EVIDENCE_CHARS = 200


def read_lines(p):
    if not p.is_file() or not os.access(p, os.R_OK):
        return None
    return p.read_text(encoding="utf-8", errors="replace").splitlines()


def new_events(before, after):
    """取新增行里命中告警关键字的条目。日志轮转导致变短时退回尾部扫描并显式告知。"""
    if after is None:
        return [], "日志不可读"
    if before is None:
        return (
            [x for x in after[-TAIL_SCAN_LINES:] if any(k in x for k in KEYS)],
            "无前置基线",
        )
    if len(after) < len(before):
        return (
            [x for x in after[-TAIL_SCAN_LINES:] if any(k in x for k in KEYS)],
            f"日志行数变短（疑似轮转），已退回尾部 {TAIL_SCAN_LINES} 行扫描",
        )
    return [x for x in after[len(before) :] if any(k in x for k in KEYS)], ""


def attributed(lines, markers):
    """只保留能归因到本次探针副本/交付目录的事件，排除他人 Chrome 的背景噪声。"""
    return [x for x in lines if any(m in x for m in markers)]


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
    if errs:
        print("=== dlp_watch 自检失败 ===")
        for e in errs:
            print("  FAIL:", e)
        return 1
    print("=== dlp_watch 自检通过（增量过滤 4 分支 + 路径归因）===")
    return 0


def main():
    sys.stdout.reconfigure(line_buffering=True)
    argv = sys.argv[1:]
    if "--selfcheck" in argv:
        return _selfcheck()
    if "--" not in argv:
        print(__doc__)
        return 2
    i = argv.index("--")
    opts, cmd = argv[:i], argv[i + 1 :]
    markers = list(DEFAULT_MARKERS)
    for j, a in enumerate(opts):
        if a == "--marker":
            if j + 1 >= len(opts):
                print("[FATAL] --marker 缺值")
                return 2
            markers.append(opts[j + 1])
    if not cmd:
        print("[FATAL] -- 之后缺命令")
        return 2
    rc = _selfcheck()
    if rc:
        return rc
    es_b, zs_b = read_lines(ES_LOG), read_lines(ZS_LOG)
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
    ev_es, n1 = new_events(es_b, es_a)
    ev_zs, n2 = new_events(zs_b, zs_a)
    for n in (n1, n2):
        if n:
            print(f"[dlp_watch][WARN] {n}")
    mine = attributed(ev_es, markers)
    bg = [x for x in ev_es if x not in mine]
    print(
        f"[dlp_watch] 新增 ES={len(es_a) - len(es_b)} "
        f"ZS={len(zs_a) - len(zs_b)}；"
        f"可归因命中={len(mine)} 背景={len(bg)} ZS上报={len(ev_zs)}(不可归因)"
    )
    if mine:
        print("[dlp_watch][STOP] 触发零信任告警，违反工作前提。证据：")
        for x in mine[:EVIDENCE_MAX]:
            print("   " + x[:EVIDENCE_CHARS])
        print("[dlp_watch][STOP] 后续渲染批次不得继续；先查因并交用户裁定。")
        return 1
    print(f"[dlp_watch] 前提满足：本批零可归因告警。子进程 exit={child.returncode}")
    return child.returncode


if __name__ == "__main__":
    raise SystemExit(main())
