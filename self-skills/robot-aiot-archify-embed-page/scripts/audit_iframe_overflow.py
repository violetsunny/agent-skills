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
缺省审计 cwd 下 glob（排除 archify-*.html 自身）。wrapper 尺寸默认 1240x2000 为 handbook 实测参考，
按真实壳内宽调整。环境变量 CHROME_PATH 覆盖系统 Chrome。断网参数全套内置（offline-env.md 铁律）。
--require-pages（交付必检）：指定页不存在或 glob 零匹配记 ERROR 并 exit 1，不得空扫描判过；
未声明时仍记 SKIP 且 exit 0（须人工判 N/A 依据）。
必检模式下「页存在但无 iframe」记 WARN（不改 exit code，母页可能本就无产物），
汇总输出「待人工裁决 WARN: N」，须逐条裁决后才可关闭。
结果提取取**最后一个** `<div id="p">…</div>`（最终 DOM 状态）并实体解码——**不用宽松的
`RESULT::([^<]+)`**：wrapper 自身脚本源码含 'RESULT::' 字面量，宽松正则会误匹配脚本碎片。
NO_ACCESS/PENDING 显式归因（不输出脚本碎片）；畸形 FRAME 行降级 ERROR 不崩溃
（同款坑见 references/rebuild-mode.md）。
溢出/错误 → exit 1。仅 stdlib + Chrome。
"""

import argparse
import glob
import html as H
import os
import re
import subprocess
import sys
import tempfile

CHROME = os.environ.get(
    "CHROME_PATH", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
)
OFFLINE = [
    "--proxy-server=127.0.0.1:1",
    "--proxy-bypass-list=<-loopback>",
    "--disable-background-networking",
    "--disable-component-update",
    "--disable-sync",
    "--disable-domain-reliability",
    "--disable-breakpad",
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-features=Translate,OptimizationHints,MediaRouter,DomainReliability",
]

WRAPPER = """<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;padding:0;background:#fff}iframe{width:__W__px;height:__H__px;border:0;display:block}
</style></head><body>
<iframe id="f" src="file://__SRC__"></iframe><div id="p">PENDING</div>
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


def audit(page, width, height):
    src = os.path.abspath(page)
    with tempfile.TemporaryDirectory() as td:
        wp = os.path.join(td, "w.html")
        with open(wp, "w", encoding="utf-8") as fh:
            fh.write(
                WRAPPER.replace("__SRC__", src)
                .replace("__W__", str(width))
                .replace("__H__", str(height))
            )
        cmd = [
            CHROME,
            "--headless",
            "--disable-gpu",
            "--dump-dom",
            f"--window-size={width + 40},{height}",
            "--allow-file-access-from-files",
            "--virtual-time-budget=12000",
            *OFFLINE,
            f"file://{wp}",
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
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
        rows = audit(page, args.wrapper_width, args.wrapper_height)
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
