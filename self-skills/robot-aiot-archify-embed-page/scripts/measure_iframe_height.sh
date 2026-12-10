#!/usr/bin/env bash
# 测 archify 产物内容真实高度，输出 iframe 建议高度。
# 用法: measure_iframe_height.sh <archify-html> <iframe内宽> [最大壳高=24000] [png输出路径]
# 内宽必须用探针在真实页面上下文读 iframe.clientWidth，禁公式推算：body/container padding
# 都会减内宽（本 skill 模板窗口 1200 下内宽 = 1200−64−2 = 1134，不是 1198）。
# 口径: wrapper iframe 读 scrollHeight（= max(内容高, 视口高)），从矮壳高向上扫，取最后
# 一次溢出值作内容估计，越过内容高后在 估计+2 处探针验证（vh 联动跳档则迭代）；
# 再做高窗口（≥12000）wrapper 截图 + 右缘灰条像素扫描验证，有灰条（iframe 纵向滚动条）
# 自动加高重验。不饱和类（reader-area 自动放大，scrollH = 壳高 + 常数）与 tree 100vh
# 拉伸（极矮壳高下 scrollH 恒等于壳高）加高无效 → exit 93 报用户裁决，禁改 height。
# 给定 png 输出路径时保留验证截图作证据（放交付目录 _review/）；否则用 /tmp 临时文件并删除。
# 依赖: 系统 Chrome（CHROME_PATH 可覆盖）、python3 + PIL + numpy + 同目录 loopback_serve.py
# 渲染经回环 HTTP 供页：Chrome 不打开本地文件，避开零信任 file_send_limit 触发点；
# wrapper 与 artifact 同源故 contentDocument 直读，无跨源本地读 flag；外部出站仍代理黑洞
# 封死（bypass 的隐式回环例外边界见 loopback_serve.chrome_args）。供页根按 artifact 自身
# ../ 引用自动扩（serve_root_for）；探针副本写独立临时目录经 /__probe__/ 前缀同源供给，
# 交付目录只读也能跑、绝不覆盖用户文件。须用户显式设 ARCHIFY_RENDER_APPROVED=1，
# 批次经 dlp_watch.py 执行（references/offline-env.md）。
# exit: 0=成功 90=Chrome缺失 91=文件缺失/不可读 92=截图/探针失败 93=须人工定高 94=未获渲染授权
set -u

src="$1"
width="${2:?用法: measure_iframe_height.sh <archify-html> <iframe内宽> [最大壳高] [png输出路径]}"
maxh="${3:-24000}"
out="${4:-}"

CHROME="${CHROME_PATH:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
[ -x "$CHROME" ] || { echo "[FATAL] Chrome 不存在，用 CHROME_PATH 覆盖" >&2; exit 90; }
[ -f "$src" ] || { echo "[FATAL] 文件不存在: $src" >&2; exit 91; }
[ -r "$src" ] || { echo "[FATAL] 文件不可读（权限/占用）: ${src}（回环供页会返回同源错误文档，不得据此定高）" >&2; exit 91; }

if [ -n "$out" ]; then
  mkdir -p "$(dirname "$out")"
else
  out="/tmp/measure_iframe_$$.png"
fi

SD="$(cd "$(dirname "$0")" && pwd)"
SRC="$src" WIDTH="$width" MAXH="$maxh" OUT="$out" SKILL_SCRIPTS="$SD" python3 - <<'EOF'
import os, re, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.environ["SKILL_SCRIPTS"])
from loopback_serve import (PROBE_PREFIX, chrome_args, local_server, page_url,
                            probe_copy, rel_src, require_approval, run_chrome,
                            serve_root_for)

src = os.path.abspath(os.environ["SRC"])
root = str(serve_root_for(src))
width = int(os.environ["WIDTH"]); maxh = int(os.environ["MAXH"])
out = os.environ["OUT"]
keep = not out.startswith("/tmp/measure_iframe_")

try:
    require_approval()
except RuntimeError as e:
    print(f"[FATAL] {e}", file=sys.stderr); sys.exit(94)

def probe(shell_h):
    wrapper = f"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;padding:0;background:#fff}}
iframe{{width:{width}px;height:{shell_h}px;border:0;display:block}}
</style></head><body>
<iframe id="f" src="{rel_src(src, root)}"></iframe>
<pre id="res">PENDING</pre>
<script>
function report() {{
  var f = document.getElementById('f');
  var d = f.contentDocument;
  if (!d || !d.documentElement) {{ document.getElementById('res').textContent = 'RESULT::NO_ACCESS'; return; }}
  var de = d.documentElement, b = d.body;
  var sh = Math.max(de.scrollHeight, b ? b.scrollHeight : 0);
  document.getElementById('res').textContent =
    'RESULT::scrollHeight=' + sh + ' clientWidth=' + de.clientWidth;
}}
document.getElementById('f').addEventListener('load', function() {{ setTimeout(report, 1200); }});
setTimeout(report, 4000);
</script></body></html>"""
    with probe_copy("_probe-height", wrapper) as wp:
        with local_server(root, probe_dir=wp.parent) as port:
            r = run_chrome(
                chrome_args(width + 40, shell_h, 9000, bypass=f"127.0.0.1:{port}")
                + ["--dump-dom", page_url(port, PROBE_PREFIX + wp.name)], 180)
    m = re.search(r'<pre id="res">RESULT::([^<]*)</pre>', r.stdout)
    if not m:
        print(f"[FATAL] 探针无输出（shell_h={shell_h}）\n{r.stdout[-400:]}\n{r.stderr[-400:]}", file=sys.stderr)
        sys.exit(92)
    txt = m.group(1)
    if txt == "NO_ACCESS":
        print("[FATAL] 跨源拒绝：wrapper 与 artifact 应同源（同一回环端口），"
              "检查供页根是否覆盖 artifact 及其 ../ 资源、iframe src 是否为根相对 URL", file=sys.stderr)
        sys.exit(92)
    return dict((k, int(v)) for k, v in (p.split("=") for p in txt.split()))

# scrollHeight = max(内容高, 视口高)：sh==壳高 只说明「内容装得下」，不是内容高。
# 从矮壳高向上扫，记录最后一次 sh>壳高 的溢出值作内容估计；首次 sh<=壳高 即越过内容高，
# 再在 估计+2 处探针验证（vh 联动产物内容可能随视口跳档，长高则迭代）。
heights = sorted({h for h in [400, 800, 1600, 3200, 6400, 12800, maxh] if h <= maxh})
est = None; hist = []; over_deltas = []; cw = None
for h in heights:
    v = probe(h); sh = v["scrollHeight"]; cw = v["clientWidth"]
    hist.append((h, sh))
    if sh > h:
        over_deltas.append(sh - h)
        if len(over_deltas) >= 3 and over_deltas[-1] > 4 and max(over_deltas[-3:]) - min(over_deltas[-3:]) <= 4:
            print(f"[FATAL] 疑似 reader-area 自动放大（不饱和）：scrollH = 壳高 + 常数（观测 {hist}），"
                  "加高无效。禁改 height，报用户裁决按现状交付。", file=sys.stderr)
            sys.exit(93)
        est = sh
        continue
    if est is None:
        v2 = probe(h // 2); sh2 = v2["scrollHeight"]
        hist.append((h // 2, sh2))
        if sh2 <= h // 2:
            print(f"[FATAL] 疑似 tree 100vh 视口拉伸：极矮壳高下 scrollH 仍恒等于壳高（观测 {hist}）。"
                  "不适合 iframe 嵌入：改 workflow 重出图，或人工定高。", file=sys.stderr)
            sys.exit(93)
        est = sh2
    break
else:
    print(f"[FATAL] 扫到最大壳高 {maxh} 内容仍持续溢出（观测 {hist}），人工定高。", file=sys.stderr)
    sys.exit(93)

final = est + 2
for _ in range(6):
    v = probe(final); sh = v["scrollHeight"]
    hist.append((final, sh))
    if sh <= final:
        break
    final = sh + 2
else:
    print(f"[FATAL] 验证迭代 6 轮内容仍随视口长高（观测 {hist}），人工定高。", file=sys.stderr)
    sys.exit(93)
sat = final - 2

def shoot(iframe_h):
    # 验证必须复现失败上下文：wrapper 内 iframe 定高 + 高窗口（≥12000）整页截图。
    # 顶层直渲产物或矮窗口都复现不出「高窗口下 iframe 出滚动条」陷阱。
    vh = max(12000, iframe_h + 2000)
    wrapper = f"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;padding:0;background:#fff}}
iframe{{width:{width}px;height:{iframe_h}px;border:0;display:block}}
</style></head><body><iframe src="{rel_src(src, root)}"></iframe></body></html>"""
    with probe_copy("_probe-verify", wrapper) as wp:
        with local_server(root, probe_dir=wp.parent) as port:
            cmd = (chrome_args(width + 40, vh, 6000, bypass=f"127.0.0.1:{port}")
                   + [f"--screenshot={out}", page_url(port, PROBE_PREFIX + wp.name)])
            for attempt in range(3):
                r = run_chrome(cmd, 180)
                if r.returncode == 0 and os.path.exists(out):
                    a = np.asarray(Image.open(out).convert("RGB"))
                    if a.shape[0] >= vh - 2:
                        return a
                print(f"[WARN] Chrome 截图失败或空白（attempt {attempt+1}），重试", file=sys.stderr)
    print("[FATAL] Chrome 截图连续失败", file=sys.stderr)
    sys.exit(92)

def graybar(a):
    band = a[:, max(0, width - 40):width].astype(np.int16)
    r, g, b = band[:, :, 0], band[:, :, 1], band[:, :, 2]
    gray = (np.abs(r - g) < 6) & (np.abs(g - b) < 6) & (r > 150) & (r < 215)
    return float(gray.any(axis=1).mean()) > 0.25

def composited(a):
    region = a[:min(a.shape[0], 12000), :width]
    return int((region < 250).any(axis=2).sum()) > 500

final = sat + 2
a = shoot(final)
status = "none"
if not composited(a):
    a = shoot(final)
if not composited(a):
    status = "unknown（headless 合成盲区，灰条验证失效，须人工整页复核）"
    print("[WARN] iframe 区域空白，灰条验证不可信，须人工整页复核", file=sys.stderr)
elif graybar(a):
    for _ in range(10):
        final += 20
        a = shoot(final)
        if not graybar(a):
            status = f"fixed@{final}"
            break
    else:
        print(f"[FATAL] 加高 10 档仍有右缘灰条（final={final}），人工定高。", file=sys.stderr)
        sys.exit(93)

print(f"inner_width={width} artifact_clientWidth={cw} content_height={sat} "
      f"suggested_height={final} method=saturation graybar={status} probes={len(hist)}")
if not keep:
    os.remove(out)
EOF
rc=$?
exit $rc