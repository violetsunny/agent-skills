#!/usr/bin/env python3
"""批量审计既有页面内每个 archify iframe 在真实壳布局下的溢出（单视口 ground truth）。

与 measure_iframe_height.sh 分工：.sh 是「单 artifact 定高」（饱和 scrollHeight 扫 + 高窗口 graybar 验证）；
本脚本是「批量审计既有页现状」——wrapper 加载整页，读内层 iframe clientWidth/Height 与 artifact
scrollHeight/Width，发现哪些页溢出需重定高。

为什么不能只用像素口径测高脚本：
  1) --hide-scrollbars 截图量的是「最后一行非背景像素」，不含底部纯背景 padding；
  2) 容器宽人工传，传错（如把 .container 的 max-width 当内宽）会低估回流后的高度；
  3) archify 产物含 min-height:100vh / max-height:min(Nrem,Kvh)，高度随视口变化，
     必须扫到「scrollHeight 不再随视口增长」的饱和值才是真实内容高。
本脚本直接问浏览器要 ground truth，不做像素推断。

局限：单视口（默认 2000px）下 vh 联动产物的 scrollHeight 未必饱和——建议高度须按
measure_iframe_height.sh 复测定高；「仅对会饱和的 artifact 成立：加高一档复测，溢出不变即属
reader-area 不饱和类，禁改 height」警示随建议值输出。

用法: python3 audit_iframe_overflow.py [页面.html ...] [--glob '*.html']
       [--wrapper-width 1240] [--wrapper-height 2000] [--require-pages]
       [--serve-root DIR]
缺省审计 cwd 下 glob（排除 archify-*.html 自身）。wrapper 尺寸默认 1240x2000 为 handbook 实测参考，
按真实壳内宽调整。环境变量 CHROME_PATH 覆盖系统 Chrome。
渲染经**回环 HTTP 供页**（loopback_serve）：Chrome 不打开本地文件，避开零信任
file_send_limit 触发点；wrapper 与页面同源故 contentDocument 直读，无跨源本地读 flag；
外部出站仍代理黑洞封死（bypass 的隐式回环例外边界见 loopback_serve.chrome_args）。
供页根按页面自身 `../` 引用自动扩（serve_root_for），探针副本写独立临时目录经
/__probe__/ 前缀同源供给——交付目录只读也能跑，且绝不覆盖/删除用户文件。
须用户显式设 ARCHIFY_RENDER_APPROVED=1，批次经 dlp_watch.py 执行（offline-env.md）。
--require-pages（交付必检）：指定页不存在或 glob 零匹配记 ERROR 并 exit 1，不得空扫描判过；
未声明时仍记 SKIP 且 exit 0（须人工判 N/A 依据）。
必检模式下「页存在但无 iframe」记 WARN（不改 exit code，母页可能本就无产物），
汇总输出「待人工裁决 WARN: N」，须逐条裁决后才可关闭。
页存在但不可读（权限/占用）记 ERROR 并 exit 1，不得按空页 WARN 放过：回环供页下
服务器返回同源错误文档，wrapper 会误判 NO_IFRAME（本地文件直开时代该场景走 NO_ACCESS→ERROR）。
结果提取取**最后一个** `<div id="p">…</div>`（最终 DOM 状态）并实体解码——**不用宽松的
`RESULT::([^<]+)`**：wrapper 自身脚本源码含 'RESULT::' 字面量，宽松正则会误匹配脚本碎片。
NO_ACCESS/PENDING 显式归因（不输出脚本碎片）；畸形 FRAME 行降级 ERROR 不崩溃
（同款坑见 references/rebuild-mode.md）。
溢出/错误 → exit 1；未获用户渲染授权 → exit 94（干净拦停，不启 Chrome）。仅 stdlib + Chrome。
"""

import argparse
import glob
import html as H
import os
import re
import sys
from pathlib import Path

from loopback_serve import (
    PROBE_PREFIX,
    chrome_args,
    ensure_readable,
    local_server,
    page_url,
    probe_copy,
    rel_src,
    require_approval,
    run_chrome,
    serve_root_for,
)

WRAPPER = """<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;padding:0;background:#fff}iframe{width:__W__px;height:__H__px;border:0;display:block}
</style></head><body>
<iframe id="f" src="__SRC__"></iframe><div id="p">PENDING</div>
<script>
function go(){
  var f=document.getElementById('f'), d=f.contentDocument;
  if(!d){document.getElementById('p').textContent='NO_ACCESS';return;}
  var out=[];
  var frs=d.querySelectorAll('iframe');
  for(var i=0;i<frs.length;i++){
    var fr=frs[i], id=fr.contentDocument;
    if(!id||!id.documentElement){out.push('NO_ACCESS_INNER');continue;}
    var de=id.documentElement, b=id.body;
    var sh=Math.max(de.scrollHeight,b?b.scrollHeight:0);
    var sw=Math.max(de.scrollWidth,b?b.scrollWidth:0);
    out.push('FRAME src='+fr.getAttribute('src')+' innerW='+fr.clientWidth+
      ' innerH='+fr.clientHeight+' artScrollH='+sh+' artScrollW='+sw+
      ' overflowY='+(sh-fr.clientHeight)+' overflowX='+(sw-fr.clientWidth));
  }
  document.getElementById('p').textContent='RESULT::'+(out.length?out.join(' || '):'NO_IFRAME');
}
document.getElementById('f').addEventListener('load',function(){setTimeout(go,2500);});
setTimeout(go,7000);
</script></body></html>"""


def audit(page, width, height, serve_root=None):
    """经回环 HTTP 供页审计（Chrome 不打开本地文件，避开 file_send_limit 触发点）。

    供页根由 serve_root_for 解析（覆盖页面自身的 `../` 上级引用，否则 404 错误文档
    会被当正常页）；探针副本写独立临时目录、经 /__probe__/ 前缀同源供给，故交付目录
    只读也能跑、且绝不覆盖用户文件。iframe src 用根相对 URL（编码 + 转义），
    与供页根同源 → contentDocument 直读，无需跨源本地读 flag。
    """
    require_approval()
    src = Path(page).resolve()
    root = Path(serve_root).resolve() if serve_root else serve_root_for(src)
    wrapper = (
        WRAPPER.replace("__SRC__", rel_src(src, root))
        .replace("__W__", str(width))
        .replace("__H__", str(height))
    )
    with probe_copy("_probe-overflow", wrapper) as wp:
        with local_server(root, probe_dir=wp.parent) as port:
            r = run_chrome(
                chrome_args(width + 40, height, 12000, bypass=f"127.0.0.1:{port}")
                + ["--dump-dom", page_url(port, PROBE_PREFIX + wp.name)],
                240,
            )
    return parse_dump(r.stdout, r.stderr)


def parse_dump(stdout, stderr=""):
    """从 --dump-dom 输出提取审计结果（可脱离 Chrome 单测）。

    取**最后一个** `<div id="p">…</div>`（最终 DOM 状态）并实体解码：wrapper 自身脚本
    源码含 'RESULT::' 字面量，宽松正则会误匹配脚本碎片。NO_ACCESS/PENDING 显式归因
    （不输出脚本碎片）；畸形 FRAME 行（缺键/非数值/无 = 分隔）降级 ERROR，不崩溃。
    """
    ms = re.findall(r'<div id="p">(.*?)</div>', stdout, re.S)
    if not ms:
        return [("ERROR", stdout[-200:] or stderr[-200:])]
    payload = H.unescape(ms[-1]).strip()
    if payload == "NO_ACCESS":
        return [
            (
                "ERROR",
                "NO_ACCESS：外层 iframe contentDocument 不可读（跨源/加载失败），非审计结果",
            )
        ]
    if payload == "PENDING":
        return [
            (
                "ERROR",
                "PENDING：wrapper 脚本超时内未完成（load 未触发/go 未跑），非审计结果",
            )
        ]
    if not payload.startswith("RESULT::"):
        return [("ERROR", f"结果容器内容非 RESULT:: 前缀: {payload[:80]!r}")]
    payload = payload[len("RESULT::") :].strip()
    if payload == "NO_IFRAME":
        return []
    rows = []
    for chunk in payload.split(" || "):
        if not chunk.startswith("FRAME"):
            rows.append(("ERROR", chunk))
            continue
        try:
            kv = dict(p.split("=", 1) for p in chunk.split()[1:])
            src = kv["src"]
            for k in (
                "innerW",
                "innerH",
                "artScrollH",
                "artScrollW",
                "overflowY",
                "overflowX",
            ):
                int(kv[k])
            rows.append((src, kv))
        except (ValueError, KeyError):
            rows.append(("ERROR", chunk))
    return rows


def main():
    ap = argparse.ArgumentParser(
        description="批量审计既有页 iframe 溢出（单视口 ground truth）"
    )
    ap.add_argument("pages", nargs="*", help="页面路径；缺省按 --glob 收集")
    ap.add_argument("--glob", default="*.html")
    ap.add_argument("--wrapper-width", type=int, default=1240)
    ap.add_argument("--wrapper-height", type=int, default=2000)
    ap.add_argument(
        "--serve-root",
        default=None,
        help="显式供页根（缺省按页面自身 ../ 引用自动扩根）；嵌套 iframe 内部的 ../ 须显式指定",
    )
    ap.add_argument(
        "--require-pages",
        action="store_true",
        help="必检模式：指定页不存在或 --glob 零匹配按错误处理（exit 1），不得空扫描判过",
    )
    args = ap.parse_args()
    pages = args.pages
    if not pages:
        pages = [
            p
            for p in sorted(glob.glob(args.glob))
            if not os.path.basename(p).startswith("archify-")
        ]
    bad = warn = 0
    if not pages:
        msg = f"扫描到 0 个页面（--glob={args.glob!r}）"
        if args.require_pages:
            print(f"[ERROR] {msg}：必检审计不得为空")
            bad += 1
        else:
            print(f"[SKIP] {msg}")
    for page in pages:
        if not os.path.isfile(page):
            if args.require_pages:
                print(f"[ERROR] {page} 不存在（--require-pages 必检未满足）")
                bad += 1
            else:
                print(f"[SKIP] {page} 不存在")
            continue
        try:
            ensure_readable(page)
        except RuntimeError as e:
            print(f"[ERROR] {e}：回环供页返回同源错误文档，不得按空页 WARN 放过")
            bad += 1
            continue
        try:
            rows = audit(page, args.wrapper_width, args.wrapper_height, args.serve_root)
        except RuntimeError as e:
            print(f"[ERROR] {e}")
            return 94
        if not rows:
            if args.require_pages:
                warn += 1
                print(
                    f"{page}: [WARN] 无 iframe（必检审计扫到空页，"
                    "须人工裁决该页是否本应含 iframe 产物）"
                )
            else:
                print(f"{page}: 无 iframe")
            continue
        for src, kv in rows:
            if src == "ERROR":
                print(f"{page}: [ERROR] {kv}")
                bad += 1
                continue
            oy, ox = int(kv["overflowY"]), int(kv["overflowX"])
            flag = "OK"
            if oy > 0 or ox > 0:
                flag = "OVERFLOW"
                bad += 1
            suggest = int(kv["artScrollH"]) + 2
            print(
                f"{page} :: {src}\n"
                f"    innerW={kv['innerW']} innerH={kv['innerH']} "
                f"artScrollH={kv['artScrollH']} artScrollW={kv['artScrollW']} "
                f"overflowY={oy:+d} overflowX={ox:+d}  [{flag}]"
                + (
                    f"  建议 height={suggest}px（仅对会饱和的 artifact 成立：加高一档复测，溢出不变即属 reader-area 不饱和类，禁改 height；vh 联动产物须按 measure_iframe_height.sh 复测定高）"
                    if oy > 0
                    else ""
                )
            )
    print(f"\n合计溢出/错误数: {bad} | 待人工裁决 WARN: {warn}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
