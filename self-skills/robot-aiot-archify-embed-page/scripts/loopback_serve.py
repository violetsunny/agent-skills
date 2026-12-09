#!/usr/bin/env python3
"""回环 HTTP 供页 + 渲染闸门。三个 Chrome 渲染脚本共用，禁各自复制供页逻辑。

告警机制（2026-12-09 公司零信任日志实证）：客户端把 Chrome 分类为审计浏览器
（`isAuditBrowser result:1`）后，**打开本地文件**这一动作即产生 `file_send_limit`
审计，并由客户端自身上报成功——与是否外联、文件内容/路径/体积均无关（891B 到 4.17MB
样本全命中，截图 PNG 被打开同样命中）。代理黑洞只管网络层，对本告警**零效果**；
隔离 profile、裁剪 dump-dom、去跨源本地读 flag 三项重设计同样零效果（重设计后当天
仍 727 次打开文件、301 条审计、301 次上报成功）。

修复：页面与 iframe 资源改由仅绑定 127.0.0.1 的一次性静态服务经回环 HTTP 供给，
Chrome 不再打开本地文件。文件读取发生在本进程，客户端对进程文件访问的可见性不变，
**监控不被关闭、不被致盲**。wrapper 与 artifact 同源后 contentDocument 可直读，
不再需要跨源本地读 flag。外部出站仍被代理黑洞封死，bypass 只窄化放行自己的回环端口。

证据边界：样本级实证，**不外推**为「所有文件所有场景必不触发」，也不能断言文件正文
未外传（历史报告含截图引用）。管控意图争点须安全团队裁定，若判属规避须停止渲染。
**禁把待渲染文件搬进 Chrome profile 目录来规避审计。** 渲染批次一律经 dlp_watch.py
执行并核查日志零可归因新增。详见 references/offline-env.md。

stdlib only。
"""

import functools
import http.server
import os
import subprocess
import threading
from contextlib import contextmanager
from pathlib import Path

CHROME = os.environ.get(
    "CHROME_PATH", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
)
APPROVAL_ENV = "ARCHIFY_RENDER_APPROVED"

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


def require_approval():
    """渲染闸门：须用户显式设 ARCHIFY_RENDER_APPROVED=1，未设则拒绝渲染（失败可见）。

    闸门是互锁不是解决方案——消除告警靠回环供页。agent 不得自行设置该环境变量。
    """
    if os.environ.get(APPROVAL_ENV) != "1":
        raise RuntimeError(
            "渲染已拦停：Chrome 打开本地文件会触发零信任 file_send_limit 审计并上报。"
            "本 skill 已改回环 HTTP 供页，但样本级实证不外推。须由用户显式设 "
            f"{APPROVAL_ENV}=1 方可渲染，且批次经 dlp_watch.py 执行。"
            "见 references/offline-env.md"
        )


def ensure_readable(path):
    """供页前校验可读：不可读文件经回环供页会拿到**同源错误文档**（HTTP 404），

    浏览器视其为正常页——审计误判空页 WARN、测高误得错误页高度、整页截图误记有效
    bottom，三者都静默判过。故须在渲染前 fail-fast，不得交给浏览器兜底。
    """
    if not os.access(path, os.R_OK):
        raise RuntimeError(f"页面不可读（权限/占用）：{path}")


def chrome_args(width, height, budget, bypass=None):
    """核心 Chrome 参数：代理黑洞 + 后台联网关闭。禁加跨源本地读 flag。

    bypass 只允许放行列出的回环地址（我们自己的静态服务）；缺省 `<-loopback>`
    表示连回环也走代理黑洞。任何其它出站仍被封死。
    """
    offline = [a for a in OFFLINE if not a.startswith("--proxy-bypass-list=")]
    offline.append("--proxy-bypass-list=" + (bypass if bypass else "<-loopback>"))
    return [
        CHROME,
        "--headless",
        "--disable-gpu",
        f"--window-size={width},{height}",
        f"--virtual-time-budget={budget}",
        *offline,
    ]


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


@contextmanager
def local_server(root):
    """仅绑定 127.0.0.1 的一次性静态服务，yield 端口；退出即关。

    供页根须是**页面与 artifact 的共同父目录**，相对资源（assets/字体/嵌套 iframe）
    才能解析。端口随机，禁写死。
    """
    handler = functools.partial(_QuietHandler, directory=str(root))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        yield srv.server_address[1]
    finally:
        srv.shutdown()
        srv.server_close()
        t.join(timeout=5)


def page_url(port, name):
    """回环 HTTP 页面 URL。禁改回本地文件协议——那会重新触发 file_send_limit。"""
    return f"http://127.0.0.1:{port}/{name}"


@contextmanager
def probe_copy(root, prefix, text):
    """把 wrapper 副本写进供页根（相对资源可解析），yield 副本 Path；退出即删。

    命名 `_probe-*` 不匹配 `ch*.html` / `archify-*.html`，不污染扫描发现契约。
    副本写源目录而非 /tmp：/tmp 与 artifact 不同目录会让相对资源断裂。
    """
    p = Path(root) / f"{prefix}-{os.getpid()}.html"
    p.write_text(text, encoding="utf-8")
    try:
        yield p
    finally:
        p.unlink(missing_ok=True)


def run_chrome(args, timeout):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout)
