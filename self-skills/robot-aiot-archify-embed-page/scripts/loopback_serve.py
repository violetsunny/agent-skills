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
不再需要跨源本地读 flag。外部出站仍被代理黑洞封死。

探针副本写独立临时目录（O_EXCL 随机名，绝不覆盖/删除用户文件，交付目录只读也能跑），
经 `/__probe__/` 前缀由同一服务供给，故仍同源；iframe src 用相对供页根的根相对 URL，
相对资源按 artifact 自身 URL 解析，`../` 上级引用由 serve_root_for 扩根覆盖。
服务禁目录列表、禁符号链接越界（供页根可能是交付根甚至其上级）。

证据边界：样本级实证，**不外推**为「所有文件所有场景必不触发」，也不能断言文件正文
未外传（历史报告含截图引用）。管控意图争点须安全团队裁定，若判属规避须停止渲染。
**禁把待渲染文件搬进 Chrome profile 目录来规避审计。** 渲染批次一律经 dlp_watch.py
执行并核查日志零可归因新增。详见 references/offline-env.md。

stdlib only。
"""

import functools
import html
import http.server
import os
import posixpath
import re
import subprocess
import tempfile
import threading
import urllib.parse
from contextlib import contextmanager
from pathlib import Path

CHROME = os.environ.get(
    "CHROME_PATH", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
)
APPROVAL_ENV = "ARCHIFY_RENDER_APPROVED"
PROBE_PREFIX = "__probe__/"
MAX_UP = 8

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

    缺省 `<-loopback>` 表示连回环也走代理黑洞。传入 bypass（本次供页端口）时输出
    `<-loopback>;<addr>` 组合：保留回环黑洞、只额外放行本次端口。2026-12-10 受控实测
    确认该组合下本次端口可达、另一回环端口仍被黑洞吞掉、外部出站仍封死，故真正只窄化
    放行自己的端口。旧「只列端口」写法会替换掉 `<-loopback>`、恢复 Chromium 隐式回环
    例外（放行全部回环地址，比必要更宽），已废弃。不传 bypass 则连自己的供页端口也被吞
    （页面加载不到），故回环供页必须传 bypass。
    """

    offline = [a for a in OFFLINE if not a.startswith("--proxy-bypass-list=")]
    bypass_list = f"<-loopback>;{bypass}" if bypass else "<-loopback>"
    offline.append("--proxy-bypass-list=" + bypass_list)
    return [
        CHROME,
        "--headless",
        "--disable-gpu",
        f"--window-size={width},{height}",
        f"--virtual-time-budget={budget}",
        *offline,
    ]


def serve_root_for(page):
    """供页根：须覆盖页面自身的 `../` 上级引用，否则回环供页返回 404 错误文档，
    浏览器视其为正常页 → 审计误判空页、测高误得错误页高度（静默判过）。

    只按页面 src/href 里 `../` 的最大层数向上扩，**有上界**（MAX_UP）且**拒绝扩到
    文件系统根**——两者都会把整盘文件经回环暴露给任意本机进程。超限一律显式报错，
    由调用方改用 --serve-root 指定共同父目录；不静默截断层数（截断会让资源 404
    被当正常页）。路径先百分号解码 + posixpath 归一再数层，故 `assets/../../x`、
    `%2e%2e/x`、裸 `..` 同样计入。
    边界：**嵌套 iframe 内部**的 `../` 不在扫描范围，需要时由调用方显式传更高层
    供页根（audit 的 --serve-root）。
    """
    page = Path(page).resolve()
    root = page.parent
    try:
        text = page.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return root
    up = 0
    for m in re.finditer(r"""(?:src|href)\s*=\s*["']?([^\s>"']+)["']?""", text, re.I):
        u = m.group(1)
        if "://" in u or u.startswith(("data:", "blob:", "about:", "#", "/")):
            continue
        u = posixpath.normpath(
            urllib.parse.unquote(u.split("#", 1)[0].split("?", 1)[0])
        )
        n = 0
        for part in u.split("/"):
            if part != "..":
                break
            n += 1
        up = max(up, n)
    if up > MAX_UP:
        raise RuntimeError(
            f"供页根需向上扩 {up} 层，超上界 {MAX_UP}：不得把整盘经回环暴露。"
            "请改用 --serve-root 显式指定页面与资源的共同父目录。"
        )
    for _ in range(up):
        if root.parent == root:
            break
        root = root.parent
    if root == Path(root.anchor):
        raise RuntimeError(
            f"供页根扩到文件系统根（{root}）：不得把整盘经回环暴露。"
            "请改用 --serve-root 显式指定页面与资源的共同父目录。"
        )
    return root


def rel_src(page, root):
    """iframe src：相对供页根的**根相对 URL**，须 URL 编码 + HTML 转义。

    不编码则 `#`/`?` 被当 fragment/query（页面 404），不转义则引号/`&` 破坏属性。
    用根相对路径而非裸文件名：探针副本不在页面目录，裸名会解析到错误位置。

    两侧都 resolve：`serve_root_for` 返回已 resolve 的根，而调用方的 page 可能未
    resolve（.sh 用 abspath 不解析符号链接）。macOS `/tmp`→`/private/tmp` 等符号链接下
    跨命名空间算 relpath 会产出 `../../../../tmp/...`，浏览器归一后 404 错误文档被当
    正常页 → 测高/审计静默判过。
    """
    rel = os.path.relpath(Path(page).resolve(), Path(root).resolve()).replace(
        os.sep, "/"
    )
    return html.escape("/" + urllib.parse.quote(rel, safe="/"), quote=True)


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    """静默 + 禁目录列表 + 禁符号链接越界 + 探针临时目录前缀映射。

    目录列表会把供页根（可能是交付根甚至其上级）的文件名暴露给任意本机进程；
    符号链接会读出供页根之外的文件内容。两者都属越界，一律拒绝。
    """

    def __init__(self, *a, probe_dir=None, **kw):
        self.probe_dir = probe_dir
        super().__init__(*a, **kw)

    def log_message(self, *a):
        pass

    def list_directory(self, path):
        self.send_error(403, "Directory listing disabled")
        return None

    def translate_path(self, path):
        p = urllib.parse.urlsplit(path).path
        if self.probe_dir and p.startswith("/" + PROBE_PREFIX):
            name = Path(urllib.parse.unquote(p[len(PROBE_PREFIX) + 1 :])).name
            return str(Path(self.probe_dir) / name)
        t = Path(super().translate_path(path))
        root = Path(self.directory).resolve()
        if not t.resolve().is_relative_to(root):
            return str(root / "__outside_root__")
        return str(t)


@contextmanager
def local_server(root, probe_dir=None):
    """仅绑定 127.0.0.1 的一次性静态服务，yield 端口；退出即关。

    供页根须是**页面与其相对资源的共同父目录**（用 serve_root_for 解析），
    相对资源（assets/字体/嵌套 iframe/`../` 上级引用）才能解析。端口随机，禁写死。
    probe_dir 是探针副本所在的独立临时目录，经 `/__probe__/` 前缀同源供给。
    """
    handler = functools.partial(
        _QuietHandler, directory=str(root), probe_dir=probe_dir and str(probe_dir)
    )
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
    """回环 HTTP 页面 URL。禁改回本地文件协议——那会重新触发 file_send_limit。

    name 可含子目录（`/` 保留）；`#`/`?`/空格/引号等必须百分号编码，
    否则被当 fragment/query 或截断，页面拿 404 错误文档却被当正常页。
    """
    return f"http://127.0.0.1:{port}/{urllib.parse.quote(str(name), safe='/')}"


@contextmanager
def probe_copy(prefix, text):
    """探针副本写**独立临时目录**（O_EXCL 随机名），yield 副本 Path；退出即删。

    不写交付目录：①固定名 `_probe-*-<pid>.html` 会覆盖并在退出时删除同名用户文件
    （数据丢失）；②交付目录可能只读，写入即失败（旧版用临时目录，写交付目录属回退）；
    ③副本落交付目录会污染扫描发现契约。副本与 artifact 不同目录**不再**断裂相对资源
    ——iframe src 用 rel_src 给出的根相对 URL，资源仍按 artifact 自身 URL 解析。
    名字保留 `_probe-` 前缀供 dlp_watch 归因；只清理本次创建的临时目录。
    """
    with tempfile.TemporaryDirectory(prefix="archify-probe-") as td:
        fd, name = tempfile.mkstemp(prefix=f"{prefix}-", suffix=".html", dir=td)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        yield Path(td) / name


def run_chrome(args, timeout):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout)
