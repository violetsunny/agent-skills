#!/usr/bin/env python3
"""验收脚本回归自检（assert 自检，无框架、无 fixture 目录残留，仅 stdlib）。

覆盖 references/task-flow.md §7 的必检口径，正反例都断言退出码与报告内容：
  family_review_checks.py：完整 expect 通过；缺 fig/artifact/doclist_count、空 expect、
    章节覆盖遗漏、na 理由为空、na 键拼错、字段类型非法（含 fig/artifact 空白串/0/False/[]/{}、
    doclist_count 布尔、na 值非字符串）均 exit 1；非法列表字段（ids/content_sections/stub_sections）
    消毒后不崩溃；na 假值（[]/False/0/""/字符串/非空列表）判必检 SKIP 而 na={} 不误报；
    缺 <body> 边界、--expect 文件缺失、--expect JSON 非法均记必检 SKIP 且不崩溃；
    expect 顶层/页条目非对象、_inbound 空串/目录/缺文件/非对象均记必检 SKIP 且不崩溃；
    合法 _inbound 通过；secret 命中只输出数量与行号（stdout 与 --out 报告均不含令牌原文）；
    令牌紧贴中文仍检出且清单输出经 log() 统一脱敏；整节被注释掉判节缺失 FAIL；
    has_id 不认 data-id/aria-id/注释/JS 里的 id，注释 id 不掩盖断锚；
    h2 属性顺序 + 单引号 + 无引号 id 仍识别（章节覆盖与深链不误判）；标签平衡含 h2 兜底未闭合；
    全页或母页显式 N/A 时并集记 N/A，子页缺期望值时并集 N/A 不得吞掉 REQUIRED-SKIP；
    template 内 table/长文本不得计入节内容必检（含/不含 template h2 两形态），
    全页 table/pre 分布与分节同口径；带 query 的跨页深链参与断链判定。
  wrap_up_scan.py：有效基线通过；--baseline-dir 无效、--git-ref 无法解析、非 git 仓库、
    必检下零页面均 exit 1（--new-page 不豁免基线源有效性）；新建页声明后 SKIP 且 exit 0；
    渲染期自动外联识别矩阵（script/img/link/iframe/video/audio/object/embed/input/track/base
    与 SVG image/use/feImage 的 src/href/data/poster/srcset/xlink:href、iframe srcdoc 三形态、
    meta refresh、CSS url()/@import（含无引号 url）、协议相对 //、大写与换行属性均命中；
    <a href> 文本链接、9 种元数据 rel、data:/blob:/about:blank/相对路径、HTML 注释、
    pre/code 内 CSS 示例、template 子树、SVG xmlns 均不误报）；
    @import url() 同一资源不双重计数；页面/index/archify artifact 三处远程引用均记 problem；
    h2 属性顺序变体下锚点序列不一致不得静默判真；锚点断链判定单引号 id 不误报、注释 id 不冒充；
    带 query 的跨页锚点参与断链、URL 编码锚点与 index 链接实存文件不误报、
    单/无引号 archify iframe 目标缺失仍记 problem；非 iframe 的 archify src 不计入 iframe 目标检查
    （设计内收窄）；编码斜杠 `%2F` 与加号 `+` 锚点按 unquote 语义判定（`%20` 实存不误报）；
    编码 query（`%3F`）与大写后缀的锚点/archify iframe 目标仍参与断链与存在性判定，
    带 query/frag 的实存 iframe 目标不误报缺失。
  fidelity_check.py：家族模式正文搬子页通过；删正文/改节标题/丢外链均 exit 1；整页模式回归不变；
    旧页与家族页同名（stem 碰撞）按各自路径查表；深链 URL 编码/带点查询串/上级目录变体正确归一；
    家族外链接原样比对；同页重复 h2 标题（含无 id）列 INFO（不依赖 --href-multiset）；
    重复节 id 列 INFO 且归一取首个（深链语义丢失判 lost）；子页新增更长同名节时精确匹配旧节；
    stub 标记被内联标签拆开仍识别；全候选含标记列 INFO 不静默取最长；
    子页含标记的多余块仍列 INFO（仅母页 stub 免列）；
    重复同名同文节少一份判 MISSING（份数守恒，母页 stub 场景亦不得静默判过）；
    h2 属性顺序/无 id/标题字符实体均正确识别；零节判 FAIL；单引号 href 丢失判 lost；
    首节前正文删改列 INFO；嵌套同名 skip-class 块不提前结束跳过；整页模式旧页纯文本为空判 DIFF；
    壳层（nav/pagenav/footer、</main>）之后的正文删除判 DIFF（节块不在壳层起点截断），
    壳层自身文本仍跳过；正文搬进 template 不渲染判 DIFF；template 内 h2/id 全不计，
    svg 渲染（a/id 照收）但不计章节 h2；未闭合 h2 整节不丢且列 INFO；
    strip_hidden 剥 template/svg 子树与注释且逐字保留渲染标签；anchor_links/html_targets/
    hrefs_family 经 link_path 对 query（含 `%3F` 编码）与大小写后缀同口径；svg 内畸形嵌套 h2 的闭合不提前结束外层标题；class 挂 a 自身时 href 仍收；
    未闭合 svg/template 吞后续 h2 属已声明固有限制（锁定边界）；
    strip_hidden 保真边界锁定（无分号实体补分号 +1、闭合标签规范化小写/去空白、CDATA/PI 剥除、
    属性值逐字保留）；strip_hidden 不剥 skip-class/壳层（启发式粗粒度，逐字由 fidelity 兜底）。
  audit_iframe_overflow.py：--require-pages 下缺页与 glob 零匹配均判 ERROR exit 1；
    未声明必检时记 SKIP 且 exit 0（不触发 Chrome）；parse_dump 取最后一个 div#p（最终 DOM）
    提取结果，wrapper 脚本源码里的 'RESULT::' 字面量不被误匹配（NO_ACCESS/PENDING 显式归因判
    ERROR、NO_IFRAME 判空、FRAME 行正确解析、畸形 FRAME 降级 ERROR、实体解码），脱离 Chrome 单测。
    必检下「页存在但无 iframe」的 WARN 分支须真实 Chrome，不在本自检内（见交付报告人工验证项）。
  零信任渲染前提（loopback_serve.py / dlp_watch.py / 三个渲染脚本）：源码不得含本地文件协议
    URL 与跨源本地读 flag（Chrome 打开本地文件即触发 file_send_limit，代理黑洞零效果）；
    不得设 --user-data-dir（profile 落仓库/交付目录内时 Chrome 自身 profile I/O 同样被判审计）；
    回环 URL 形如 http://127.0.0.1:<port>/<name>；bypass 以 <-loopback>;<addr> 组合窄化
    （只放行本次端口、另一回环端口仍被吞）、外部出站仍黑洞；local_server 真实供页、退出即关、probe_copy 副本即删；
    未获用户显式授权时闸门拒绝渲染，两个 .py 干净拦停 exit 94（不抛 traceback、不启 Chrome）；
    三个渲染入口均**实际调用**闸门与回环供页（静态守卫，仅 import 不算接上）；
    看门狗增量过滤四分支（基线/轮转/无基线/不可读）、按路径归因排除背景噪声、
    日志不可读拒绝渲染、命中可归因告警 exit 1 停批并打印证据、零命中放行并透传子进程
    exit code、**不自行授予闸门 env**。
    供页与归因的静默判过反例：日志轮转后行数变多 / 原地重写（行数不减）/ 末行原地重写
    均须失败退出，不得按行数切片漏检；多行 JSON 审计事件按块聚合（路径在后续行）、
    跨基线事件（基线末行是事件头、路径行跑后追加）不得整块丢弃、事件块超长截断须显式
    告知；JSON 转义斜杠归一（含 / 的 --marker 可归因）、空 --marker 拒绝、缺省归因覆盖
    项目渲染 profile 前缀 _chrome-、--selfcheck 不得截获 -- 之后的子命令参数；
    probe_copy 不覆盖不删除同名用户文件、
    交付目录零残留、只读交付目录仍可探针供页；serve_root_for 覆盖 ../ 上级引用、
    识别非前缀 ../（assets/../../x）与百分号编码（%2e%2e）及裸 ..、扩根有上界且拒绝
    文件系统根（超限显式报错，bottoms 干净拦停 exit 94 不抛 traceback）；
    特殊文件名（# ? 空格 引号）URL 编码后真实可达、iframe src 根相对且编码转义；
    回环服务禁目录列表与符号链接越界；三入口实际接上供页根解析与探针前缀 URL。
    受控 Chrome 实证不在本自检内（须用户授权，见交付报告）。

用法: python3 selfcheck.py [-v]
exit 0 = 全部用例通过；exit 1 = 存在失败用例（打印用例名与实际输出）。
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
VERBOSE = "-v" in sys.argv
CASES = []
LONG = "细节正文内容。" * 40
DETAIL = f"<p>{LONG}</p><table><tr><td>单元格</td></tr></table>"


def page(title, body):
    return (
        '<!doctype html><html><head><meta charset="utf-8">'
        f"<title>{title}</title></head><body>\n{body}\n</body></html>\n"
    )


def run(script, args, code, contains=(), absent=()):
    r = subprocess.run(
        [sys.executable, str(SCRIPTS / script)] + [str(a) for a in args],
        capture_output=True,
        text=True,
    )
    out = r.stdout + r.stderr
    assert r.returncode == code, (
        f"{script} {args}\n期望 exit {code} 实际 {r.returncode}\n{out}"
    )
    for s in contains:
        assert s in out, f"{script} {args}\n输出缺 {s!r}\n{out}"
    for s in absent:
        assert s not in out, f"{script} {args}\n输出不应含 {s!r}\n{out}"
    if VERBOSE:
        print(out)
    return out


def case(name):
    def deco(fn):
        CASES.append((name, fn))
        return fn

    return deco


def make_family(root, two_sections=False):
    (root / "archify-demo.html").write_text(
        page("demo", "<p>图产物</p>"), encoding="utf-8"
    )
    (root / "ch19.html").write_text(
        page(
            "Ch19",
            '<nav class="anchor-chips"><a href="#s01">概览</a>'
            '<a href="#s02">细节</a></nav>\n'
            '<h2 id="s01">概览</h2>\n<p>本章概览正文。</p>\n'
            '<h2 id="s02">细节</h2>\n<p>细节摘要一句。</p>\n'
            '<p>完整内容见 <a href="ch19-1.html#s01">Ch19-1</a></p>\n'
            '<ul class="doclist"><li>文档A</li></ul>',
        ),
        encoding="utf-8",
    )
    chips = '<a href="#s01">细节</a>'
    extra = ""
    if two_sections:
        chips += '<a href="#s02">补充</a>'
        extra = f'<h2 id="s02">补充</h2>\n{DETAIL}\n'
    (root / "ch19-1.html").write_text(
        page(
            "Ch19-1",
            f'<nav class="anchor-chips">{chips}</nav>\n'
            f'<h2 id="s01">细节</h2>\n{DETAIL}\n'
            '<p class="figcap">图 19-1 细节图</p>\n'
            '<iframe src="archify-demo.html"></iframe>\n'
            f"{extra}"
            '<ul class="doclist"><li>文档A</li></ul>',
        ),
        encoding="utf-8",
    )


def expect_full(two_sections=False):
    ids = ["s01", "s02"] if two_sections else ["s01"]
    return {
        "ch19.html": {
            "ids": ["s01", "s02"],
            "stub_sections": ["s02"],
            "doclist_count": 1,
            "na": {
                "s01": "母页保留全文非 stub",
                "fig": "母页无图",
                "artifact": "母页无 iframe",
            },
        },
        "ch19-1.html": {
            "ids": ids,
            "content_sections": ids,
            "doclist_count": 1,
            "fig": "图 19-1",
            "artifact": "archify-demo.html",
        },
    }


def family_run(
    root, expect, code, contains=(), absent=(), two_sections=False, edit=None
):
    make_family(root, two_sections)
    if edit:
        edit(root)
    ep = root / "expect.json"
    ep.write_text(json.dumps(expect, ensure_ascii=False), encoding="utf-8")
    return run(
        "family_review_checks.py",
        [root, "--pages", "ch19.html", "ch19-1.html", "--expect", ep, "--no-inbound"],
        code,
        contains,
        absent,
    )


@case("family: 完整 expect + 显式 N/A 通过")
def _(root):
    family_run(
        root,
        expect_full(),
        0,
        ["必检 SKIP: 0", "合计 FAIL: 0", "图号/iframe N/A"],
        ["-> FAIL", "REQUIRED-SKIP"],
    )


@case("family: 缺 fig/artifact/doclist_count 判必检 SKIP")
def _(root):
    e = expect_full()
    for k in ("fig", "artifact", "doclist_count"):
        del e["ch19-1.html"][k]
    family_run(
        root,
        e,
        1,
        ["REQUIRED-SKIP", "缺有效 doclist_count", "缺有效 fig", "缺有效 artifact"],
    )


@case("family: 空 expect 不得判 PASS")
def _(root):
    family_run(root, {}, 1, ["REQUIRED-SKIP", "缺 ids"])


@case("family: 章节覆盖遗漏判必检 SKIP")
def _(root):
    e = expect_full(two_sections=True)
    e["ch19-1.html"]["content_sections"] = ["s01"]
    family_run(root, e, 1, ["节 s02 未登记进 content_sections"], two_sections=True)


@case("family: na 理由为空判必检 SKIP")
def _(root):
    e = expect_full()
    e["ch19.html"]["na"]["fig"] = "  "
    family_run(root, e, 1, ["缺非空 N/A 理由"])


@case("family: na 键拼错判必检 SKIP")
def _(root):
    e = expect_full()
    e["ch19.html"]["na"]["doclist"] = "笔误"
    family_run(root, e, 1, ["不是检查名"])


@case("family: doclist_count 类型非法判必检 SKIP")
def _(root):
    e = expect_full()
    e["ch19-1.html"]["doclist_count"] = "1"
    family_run(root, e, 1, ["须为整数"])


@case("family: 全页 doclist N/A 时并集记 N/A")
def _(root):
    e = expect_full()
    for f in ("ch19.html", "ch19-1.html"):
        del e[f]["doclist_count"]
        e[f].setdefault("na", {})["doclist_count"] = "本样例不核清单计数"
    family_run(
        root,
        e,
        0,
        ["doclist 并集 N/A", "必检 SKIP: 0", "合计 FAIL: 0"],
        ["-> FAIL", "REQUIRED-SKIP"],
    )


def make_site(root):
    (root / "ch19.html").write_text(
        page("Ch19", '<h2 id="s01">概览</h2>\n<p>正文。</p>'), encoding="utf-8"
    )
    (root / "index.html").write_text(
        page("index", '<a href="ch19.html">Ch19</a>'), encoding="utf-8"
    )


def git(root, *args):
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t"] + list(args),
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )


@case("scan: 有效基线目录 + 必检通过")
def _(root):
    make_site(root)
    old = root / "old"
    old.mkdir()
    (old / "ch19.html").write_text(
        (root / "ch19.html").read_text(encoding="utf-8"), encoding="utf-8"
    )
    run(
        "wrap_up_scan.py",
        [root, "--baseline-dir", old, "--require-baseline", "--require-index"],
        0,
        ["问题 0 项"],
    )


@case("scan: --baseline-dir 无效时 --new-page 不豁免")
def _(root):
    make_site(root)
    run(
        "wrap_up_scan.py",
        [
            root,
            "--baseline-dir",
            root / "nope",
            "--require-baseline",
            "--require-index",
            "--new-page",
            "ch19",
        ],
        1,
        ["--baseline-dir 无效", "必检未满足"],
    )


@case("scan: 必检下零页面判 problem")
def _(root):
    make_site(root)
    run(
        "wrap_up_scan.py",
        [root, "--pages-glob", "zzz-*.html", "--require-index"],
        1,
        ["扫描到 0 个页面", "必检扫描不得为空"],
    )


@case("scan: --git-ref 无法解析判 problem")
def _(root):
    make_site(root)
    git(root, "init", "-q")
    git(root, "add", "index.html", "ch19.html")
    git(root, "commit", "-qm", "base")
    run(
        "wrap_up_scan.py",
        [
            root,
            "--git-ref",
            "no-such-ref",
            "--require-baseline",
            "--require-index",
            "--new-page",
            "ch19",
        ],
        1,
        ["--git-ref 无法解析为提交", "必检未满足"],
    )


@case("scan: 新建页声明后 SKIP 且通过")
def _(root):
    make_site(root)
    git(root, "init", "-q")
    git(root, "add", "index.html")
    git(root, "commit", "-qm", "index only")
    run(
        "wrap_up_scan.py",
        [root, "--require-baseline", "--require-index", "--new-page", "ch19"],
        0,
        ["不在基线（新建页）", "问题 0 项"],
    )
    git(root, "add", "ch19.html")
    git(root, "commit", "-qm", "add page")
    run(
        "wrap_up_scan.py",
        [root, "--require-baseline", "--require-index"],
        0,
        ["问题 0 项"],
    )


OLD_BODY = (
    '<nav class="anchor-chips"><a href="#s01">概览</a><a href="#s02">细节</a></nav>\n'
    '<h2 id="s01">概览</h2>\n<p>概览正文。<a href="#s02">细节</a></p>\n'
    '<h2 id="s02">细节</h2>\n'
    f"<p>{LONG}</p>\n"
    '<p><a href="../../articles/a.md">文档A</a></p>'
)
PARENT_BODY = (
    '<nav class="anchor-chips"><a href="#s01">概览</a><a href="#s02">细节</a></nav>\n'
    '<h2 id="s01">概览</h2>\n<p>概览正文。<a href="ch19-1.html#s01">细节</a></p>\n'
    '<h2 id="s02">细节</h2>\n<p>细节摘要。</p>\n'
    '<p>完整内容见 <a href="ch19-1.html#s01">Ch19-1</a></p>'
)


def make_split(root, child_body=None, child_title="细节", parent_body=None):
    (root / "old.html").write_text(page("old", OLD_BODY), encoding="utf-8")
    (root / "ch19.html").write_text(
        page("Ch19", parent_body if parent_body is not None else PARENT_BODY),
        encoding="utf-8",
    )
    body = (
        child_body
        if child_body is not None
        else f'<h2 id="s01">{child_title}</h2>\n<p>{LONG}</p>\n'
        '<p><a href="../../articles/a.md">文档A</a></p>'
    )
    (root / "ch19-1.html").write_text(
        page(
            "Ch19-1",
            '<nav class="anchor-chips"><a href="#s01">细节</a></nav>\n' + body,
        ),
        encoding="utf-8",
    )


def fidelity_run(root, code, contains=(), absent=()):
    return run(
        "fidelity_check.py",
        [
            root / "old.html",
            root / "ch19.html",
            "--family",
            root / "ch19-1.html",
            "--href-multiset",
        ],
        code,
        contains,
        absent,
    )


@case("fidelity: 正文搬子页 + id 重编号通过")
def _(root):
    make_split(root)
    fidelity_run(
        root,
        0,
        ["[IDENTICAL]", "HREF IDENTICAL", "节级 DIFF/MISSING: 0"],
        ["[DIFF]", "[MISSING]"],
    )


@case("fidelity: 子页删正文判 DIFF")
def _(root):
    make_split(
        root,
        child_body=f'<h2 id="s01">细节</h2>\n<p>{LONG[:100]}</p>\n<p><a href="../../articles/a.md">文档A</a></p>',
    )
    fidelity_run(root, 1, ["[DIFF]", "节级 DIFF/MISSING: 1"])


@case("fidelity: 子页改节标题判内容丢失（母页 stub 仍留原标题）")
def _(root):
    make_split(root, child_title="细节改")
    fidelity_run(root, 1, ["[DIFF]", "节级 DIFF/MISSING: 1"])


@case("fidelity: 家族内无同名节判 MISSING")
def _(root):
    make_split(
        root,
        child_title="细节改",
        parent_body=PARENT_BODY.replace(
            '<h2 id="s02">细节</h2>', '<h2 id="s02">细节改</h2>'
        ),
    )
    fidelity_run(root, 1, ["[MISSING]", "节级 DIFF/MISSING: 1"])


@case("fidelity: 家族丢外链判 lost")
def _(root):
    make_split(root, child_body=f'<h2 id="s01">细节</h2>\n<p>{LONG}</p>')
    fidelity_run(root, 1, ["[lost x1] ../../articles/a.md"])


@case("fidelity: 整页模式回归不变")
def _(root):
    make_split(root)
    run(
        "fidelity_check.py",
        [root / "old.html", root / "old.html", "--href-multiset"],
        0,
        ["IDENTICAL", "HREF IDENTICAL"],
    )
    run(
        "fidelity_check.py",
        [root / "old.html", root / "ch19.html", "--href-multiset"],
        1,
        ["DIFF"],
    )


@case("family: 缺 _inbound 且未声明 --no-inbound 判必检 SKIP")
def _(root):
    make_family(root)
    ep = root / "expect.json"
    ep.write_text(json.dumps(expect_full(), ensure_ascii=False), encoding="utf-8")
    run(
        "family_review_checks.py",
        [root, "--pages", "ch19.html", "ch19-1.html", "--expect", ep],
        1,
        ["入链深链检查 SKIP", "REQUIRED-SKIP"],
    )


@case("family: 缺导航且无期望 ids 判必检 SKIP")
def _(root):
    make_family(root)
    p = root / "ch19-1.html"
    p.write_text(
        p.read_text(encoding="utf-8").replace(
            '<nav class="anchor-chips"><a href="#s01">细节</a></nav>\n', ""
        ),
        encoding="utf-8",
    )
    e = expect_full()
    del e["ch19-1.html"]["ids"]
    ep = root / "expect.json"
    ep.write_text(json.dumps(e, ensure_ascii=False), encoding="utf-8")
    run(
        "family_review_checks.py",
        [
            root,
            "--pages",
            "ch19.html",
            "ch19-1.html",
            "--expect",
            ep,
            "--no-inbound",
        ],
        1,
        ["无 anchor-chips 导航且未给期望 ids"],
    )


@case("family: expect 页条目非对象判必检 SKIP 不崩溃")
def _(root):
    e = expect_full()
    e["ch19-1.html"] = None
    family_run(root, e, 1, ["该页条目须为 JSON 对象", "REQUIRED-SKIP"])


@case("family: fig 空串判必检 SKIP")
def _(root):
    e = expect_full()
    e["ch19-1.html"]["fig"] = ""
    family_run(root, e, 1, ["expect.fig 须为非空字符串"])


@case("family: 母页 doclist N/A 时并集记 N/A 不误 FAIL")
def _(root):
    e = expect_full()
    del e["ch19.html"]["doclist_count"]
    e["ch19.html"]["na"]["doclist_count"] = "母页清单不核计数"
    family_run(
        root,
        e,
        0,
        ["doclist 并集 N/A", "合计 FAIL: 0"],
        ["-> FAIL", "REQUIRED-SKIP"],
    )


@case("scan: 非 git 仓库 + --require-baseline 判 problem")
def _(root):
    make_site(root)
    run(
        "wrap_up_scan.py",
        [root, "--require-baseline", "--require-index"],
        1,
        ["git 基线不可用", "必检未满足"],
    )


def write_split(root, old_body, parent_body, child_body):
    (root / "old.html").write_text(page("old", old_body), encoding="utf-8")
    (root / "ch19.html").write_text(page("Ch19", parent_body), encoding="utf-8")
    (root / "ch19-1.html").write_text(page("Ch19-1", child_body), encoding="utf-8")


OLD_NOC = (
    '<h2 id="s01">概览</h2>\n<p>概览正文。<a href="#s05">细节</a></p>\n'
    '<h2 id="s05">细节</h2>\n<p>细节正文。</p>'
)
PAR_NOC = (
    '<h2 id="s01">概览</h2>\n<p>概览正文。<a href="ch19-1.html#s01">细节</a></p>\n'
    '<h2 id="s02">细节</h2>\n<p>摘要。</p>\n'
    '<p>完整内容见 <a href="ch19-1.html#s01">Ch19-1</a></p>'
)
CHI_NOC = '<h2 id="s01">细节</h2>\n<p>细节正文。</p>'


@case("fidelity: 旧 s05→子页 s01 重编号深链按目标页标题归一（无 chips 补计数）")
def _(root):
    write_split(root, OLD_NOC, PAR_NOC, CHI_NOC)
    fidelity_run(root, 0, ["HREF IDENTICAL", "节级 DIFF/MISSING: 0"], ["[lost"])


@case("fidelity: 深链指向子页不存在的节判 lost")
def _(root):
    write_split(
        root, OLD_NOC, PAR_NOC.replace("ch19-1.html#s01", "ch19-1.html#s02"), CHI_NOC
    )
    fidelity_run(root, 1, ["[lost x1] #T:细节"])


@case("fidelity: 旧节文本短于母页 stub 时仍选全文块")
def _(root):
    write_split(
        root,
        '<h2 id="s01">概览</h2>\n<p>概览。</p>\n<h2 id="s02">细节</h2>\n<p>短。</p>',
        '<h2 id="s01">概览</h2>\n<p>概览。</p>\n<h2 id="s02">细节</h2>\n<p>'
        + "很长的摘要。" * 20
        + '</p>\n<p>完整内容见 <a href="ch19-1.html#s01">Ch19-1</a></p>',
        '<h2 id="s01">细节</h2>\n<p>短。</p>',
    )
    fidelity_run(root, 0, ["节级 DIFF/MISSING: 0"], ["[DIFF]"])


@case("fidelity: 旧页与家族页同名时按各自路径查标题表（stem 碰撞）")
def _(root):
    (root / "old").mkdir()
    (root / "old" / "ch19.html").write_text(page("old", OLD_NOC), encoding="utf-8")
    (root / "ch19.html").write_text(page("Ch19", PAR_NOC), encoding="utf-8")
    (root / "ch19-1.html").write_text(page("Ch19-1", CHI_NOC), encoding="utf-8")
    run(
        "fidelity_check.py",
        [
            root / "old" / "ch19.html",
            root / "ch19.html",
            "--family",
            root / "ch19-1.html",
            "--href-multiset",
        ],
        0,
        ["HREF IDENTICAL", "节级 DIFF/MISSING: 0"],
        ["[lost", "[DIFF]"],
    )


@case("fidelity: 跨页深链 URL 编码/查询串/上级目录变体均正确归一")
def _(root):
    write_split(root, OLD_NOC, PAR_NOC, CHI_NOC)
    for href in (
        "ch19-1.html#s01",
        "ch19%2D1.html#s01",
        "ch19-1.html?v=2#s01",
        "ch19-1.html?v=1.2#s01",
    ):
        (root / "ch19.html").write_text(
            page("Ch19", PAR_NOC.replace("ch19-1.html#s01", href)), encoding="utf-8"
        )
        fidelity_run(root, 0, ["HREF IDENTICAL"], ["[lost"])
    (root / "sub").mkdir()
    (root / "sub" / "ch19.html").write_text(
        page("Ch19", PAR_NOC.replace("ch19-1.html#s01", "../ch19-1.html#s01")),
        encoding="utf-8",
    )
    run(
        "fidelity_check.py",
        [
            root / "old.html",
            root / "sub" / "ch19.html",
            "--family",
            root / "ch19-1.html",
            "--href-multiset",
        ],
        0,
        ["HREF IDENTICAL"],
        ["[lost"],
    )


@case("fidelity: 家族外链接原样比对（同链不判 lost，改 frag 判 lost）")
def _(root):
    ext = '<p><a href="ch20.html#s03">下一章</a></p>'
    write_split(root, OLD_NOC + "\n" + ext, PAR_NOC, CHI_NOC + "\n" + ext)
    fidelity_run(root, 0, ["HREF IDENTICAL"], ["[lost"])
    write_split(
        root,
        OLD_NOC + "\n" + ext,
        PAR_NOC,
        CHI_NOC + '\n<p><a href="ch20.html#s04">下一章</a></p>',
    )
    fidelity_run(root, 1, ["[lost x1] ch20.html#s03"])


@case("fidelity: 同页重复 h2 标题列 INFO 提示归一歧义")
def _(root):
    dup = (
        '<h2 id="s01">节</h2>\n<p>甲。</p>\n<h2 id="s02">节</h2>\n<p>乙。</p>\n'
        '<p><a href="#s01">甲</a> <a href="#s02">乙</a></p>'
    )
    write_split(
        root,
        dup,
        '<h2 id="s01">节</h2>\n<p>摘要。</p>\n'
        '<p>完整内容见 <a href="ch19-1.html#s01">Ch19-1</a></p>',
        dup,
    )
    fidelity_run(
        root, 0, ["[INFO 重复节标题]", "节级 DIFF/MISSING: 0"], ["[DIFF]", "[MISSING]"]
    )


@case("fidelity: 子页新增更长同名节时仍精确匹配旧节（不误选）")
def _(root):
    write_split(
        root,
        '<h2 id="s01">概览</h2>\n<p>概览正文。</p>',
        '<h2 id="s01">概览</h2>\n<p>概览正文。</p>',
        '<h2 id="s01">概览</h2>\n<p>概览正文。</p>\n'
        '<h2 id="s02">概览</h2>\n<p>' + "更长同名节。" * 60 + "</p>",
    )
    fidelity_run(root, 0, ["节级 DIFF/MISSING: 0"], ["[DIFF]"])


@case("fidelity: stub 标记被内联标签拆开仍识别为 stub（比对子页而非长 stub）")
def _(root):
    write_split(
        root,
        '<h2 id="s01">概览</h2>\n<p>概览。</p>\n<h2 id="s02">细节</h2>\n<p>短。</p>',
        '<h2 id="s01">概览</h2>\n<p>概览。</p>\n<h2 id="s02">细节</h2>\n<p>'
        + "很长的摘要。" * 20
        + '</p>\n<p>完整内容<em>见</em> <a href="ch19-1.html#s01">Ch19-1</a></p>',
        '<h2 id="s01">细节</h2>\n<p>短。</p><p>补充一句。</p>',
    )
    fidelity_run(root, 1, ["[DIFF] '细节' old=5 new=10"])


@case("fidelity: 全部同名候选都含 stub 标记时列 INFO 不静默取最长")
def _(root):
    write_split(
        root,
        '<h2 id="s01">细节</h2>\n<p>短。</p>',
        '<h2 id="s01">细节</h2>\n<p>摘要。</p>\n'
        '<p>完整内容见 <a href="ch19-1.html#s01">Ch19-1</a></p>',
        '<h2 id="s01">细节</h2>\n<p>正文提及完整内容见另一章。</p>\n<p>短。</p>',
    )
    fidelity_run(root, 1, ["[INFO 全候选含 stub 标记]"])


@case("family: 母页 ok + 子页缺 doclist_count 时并集 N/A 且仍记必检 SKIP")
def _(root):
    e = expect_full()
    del e["ch19-1.html"]["doclist_count"]
    family_run(
        root, e, 1, ["doclist 并集 N/A", "REQUIRED-SKIP", "缺有效 doclist_count"]
    )


@case("family: expect 顶层非对象判必检 SKIP 不崩溃")
def _(root):
    for bad in ([], "x", 3):
        family_run(root, bad, 1, ["顶层须为 JSON 对象", "REQUIRED-SKIP"], ["Traceback"])


@case("family: _inbound 空串/目录/缺文件/非对象均判必检 SKIP 不崩溃")
def _(root):
    make_family(root)
    (root / "adir").mkdir()
    for inb in (
        {"page": "", "family_prefix": "ch19"},
        {"page": "ch20.html", "family_prefix": ""},
        {"page": "adir", "family_prefix": "ch19"},
        {"page": "nope.html", "family_prefix": "ch19"},
        {"page": "ch20.html"},
        "ch20.html",
    ):
        e = expect_full()
        e["_inbound"] = inb
        ep = root / "expect.json"
        ep.write_text(json.dumps(e, ensure_ascii=False), encoding="utf-8")
        run(
            "family_review_checks.py",
            [root, "--pages", "ch19.html", "ch19-1.html", "--expect", ep],
            1,
            ["--expect._inbound", "REQUIRED-SKIP"],
            ["Traceback"],
        )


@case("family: 合法 _inbound 入链页通过")
def _(root):
    make_family(root)
    (root / "ch20.html").write_text(
        page(
            "Ch20",
            '<a href="ch19.html#s02">细节</a> <a href="ch19-1.html#s01">Ch19-1</a>',
        ),
        encoding="utf-8",
    )
    e = expect_full()
    e["_inbound"] = {"page": "ch20.html", "family_prefix": "ch19"}
    ep = root / "expect.json"
    ep.write_text(json.dumps(e, ensure_ascii=False), encoding="utf-8")
    run(
        "family_review_checks.py",
        [root, "--pages", "ch19.html", "ch19-1.html", "--expect", ep],
        0,
        ["合计 FAIL: 0", "必检 SKIP: 0"],
        ["-> FAIL", "REQUIRED-SKIP"],
    )


@case("family: fig/artifact 非法值矩阵与 na 非字符串均判必检 SKIP")
def _(root):
    for v in ("  ", 0, False, [], {}):
        for k in ("fig", "artifact"):
            e = expect_full()
            e["ch19-1.html"][k] = v
            family_run(
                root,
                e,
                1,
                [f"expect.{k} 须为非空字符串", "REQUIRED-SKIP"],
                ["Traceback"],
            )
    e = expect_full()
    e["ch19-1.html"]["doclist_count"] = True
    family_run(root, e, 1, ["须为整数"])
    e = expect_full()
    e["ch19.html"]["na"]["fig"] = 123
    family_run(root, e, 1, ["缺非空 N/A 理由"])


def fidelity_pages(root, old, par, chi, href=True):
    """自定义三页正文的家族保真运行（母页须为 stub/无节，否则旧全文被母页抵扣会掩盖丢失）。"""
    (root / "old.html").write_text(page("old", old), encoding="utf-8")
    (root / "p.html").write_text(page("p", par), encoding="utf-8")
    (root / "c.html").write_text(page("c", chi), encoding="utf-8")
    args = [root / "old.html", root / "p.html", "--family", root / "c.html"]
    if href:
        args.append("--href-multiset")
    return args


F_STUB = '<h2 id="s01">节</h2>\n<p>完整内容见子页。</p>'
F_ONE = '<h2 id="s01">节</h2>\n<p>甲。</p>'
F_DUP = '<h2 id="s01">节</h2>\n<p>甲。</p>\n<h2 id="s02">节</h2>\n<p>甲。</p>'


@case("fidelity: 重复同名同文节少一份判 MISSING（份数守恒）")
def _(root):
    run(
        "fidelity_check.py",
        fidelity_pages(root, F_DUP, "<p>母页无节。</p>", F_ONE),
        1,
        ["[MISSING]", "旧节=2 新节=1"],
    )


@case("fidelity: 重复节少一份且母页为 stub 时不得静默判过")
def _(root):
    trip = F_DUP + '\n<h2 id="s03">节</h2>\n<p>甲。</p>'
    run(
        "fidelity_check.py",
        fidelity_pages(root, trip, F_STUB, F_ONE),
        1,
        ["[MISSING]", "旧节=3 新节=2"],
        ["Traceback"],
    )


@case("fidelity: h2 属性顺序（class 在 id 前）仍识别且正文删改判 DIFF")
def _(root):
    a = '<h2 class="section" id="s01">节</h2>\n<p>甲。</p>'
    b = '<h2 class="section" id="s01">节</h2>\n<p>乙。</p>'
    run(
        "fidelity_check.py",
        fidelity_pages(root, a, F_STUB, b),
        1,
        ["旧节=1 新节=2", "[DIFF]"],
    )


@case("fidelity: 零节判 FAIL 不得空扫描通过")
def _(root):
    t = "<p>无节正文。</p>"
    run("fidelity_check.py", fidelity_pages(root, t, t, t), 1, ["[FAIL 零节]"])


@case("fidelity: 单引号 href 丢失判 lost")
def _(root):
    a = "<h2 id=\"s01\">节</h2>\n<p>甲。<a href='x.md'>单引号</a></p>"
    run(
        "fidelity_check.py",
        fidelity_pages(root, a, F_STUB, F_ONE),
        1,
        ["[lost x1] x.md"],
    )


@case("fidelity: 首节前正文删改列 INFO 不静默")
def _(root):
    a = "<h1>标题</h1>\n<p>导语。</p>\n" + F_ONE
    b = "<h1>标题改</h1>\n<p>导语。</p>\n" + F_ONE
    run(
        "fidelity_check.py",
        fidelity_pages(root, a, b, F_ONE),
        0,
        ["[INFO 节前内容]", "待人工裁决 INFO"],
    )


@case("fidelity: 无 id 的 h2 仍识别为节")
def _(root):
    t = "<h2>节</h2>\n<p>甲。</p>"
    run(
        "fidelity_check.py",
        fidelity_pages(root, t, F_STUB, t),
        0,
        ["旧节=1 新节=2", "[IDENTICAL]"],
    )


@case("fidelity: 嵌套同名 skip-class 块不提前结束跳过")
def _(root):
    t = (
        '<h2 id="s01">节</h2>\n'
        '<div class="figcap">外<div class="figcap">内</div>尾</div>\n<p>甲。</p>'
    )
    run(
        "fidelity_check.py",
        fidelity_pages(root, t, F_STUB, t),
        0,
        ["[IDENTICAL] '节' (4 chars)"],
    )


@case("fidelity: 标题字符实体解码后比对")
def _(root):
    t = '<h2 id="s01">A&amp;B</h2>\n<p>甲。</p>'
    run(
        "fidelity_check.py",
        fidelity_pages(root, t, F_STUB, t),
        0,
        ["[IDENTICAL] 'A&B'"],
    )


@case("fidelity: 重复节标题 INFO 不依赖 --href-multiset")
def _(root):
    run(
        "fidelity_check.py",
        fidelity_pages(root, F_DUP, F_STUB, F_DUP, href=False),
        0,
        ["[INFO 重复节标题]", "待人工裁决 INFO"],
    )


@case("fidelity: 整页模式旧页纯文本为空判 DIFF")
def _(root):
    (root / "empty.html").write_text(page("e", ""), encoding="utf-8")
    (root / "full.html").write_text(page("f", "<p>正文。</p>"), encoding="utf-8")
    run(
        "fidelity_check.py",
        [root / "empty.html", root / "full.html"],
        1,
        ["旧页纯文本为空"],
    )


@case("family: 非法列表字段消毒后不崩溃")
def _(root):
    for k, vals in (
        ("ids", ["s01", {"s01": 1}, [1, 2], 0, False]),
        ("content_sections", ["s01", {"s01": 1}, [1], 0]),
        ("stub_sections", ["s02", [1], {}, 0]),
    ):
        for v in vals:
            e = expect_full()
            tgt = "ch19.html" if k == "stub_sections" else "ch19-1.html"
            e[tgt][k] = v
            family_run(root, e, 1, ["REQUIRED-SKIP"], ["Traceback"])


@case("family: na 假值与非字典判必检 SKIP")
def _(root):
    for v in ([], False, 0, "", "理由", [1]):
        e = expect_full()
        e["ch19.html"]["na"] = v
        family_run(root, e, 1, ["expect.na 须为", "REQUIRED-SKIP"], ["Traceback"])


@case("family: na={} 合法空字典不误报类型")
def _(root):
    e = expect_full()
    e["ch19.html"]["na"] = {}
    family_run(root, e, 1, ["REQUIRED-SKIP"], ["expect.na 须为", "Traceback"])


@case("family: 缺 <body> 边界判必检 SKIP 不崩溃")
def _(root):
    make_family(root)
    p = root / "ch19-1.html"
    p.write_text(p.read_text(encoding="utf-8").replace("</body>", ""), encoding="utf-8")
    ep = root / "expect.json"
    ep.write_text(json.dumps(expect_full(), ensure_ascii=False), encoding="utf-8")
    run(
        "family_review_checks.py",
        [root, "--pages", "ch19.html", "ch19-1.html", "--expect", ep, "--no-inbound"],
        1,
        ["缺 <body>", "REQUIRED-SKIP"],
        ["Traceback"],
    )


@case("family: --expect 文件缺失判必检 SKIP")
def _(root):
    make_family(root)
    run(
        "family_review_checks.py",
        [
            root,
            "--pages",
            "ch19.html",
            "ch19-1.html",
            "--expect",
            root / "nope.json",
            "--no-inbound",
        ],
        1,
        ["读取/解析失败", "REQUIRED-SKIP"],
        ["Traceback"],
    )


@case("family: --expect JSON 非法判必检 SKIP")
def _(root):
    make_family(root)
    ep = root / "expect.json"
    ep.write_text("{not json", encoding="utf-8")
    run(
        "family_review_checks.py",
        [root, "--pages", "ch19.html", "ch19-1.html", "--expect", ep, "--no-inbound"],
        1,
        ["读取/解析失败", "REQUIRED-SKIP"],
        ["Traceback"],
    )


@case("family: secret 只输出数量行号，stdout 与报告均不含令牌原文")
def _(root):
    token = "sk-ABCDEFGHIJ1234567890"
    make_family(root)
    p = root / "ch19-1.html"
    p.write_text(
        p.read_text(encoding="utf-8") + f"\n<!-- {token} -->\n", encoding="utf-8"
    )
    ep = root / "expect.json"
    ep.write_text(json.dumps(expect_full(), ensure_ascii=False), encoding="utf-8")
    outp = root / "rep.txt"
    run(
        "family_review_checks.py",
        [
            root,
            "--pages",
            "ch19.html",
            "ch19-1.html",
            "--expect",
            ep,
            "--no-inbound",
            "--out",
            outp,
        ],
        1,
        ["真实apiKey=1 处", "-> FAIL"],
        [token],
    )
    assert token not in outp.read_text(encoding="utf-8"), "报告泄露令牌原文"


@case("family: h2 属性顺序 + 单引号 id 仍识别（章节覆盖/深链不误判）")
def _(root):
    make_family(root)
    p = root / "ch19-1.html"
    p.write_text(
        p.read_text(encoding="utf-8").replace(
            '<h2 id="s01">', "<h2 class=\"sec\" id='s01'>"
        ),
        encoding="utf-8",
    )
    ep = root / "expect.json"
    ep.write_text(json.dumps(expect_full(), ensure_ascii=False), encoding="utf-8")
    run(
        "family_review_checks.py",
        [root, "--pages", "ch19.html", "ch19-1.html", "--expect", ep, "--no-inbound"],
        0,
        ["h2=['s01']", "必检 SKIP: 0", "合计 FAIL: 0"],
        ["未登记进 content_sections", "-> FAIL", "Traceback"],
    )


AUTOLOAD_HIT = [
    '<script src="https://cdn.example/x.js"></script>',
    "<script src='https://cdn.example/x.js'></script>",
    '<script src="//cdn.example/x.js"></script>',
    '<img src="https://img.example/a.png">',
    '<link rel="stylesheet" href="https://fonts.example/css">',
    "<link rel=stylesheet href=https://fonts.example/css>",
    '<iframe src="https://x.example/a.html"></iframe>',
    '<video poster="https://x.example/p.jpg"></video>',
    '<object data="https://x.example/o.swf"></object>',
    '<style>@import "https://x.example/a.css";</style>',
    "<style>@import url('https://x.example/a.css');</style>",
    "<style>.a{background:url(https://x.example/b.png)}</style>",
    '<style>.a{background:url("https://x.example/b.png")}</style>',
    '<link rel="preconnect" href="https://x.example">',
    '<img src="local.png" srcset="https://b.example/2.png 2x">',
    '<img srcset="https://a.example/1.png 1x, https://b.example/2.png 2x">',
    '<source srcset="https://b.example/2.png 2x">',
    '<base href="https://x.example/">',
    '<meta http-equiv="refresh" content="0;url=https://x.example/">',
    '<meta content="0; URL=https://x.example/" http-equiv="refresh">',
    '<svg><image href="https://x.example/a.png"/></svg>',
    '<svg><image xlink:href="https://x.example/a.png"/></svg>',
    '<svg><use href="https://x.example/s.svg#i"/></svg>',
    '<svg><feImage href="https://x.example/a.png"/></svg>',
    '<iframe srcdoc="&lt;img src=&quot;https://x.example/a.png&quot;&gt;"></iframe>',
    "<iframe srcdoc='<img src=\"https://x.example/a.png\">'></iframe>",
    "<iframe srcdoc=\"<img src='https://x.example/a.png'>\"></iframe>",
    "<SCRIPT SRC='https://x.example/a.js'></SCRIPT>",
    '<script\n  src = "https://x.example/a.js"\n></script>',
    '<div style="background:url(https://x.example/b.png)">x</div>',
    "<style>@import url(https://x.example/a.css);</style>",
    '<link rel="icon" href="https://x.example/f.ico">',
    '<link rel="manifest" href="https://x.example/m.json">',
    '<audio src="https://x.example/a.mp3"></audio>',
    '<track src="https://x.example/t.vtt">',
    '<input type="image" src="https://x.example/b.png">',
    '<embed src="https://x.example/e.swf">',
]
AUTOLOAD_MISS = [
    '<a href="https://example.com/article">文本链接</a>',
    '<a href="//example.com/a">协议相对文本链接</a>',
    '<link rel="canonical" href="https://example.com/">',
    '<link rel="alternate" href="https://example.com/rss">',
    '<link rel="author" href="https://example.com/a">',
    '<link rel="license" href="https://example.com/l">',
    '<link rel="help" href="https://example.com/h">',
    '<link rel="search" href="https://example.com/s">',
    '<link rel="prev" href="https://example.com/p">',
    '<link rel="next" href="https://example.com/n">',
    '<link rel="bookmark" href="https://example.com/b">',
    '<img src="data:image/png;base64,AAAA">',
    '<img src="assets/a.png">',
    '<img srcset="assets/a.png 1x, assets/b.png 2x">',
    '<script src="local.js"></script>',
    '<iframe src="archify-demo.html"></iframe>',
    '<iframe srcdoc="&lt;img src=&quot;assets/a.png&quot;&gt;"></iframe>',
    "<style>.a{background:url(assets/b.png)}</style>",
    "<style>.a{background:url(data:image/png;base64,AA)}</style>",
    '<a href="https://x.example">链接</a><p>https://x.example 纯文本</p>',
    '<!-- <script src="https://x.example/a.js"></script> -->',
    "<!-- <style>.a{background:url(https://x.example/b.png)}</style> -->",
    "<pre><code>.a{background:url(https://x.example/b.png)}</code></pre>",
    '<pre><code>@import "https://x.example/a.css";</code></pre>',
    "<code>url(https://x.example/b.png)</code>",
    '<template><img src="https://x.example/a.png"></template>',
    '<svg xmlns="http://www.w3.org/2000/svg"><rect/></svg>',
    '<iframe src="about:blank"></iframe>',
    '<img src="blob:https://x.example/uuid">',
    '<a href="mailto:x@example.com">mail</a><a href="tel:123">tel</a>',
    '<base href="/">',
    '<meta http-equiv="refresh" content="0;url=local.html">',
]


@case("scan: 渲染期自动外联识别矩阵（命中/不误报）")
def _(root):
    import wrap_up_scan as W

    for h in AUTOLOAD_HIT:
        assert W.autoload_remote(h), f"漏检自动外联: {h}"
    for h in AUTOLOAD_MISS:
        assert not W.autoload_remote(h), f"误报自动外联: {h} -> {W.autoload_remote(h)}"


def scan_site(root, page_extra="", index_extra="", art_extra=None):
    """建站点 + 同文基线目录；art_extra 给定时建带 receipt 的 archify artifact。"""
    import hashlib

    (root / "ch19.html").write_text(
        page("Ch19", '<h2 id="s01">概览</h2>\n<p>正文。</p>' + page_extra),
        encoding="utf-8",
    )
    (root / "index.html").write_text(
        page("index", '<a href="ch19.html">Ch19</a>' + index_extra), encoding="utf-8"
    )
    if art_extra is not None:
        f = root / "archify-demo.html"
        f.write_text(page("demo", art_extra), encoding="utf-8")
        sha = hashlib.sha256(f.read_bytes()).hexdigest()
        d = root / "validation" / "archify" / "demo"
        d.mkdir(parents=True, exist_ok=True)
        (d / "x.finalize.json").write_text(
            json.dumps({"artifact": {"sha256": sha}}), encoding="utf-8"
        )
    old = root / "old"
    old.mkdir(exist_ok=True)
    (old / "ch19.html").write_text(
        (root / "ch19.html").read_text(encoding="utf-8"), encoding="utf-8"
    )
    return [root, "--baseline-dir", old, "--require-baseline", "--require-index"]


@case("scan: 页面远程 script 记 problem")
def _(root):
    run(
        "wrap_up_scan.py",
        scan_site(root, page_extra='<script src="https://cdn.example/x.js"></script>'),
        1,
        ["ch19: 渲染期自动外联 1 处", "<script src>"],
    )


@case("scan: index 远程 css 记 problem")
def _(root):
    run(
        "wrap_up_scan.py",
        scan_site(
            root, index_extra='<link rel="stylesheet" href="https://x.example/a.css">'
        ),
        1,
        ["index.html: 渲染期自动外联 1 处"],
    )


@case("scan: artifact 远程 img 记 problem（无外联时同站点须 0 问题）")
def _(root):
    run("wrap_up_scan.py", scan_site(root, art_extra="<p>图产物</p>"), 0, ["问题 0 项"])
    run(
        "wrap_up_scan.py",
        scan_site(root, art_extra='<img src="https://x.example/a.png">'),
        1,
        ["archify-demo.html: 渲染期自动外联 1 处"],
    )


@case("scan: <a href> 文本链接与 canonical 不计自动外联")
def _(root):
    run(
        "wrap_up_scan.py",
        scan_site(
            root,
            page_extra='<a href="https://example.com/a">外链文本</a>',
            index_extra='<a href="https://example.com/b">外链</a>'
            '<link rel="canonical" href="https://example.com/">',
        ),
        0,
        ["问题 0 项"],
    )


@case("audit: --require-pages 下缺页判 ERROR exit 1")
def _(root):
    run(
        "audit_iframe_overflow.py",
        [root / "nope.html", "--require-pages"],
        1,
        ["[ERROR]", "不存在", "--require-pages 必检未满足"],
    )


@case("audit: 未声明必检时缺页记 SKIP exit 0")
def _(root):
    run("audit_iframe_overflow.py", [root / "nope.html"], 0, ["[SKIP]", "不存在"])


@case("audit: --require-pages 下 glob 零匹配判 ERROR exit 1")
def _(root):
    run(
        "audit_iframe_overflow.py",
        ["--glob", str(root / "zzz-*.html"), "--require-pages"],
        1,
        ["扫描到 0 个页面", "必检审计不得为空"],
    )


@case("audit: 未声明必检时零匹配记 SKIP exit 0")
def _(root):
    run(
        "audit_iframe_overflow.py",
        ["--glob", str(root / "zzz-*.html")],
        0,
        ["[SKIP]", "扫描到 0 个页面"],
    )


@case("fidelity: 壳层边界后正文删除判 DIFF（不在壳层起点截断）")
def _(root):
    a = (
        '<h2 id="s01">节一</h2>\n<p>甲。</p>\n<nav class="pagenav">导航</nav>\n'
        '<p>壳层后重要正文。</p>\n<h2 id="s02">节二</h2>\n<p>乙。</p>'
    )
    b = a.replace("<p>壳层后重要正文。</p>\n", "")
    run(
        "fidelity_check.py",
        fidelity_pages(root, a, F_STUB, b),
        1,
        ["[DIFF]", "壳层后重要正文"],
    )


@case("fidelity: </main> 之后正文删除判 DIFF")
def _(root):
    a = (
        '<main><h2 id="s01">节</h2>\n<p>甲。</p></main>\n'
        "<p>main之后重要正文。</p>\n<footer>页脚</footer>"
    )
    b = a.replace("<p>main之后重要正文。</p>\n", "")
    run(
        "fidelity_check.py",
        fidelity_pages(root, a, F_STUB, b),
        1,
        ["[DIFF]", "main之后重要正文"],
    )


@case("fidelity: 壳层 nav/footer/pagenav 文本跳过但其后正文保留")
def _(root):
    import fidelity_check as FC

    f = root / "x.html"
    f.write_text(
        page(
            "X",
            '<h2 id="s01">节</h2><p>甲。</p><nav class="pagenav">导航文本</nav>'
            "<footer>页脚文本</footer><p>乙。</p>",
        ),
        encoding="utf-8",
    )
    t = FC.section_text(FC.section_blocks(str(f))[0][1], set())
    assert t == "节甲。乙。", repr(t)


@case("fidelity: 正文搬进 template 不渲染判 DIFF")
def _(root):
    a = '<h2 id="s01">节</h2>\n<p>重要正文。</p>'
    b = '<h2 id="s01">节</h2>\n<template><p>重要正文。</p></template>'
    run("fidelity_check.py", fidelity_pages(root, a, F_STUB, b), 1, ["[DIFF]"])


@case("fidelity: svg 内不计章节 h2 但 a/id 照收；template 内全不计")
def _(root):
    import fidelity_check as FC

    f = root / "x.html"
    f.write_text(
        page(
            "X",
            '<h2 id="s01">真节</h2><p>真。</p>'
            '<svg><g id="fig1"></g><a href="https://ext.example/x">svg链接</a>'
            '<h2 id="s02">svg假节</h2></svg>'
            '<template><h2 id="s03">tpl假节</h2><p>隐藏正文。</p>'
            '<a href="https://ext.example/tpl">tpl链接</a></template>',
        ),
        encoding="utf-8",
    )
    assert [t for t, _ in FC.section_blocks(str(f))] == ["真节"]
    assert "隐藏正文" not in FC.text(str(f), set())
    p = FC.scan(str(f))[1]
    assert "fig1" in p.ids, p.ids
    assert "s02" in p.ids, p.ids
    assert not ({"s03"} & p.ids), p.ids
    assert "https://ext.example/x" in p.hrefs, p.hrefs
    assert "https://ext.example/tpl" not in p.hrefs, p.hrefs


@case("fidelity: h2 内 svg title 与 script 文本不进节标题")
def _(root):
    import fidelity_check as FC

    for inner, want in (
        ("<svg><title>图标</title></svg>", "甲乙"),
        ("<script>var x=1</script>", "甲乙"),
        ('<svg><path d="M0 0"/></svg>', "甲乙"),
    ):
        src = f'<h2 id="s1">甲{inner}乙</h2><p>正文。</p>'
        got = FC.norm_title("".join(FC.scan_src(src)[1].h2[0][3]))
        assert got == want, (inner, got)
        assert FC.block_text(src, set()) == "甲乙正文。", FC.block_text(src, set())


@case("fidelity: 未闭合 h2 整节不丢且列 INFO")
def _(root):
    import fidelity_check as FC

    a = '<h2 id="s01">甲标题<p>甲正文。</p><h2 id="s02">乙标题</h2><p>乙。</p>'
    f = root / "old.html"
    f.write_text(page("O", a), encoding="utf-8")
    blocks = FC.section_blocks(str(f))
    assert len(blocks) == 2, blocks
    assert "甲正文" in FC.section_text(blocks[0][1], set())
    assert FC.scan(str(f))[1].unclosed == 1
    run(
        "fidelity_check.py",
        fidelity_pages(root, a, F_STUB, a),
        0,
        ["[INFO 未闭合 h2]"],
    )


@case("fidelity: 重复节 id 恒列 INFO 且归一取首个")
def _(root):
    import fidelity_check as FC

    a = (
        '<h2 id="s01">甲</h2><p>甲正文。</p>'
        '<h2 id="s01">乙</h2><p>乙正文。<a href="#s01">链</a></p>'
    )
    f = root / "old.html"
    f.write_text(page("O", a), encoding="utf-8")
    assert FC.page_titles(str(f))["s01"] == "甲"
    run(
        "fidelity_check.py",
        fidelity_pages(
            root,
            a,
            '<h2 id="s01">甲</h2><p>甲正文。</p>',
            '<h2 id="s01">乙</h2><p>乙正文。<a href="#s01">链</a></p>',
        ),
        1,
        ["[INFO 重复节 id]", "[lost x1] #T:甲"],
    )


@case("fidelity: 无 id 的重复标题仍列 INFO")
def _(root):
    t = "<h2>节</h2>\n<p>甲。</p>\n<h2>节</h2>\n<p>甲。</p>"
    run(
        "fidelity_check.py",
        fidelity_pages(root, t, F_STUB, t, href=False),
        0,
        ["[INFO 重复节标题]"],
    )


@case("fidelity: 子页含 stub 标记的多余块仍列 INFO（仅母页免列）")
def _(root):
    chi = (
        '<h2 id="s01">节</h2>\n<p>甲。</p>\n'
        '<h2 id="s02">节</h2>\n<p>完整内容见子页多余块。</p>'
    )
    run(
        "fidelity_check.py",
        fidelity_pages(root, F_ONE, F_STUB, chi),
        0,
        ["[INFO 未匹配候选节]"],
    )


@case("family: 整节被注释掉判节缺失 FAIL 而非内容 PASS")
def _(root):
    make_family(root)
    p = root / "ch19-1.html"
    s = p.read_text(encoding="utf-8")
    i, j = s.index('<h2 id="s01">'), s.index('<p class="figcap">')
    p.write_text(s[:i] + "<!-- " + s[i:j] + " -->" + s[j:], encoding="utf-8")
    ep = root / "expect.json"
    ep.write_text(json.dumps(expect_full(), ensure_ascii=False), encoding="utf-8")
    run(
        "family_review_checks.py",
        [root, "--pages", "ch19.html", "ch19-1.html", "--expect", ep, "--no-inbound"],
        1,
        ["节缺失 FAIL"],
    )


@case("family: has_id 不认 data-id/aria-id/注释/JS 里的 id")
def _(root):
    import family_review_checks as FR

    for src in (
        '<div data-id="s01">x</div>',
        '<div aria-id="s01">x</div>',
        '<!-- id="s01" -->',
        "<script>var s = 'id=\"s01\"';</script>",
        '<div id="s01x">x</div>',
        '<div grid="s01">x</div>',
    ):
        assert not FR.has_id(src, "s01"), f"误判锚点存在: {src}"
    assert FR.has_id('<div id="s01">x</div>', "s01")
    assert FR.has_id("<div id='s01'>x</div>", "s01")
    assert FR.has_id("<div id=s01>x</div>", "s01")
    assert FR.section_ids("<h2 id=s01>甲</h2>") == ["s01"]
    assert FR.section_ids('<!-- <h2 id="s01">假</h2> --><h2 id="s02">真</h2>') == [
        "s02"
    ]


@case("family: 注释里的 id 不掩盖断锚（深链判 FAIL）")
def _(root):
    make_family(root)
    par, chi = root / "ch19.html", root / "ch19-1.html"
    par.write_text(
        par.read_text(encoding="utf-8").replace(
            "</body>", '<a href="ch19-1.html#s99">假锚</a></body>'
        ),
        encoding="utf-8",
    )
    chi.write_text(
        chi.read_text(encoding="utf-8").replace("</body>", '<!-- id="s99" --></body>'),
        encoding="utf-8",
    )
    ep = root / "expect.json"
    ep.write_text(json.dumps(expect_full(), ensure_ascii=False), encoding="utf-8")
    run(
        "family_review_checks.py",
        [root, "--pages", "ch19.html", "ch19-1.html", "--expect", ep, "--no-inbound"],
        1,
        ["ch19.html -> ch19-1.html#s99: FAIL"],
    )


@case("family: 令牌紧贴中文仍检出且 stdout/报告均脱敏")
def _(root):
    token = "sk-ABCDEFGHIJ1234567890"
    make_family(root)
    for n in ("ch19.html", "ch19-1.html"):
        p = root / n
        p.write_text(
            p.read_text(encoding="utf-8").replace(
                "<li>文档A</li>", f"<li>文档{token}</li>"
            ),
            encoding="utf-8",
        )
    ep = root / "expect.json"
    ep.write_text(json.dumps(expect_full(), ensure_ascii=False), encoding="utf-8")
    outp = root / "rep.txt"
    run(
        "family_review_checks.py",
        [
            root,
            "--pages",
            "ch19.html",
            "ch19-1.html",
            "--expect",
            ep,
            "--no-inbound",
            "--out",
            outp,
        ],
        1,
        ["真实apiKey=1 处", "[REDACTED]"],
        [token],
    )
    assert token not in outp.read_text(encoding="utf-8"), "报告泄露令牌原文"


@case("family: 无引号 h2 id 仍识别（章节覆盖/深链不误判）")
def _(root):
    make_family(root)
    p = root / "ch19-1.html"
    p.write_text(
        p.read_text(encoding="utf-8").replace('<h2 id="s01">', "<h2 id=s01>"),
        encoding="utf-8",
    )
    ep = root / "expect.json"
    ep.write_text(json.dumps(expect_full(), ensure_ascii=False), encoding="utf-8")
    run(
        "family_review_checks.py",
        [root, "--pages", "ch19.html", "ch19-1.html", "--expect", ep, "--no-inbound"],
        0,
        ["h2=['s01']", "合计 FAIL: 0", "必检 SKIP: 0"],
        ["-> FAIL", "Traceback"],
    )


@case("family: 标签平衡含 h2（未闭合 h2 兜底判 FAIL）")
def _(root):
    make_family(root)
    p = root / "ch19-1.html"
    p.write_text(
        p.read_text(encoding="utf-8").replace(
            '<h2 id="s01">细节</h2>', '<h2 id="s01">细节'
        ),
        encoding="utf-8",
    )
    ep = root / "expect.json"
    ep.write_text(json.dumps(expect_full(), ensure_ascii=False), encoding="utf-8")
    run(
        "family_review_checks.py",
        [root, "--pages", "ch19.html", "ch19-1.html", "--expect", ep, "--no-inbound"],
        1,
        ["h2:1/0"],
    )


@case("scan: 注释与 pre/code 内远程引用不误报（端到端）")
def _(root):
    run(
        "wrap_up_scan.py",
        scan_site(
            root,
            page_extra='<!-- <script src="https://x.example/a.js"></script> -->'
            "<pre><code>.a{background:url(https://x.example/b.png)}</code></pre>",
            index_extra='<!-- <link rel="stylesheet" href="https://x.example/a.css"> -->',
            art_extra="<pre><code>@import 'https://x.example/a.css';</code></pre>",
        ),
        0,
        ["问题 0 项"],
    )


@case("scan: srcset/base/meta refresh/SVG/srcdoc 远程记 problem")
def _(root):
    for extra, label in (
        ('<img src="local.png" srcset="https://b.example/2.png 2x">', "<img srcset>"),
        ('<base href="https://x.example/">', "<base href>"),
        (
            '<meta http-equiv="refresh" content="0;url=https://x.example/">',
            "<meta refresh>",
        ),
        ('<svg><image href="https://x.example/a.png"/></svg>', "<image href>"),
        (
            '<iframe srcdoc="&lt;img src=&quot;https://x.example/a.png&quot;&gt;"></iframe>',
            "<img src>",
        ),
    ):
        run(
            "wrap_up_scan.py",
            scan_site(root, page_extra=extra),
            1,
            ["ch19: 渲染期自动外联", label],
        )


@case("scan: @import url() 同一资源不双重计数")
def _(root):
    import wrap_up_scan as W

    hits = W.autoload_remote("<style>@import url('https://x.example/a.css');</style>")
    assert len(hits) == 1, hits
    assert hits[0] == ("css @import", "https://x.example/a.css"), hits


@case("scan: h2 属性顺序变体下锚点序列不一致不得静默判真")
def _(root):
    args = scan_site(root)
    cur = '<h2 class="sec" id="s01">概览</h2>\n<p>正文。</p>'
    old = cur + '\n<h2 class="sec" id="s02">细节</h2>\n<p>细节。</p>'
    (root / "ch19.html").write_text(page("Ch19", cur), encoding="utf-8")
    (root / "old" / "ch19.html").write_text(page("Ch19", old), encoding="utf-8")
    run("wrap_up_scan.py", args, 1, ["锚点序列与旧版不一致"])


@case("scan: 锚点断链用解析器（单引号 id 不误报、注释 id 不冒充）")
def _(root):
    args = scan_site(root)
    (root / "c.html").write_text(
        page("C", "<h2 id='s01'>节</h2>\n<p>甲。</p>\n<!-- id=\"s02\" -->"),
        encoding="utf-8",
    )
    (root / "ch19.html").write_text(
        page(
            "Ch19",
            '<h2 id="s01">概览</h2>\n<p>正文。</p>\n'
            '<a href="c.html#s01">真锚</a>\n<a href="c.html#s02">假锚</a>',
        ),
        encoding="utf-8",
    )
    (root / "old" / "ch19.html").write_text(
        (root / "ch19.html").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (root / "index.html").write_text(
        page("index", '<a href="ch19.html">Ch19</a><a href="c.html">C</a>'),
        encoding="utf-8",
    )
    run(
        "wrap_up_scan.py",
        args,
        1,
        ["锚点断链: ch19.html -> c.html#s02"],
        ["锚点断链: ch19.html -> c.html#s01"],
    )


@case("audit: RESULT 提取锚定 div#p，不误匹配 wrapper 脚本源码")
def _(root):
    import audit_iframe_overflow as A

    assert A.parse_dump(A.WRAPPER + '<div id="p">RESULT::NO_IFRAME</div>') == []
    rows = A.parse_dump(A.WRAPPER + '<div id="p">NO_ACCESS</div>')
    assert len(rows) == 1 and rows[0][0] == "ERROR", rows
    assert A.parse_dump(A.WRAPPER + '<div id="p">PENDING</div>')[0][0] == "ERROR"
    assert A.parse_dump('<div id="p">RESULT::NO_IFRAME</div>') == []
    ok = A.parse_dump(
        '<div id="p">RESULT::FRAME src=a.html innerW=1 innerH=2 '
        "artScrollH=3 artScrollW=4 overflowY=1 overflowX=0</div>"
    )
    assert ok[0][0] == "a.html" and ok[0][1]["overflowY"] == "1", ok
    ent = A.parse_dump(
        '<div id="p">RESULT::FRAME src=a.html?x=1&amp;y=2 innerW=1 innerH=2 '
        "artScrollH=3 artScrollW=4 overflowY=0 overflowX=0</div>"
    )
    assert ent[0][0] == "a.html?x=1&y=2", ent
    bad = A.parse_dump('<div id="p">RESULT::NO_ACCESS_INNER</div>')
    assert bad == [("ERROR", "NO_ACCESS_INNER")], bad


def append_body(root, name, extra):
    f = root / name
    s = f.read_text(encoding="utf-8")
    assert "</body>" in s, name
    f.write_text(s.replace("</body>", extra + "\n</body>"), encoding="utf-8")


def sub_body(root, name, old, new):
    f = root / name
    s = f.read_text(encoding="utf-8")
    assert s.count(old) == 1, (name, old, s.count(old))
    f.write_text(s.replace(old, new), encoding="utf-8")


@case("fidelity: svg 内 a[href] 删除判 lost（svg 渲染，链接照收）")
def _(root):
    old = (
        '<h2 id="s01">节</h2>\n<p>甲。</p>\n'
        '<svg><a href="https://ext.example/x">l</a></svg>'
    )
    run(
        "fidelity_check.py",
        fidelity_pages(root, old, F_STUB, F_ONE),
        1,
        ["[lost x1] https://ext.example/x"],
    )


@case("scan: 指向 svg 内真实 id 的深链不判断链")
def _(root):
    args = scan_site(root)
    (root / "c.html").write_text(
        page("C", '<svg><g id="fig1"></g></svg><h2 id="s01">节</h2><p>甲。</p>'),
        encoding="utf-8",
    )
    (root / "ch19.html").write_text(
        page(
            "Ch19",
            '<h2 id="s01">概览</h2><p>正文。</p><a href="c.html#fig1">图</a>',
        ),
        encoding="utf-8",
    )
    (root / "old" / "ch19.html").write_text(
        (root / "ch19.html").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (root / "index.html").write_text(
        page("index", '<a href="ch19.html">Ch19</a><a href="c.html">C</a>'),
        encoding="utf-8",
    )
    run("wrap_up_scan.py", args + ["--new-page", "c"], 0, absent=["锚点断链"])


@case("family: 指向 svg 内真实 id 的深链判 PASS")
def _(root):
    def edit(r):
        append_body(r, "ch19.html", '<svg><g id="fig1"></g></svg>')
        append_body(r, "ch19-1.html", '<a href="ch19.html#fig1">图</a>')

    family_run(
        root,
        expect_full(),
        0,
        ["ch19-1.html -> ch19.html#fig1: PASS"],
        edit=edit,
    )


@case("scan: rel 混合令牌 canonical stylesheet 仍计自动外联")
def _(root):
    run(
        "wrap_up_scan.py",
        scan_site(
            root,
            page_extra='<link rel="canonical stylesheet" href="https://cdn.example/x.css">',
        ),
        1,
        ["渲染期自动外联", "https://cdn.example/x.css"],
    )


@case("scan: alternate stylesheet 仍豁免（非用户选择不 fetch）")
def _(root):
    run(
        "wrap_up_scan.py",
        scan_site(
            root,
            page_extra='<link rel="alternate stylesheet" href="https://cdn.example/x.css">',
        ),
        0,
        ["问题 0 项"],
    )


@case("scan: link preload imagesrcset 远程记 problem")
def _(root):
    run(
        "wrap_up_scan.py",
        scan_site(
            root,
            page_extra='<link rel="preload" as="image" imagesrcset="https://x.example/a.png 1x">',
        ),
        1,
        ["渲染期自动外联", "https://x.example/a.png"],
    )


@case("scan: srcdoc 超深度上限须有信号，不得静默判过")
def _(root):
    inner = '<img src="https://x.example/a.png">'
    for _ in range(5):
        inner = (
            '<iframe srcdoc="'
            + inner.replace("&", "&amp;").replace('"', "&quot;")
            + '"></iframe>'
        )
    run(
        "wrap_up_scan.py",
        scan_site(root, page_extra=inner),
        1,
        ["srcdoc depth", "超上限"],
    )


@case("scan: @import 无尾分号同一资源不双重计数")
def _(root):
    import wrap_up_scan as W

    for css in (
        '<style>@import url("https://x.example/a.css")</style>',
        '<style>@import url("https://x.example/a.css");</style>',
        '<style>@import "https://x.example/a.css";</style>',
    ):
        hits = W.autoload_remote(css)
        assert len(hits) == 1, (css, hits)
        assert hits[0][1] == "https://x.example/a.css", hits


@case("scan: 单引号 href 跨页断锚判 broken（提取侧解析器口径）")
def _(root):
    args = scan_site(root)
    (root / "c.html").write_text(
        page("C", "<h2 id='s01'>节</h2><p>甲。</p>"), encoding="utf-8"
    )
    (root / "ch19.html").write_text(
        page(
            "Ch19",
            "<h2 id=\"s01\">概览</h2><p>正文。</p><a href='c.html#s99'>断锚</a>",
        ),
        encoding="utf-8",
    )
    (root / "old" / "ch19.html").write_text(
        (root / "ch19.html").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (root / "index.html").write_text(
        page("index", '<a href="ch19.html">Ch19</a><a href="c.html">C</a>'),
        encoding="utf-8",
    )
    run(
        "wrap_up_scan.py",
        args + ["--new-page", "c"],
        1,
        ["锚点断链: ch19.html -> c.html#s99"],
    )


@case("scan: 注释内 href 不判断链（注释不渲染）")
def _(root):
    run(
        "wrap_up_scan.py",
        scan_site(root, page_extra='<!-- <a href="ghost.html#s9">示例</a> -->'),
        0,
        ["问题 0 项"],
        ["锚点断链"],
    )


@case("scan: index 单引号 href 仍收录页面")
def _(root):
    args = scan_site(root)
    (root / "index.html").write_text(
        page("index", "<a href='ch19.html'>Ch19</a>"), encoding="utf-8"
    )
    run("wrap_up_scan.py", args, 0, ["问题 0 项"], ["未收录页面"])


@case("family: 单引号跨页深链断锚判 FAIL")
def _(root):
    family_run(
        root,
        expect_full(),
        1,
        ["ch19-1.html -> ch19.html#s99: FAIL"],
        edit=lambda r: append_body(r, "ch19-1.html", "<a href='ch19.html#s99'>断</a>"),
    )


@case("family: 单引号 pagenav 目标缺失判 FAIL")
def _(root):
    family_run(
        root,
        expect_full(),
        1,
        ["pagenav -> ghost.html: FAIL"],
        edit=lambda r: append_body(
            r, "ch19-1.html", "<div class='pagenav'><a href='ghost.html'>x</a></div>"
        ),
    )


@case("family: 单引号 anchor-chips 仍识别（ids==chips）")
def _(root):
    family_run(
        root,
        expect_full(),
        0,
        edit=lambda r: sub_body(
            r, "ch19-1.html", '<a href="#s01">细节</a>', "<a href='#s01'>细节</a>"
        ),
    )


@case("family: 单引号 stub 深链仍识别")
def _(root):
    family_run(
        root,
        expect_full(),
        0,
        ["深链=['ch19-1.html#s01']"],
        edit=lambda r: sub_body(
            r,
            "ch19.html",
            '<a href="ch19-1.html#s01">Ch19-1</a>',
            "<a href='ch19-1.html#s01'>Ch19-1</a>",
        ),
    )


@case("family: 单引号入链深链仍识别")
def _(root):
    make_family(root)
    (root / "next.html").write_text(
        page("Next", "<a href='ch19-1.html#s01'>入链</a>"), encoding="utf-8"
    )
    e = expect_full()
    e["_inbound"] = {"page": "next.html", "family_prefix": "ch19"}
    ep = root / "expect.json"
    ep.write_text(json.dumps(e, ensure_ascii=False), encoding="utf-8")
    run(
        "family_review_checks.py",
        [root, "--pages", "ch19.html", "ch19-1.html", "--expect", ep],
        0,
        ["next.html -> ch19-1.html#s01: PASS"],
        ["无 ch19*#sNN 入链 FAIL"],
    )


@case("family: 节内唯一 table 被注释判内容 FAIL（分节与全页口径一致）")
def _(root):
    family_run(
        root,
        expect_full(),
        1,
        [
            "table=0 pre=0 card=0",
            "-> FAIL",
            "全页 table=0 pre=0 | 分节(table,pre)={'s01': (0, 0)}",
        ],
        edit=lambda r: sub_body(
            r,
            "ch19-1.html",
            "<table><tr><td>单元格</td></tr></table>",
            "<!-- <table><tr><td>单元格</td></tr></table> -->",
        ),
    )


@case("family: 节内唯一 pre 被注释判内容 FAIL")
def _(root):
    def edit(r):
        sub_body(
            r,
            "ch19-1.html",
            "<table><tr><td>单元格</td></tr></table>",
            "<pre>代码</pre>",
        )
        sub_body(r, "ch19-1.html", "<pre>代码</pre>", "<!-- <pre>代码</pre> -->")

    family_run(root, expect_full(), 1, ["table=0 pre=0", "-> FAIL"], edit=edit)


@case("family: 注释含 stub marker 不误 FAIL")
def _(root):
    family_run(
        root,
        expect_full(),
        0,
        edit=lambda r: append_body(r, "ch19-1.html", "<!-- 完整内容见 -->"),
    )


@case("family: kebab 检查忽略注释内 iframe 名")
def _(root):
    family_run(
        root,
        expect_full(),
        0,
        absent=["Bad_Name"],
        edit=lambda r: append_body(
            r, "ch19-1.html", '<!-- <iframe src="Bad_Name.html"></iframe> -->'
        ),
    )


@case("family: kebab 检查识别单引号 iframe 名")
def _(root):
    family_run(
        root,
        expect_full(),
        1,
        ["违规=['Bad_Name.html']"],
        edit=lambda r: append_body(
            r, "ch19-1.html", "<iframe src='Bad_Name.html'></iframe>"
        ),
    )


@case("family: 单引号 iframe src 仍与期望 artifact 比对")
def _(root):
    family_run(
        root,
        expect_full(),
        0,
        ["iframe=['archify-demo.html']"],
        edit=lambda r: sub_body(
            r,
            "ch19-1.html",
            '<iframe src="archify-demo.html"></iframe>',
            "<iframe src='archify-demo.html'></iframe>",
        ),
    )


@case("family: 非 sNN h2 未登记判章节覆盖必检 SKIP")
def _(root):
    family_run(
        root,
        expect_full(),
        1,
        ["节 intro 未登记进 content_sections"],
        edit=lambda r: append_body(
            r, "ch19-1.html", '<h2 id="intro">引言</h2><p>引言正文。</p>'
        ),
    )


@case("family: 非 sNN 节可声明 na 理由")
def _(root):
    e = expect_full()
    e["ch19-1.html"]["na"] = {"intro": "引言节不参与内容比对"}
    family_run(
        root,
        e,
        0,
        ["ch19-1.html intro: 节检查 N/A（引言节不参与内容比对）"],
        edit=lambda r: append_body(
            r, "ch19-1.html", '<h2 id="intro">引言</h2><p>引言正文。</p>'
        ),
    )


@case("audit: NO_ACCESS/PENDING 显式归因，不输出 wrapper 脚本碎片")
def _(root):
    import audit_iframe_overflow as A

    for token in ("NO_ACCESS", "PENDING"):
        rows = A.parse_dump(
            A.WRAPPER.replace('<div id="p">PENDING</div>', f'<div id="p">{token}</div>')
        )
        assert len(rows) == 1 and rows[0][0] == "ERROR", rows
        assert token in rows[0][1], rows
        assert "textContent" not in rows[0][1], rows
        assert "out.join" not in rows[0][1], rows


@case("audit: 畸形 FRAME 行降级 ERROR，不崩溃")
def _(root):
    import audit_iframe_overflow as A

    for chunk in (
        "FRAME src=my file.html h=10",
        "FRAME src=a.html bogus",
        "FRAME h=10",
    ):
        rows = A.parse_dump(f'<div id="p">RESULT::{chunk}</div>')
        assert rows == [("ERROR", chunk)], (chunk, rows)


TPL_DRAFT = (
    '<template><h2 id="s02">草稿</h2><p>'
    + "模板草稿内容。" * 40
    + "</p><table><tr><td>t</td></tr></table></template>"
)
TPL_NOH2 = (
    "<template><p>"
    + "模板草稿内容。" * 40
    + "</p><table><tr><td>t</td></tr></table></template>"
)


@case("family: template 内 table/长文本不得计入节内容必检")
def _(root):
    family_run(
        root,
        expect_full(),
        1,
        ["table=0 pre=0", "-> FAIL"],
        edit=lambda r: sub_body(
            r, "ch19-1.html", DETAIL, "<p>真实正文很短。</p>" + TPL_DRAFT
        ),
    )


@case("family: 无 h2 的 template 同样不得计入节内容必检")
def _(root):
    family_run(
        root,
        expect_full(),
        1,
        ["table=0 pre=0", "-> FAIL"],
        edit=lambda r: sub_body(
            r, "ch19-1.html", DETAIL, "<p>真实正文很短。</p>" + TPL_NOH2
        ),
    )


@case("family: 全页 table/pre 分布与分节同口径（template 不计）")
def _(root):
    family_run(
        root,
        expect_full(),
        0,
        ["ch19-1.html: 全页 table=1 pre=0"],
        edit=lambda r: append_body(r, "ch19-1.html", TPL_NOH2),
    )


@case("fidelity: strip_hidden 剥 template/svg 子树与注释，保留渲染标签")
def _(root):
    import fidelity_check as FC

    src = (
        '<h2 id="s01">节</h2><p>甲&amp;乙</p><!-- <table>x</table> -->'
        "<template><table><tr><td>t</td></tr></table></template>"
        "<svg><rect/><text>图内字</text></svg><table><tr><td>真</td></tr></table>"
    )
    got = FC.strip_hidden(src)
    assert "<template" not in got and "<svg" not in got, got
    assert "图内字" not in got and "t</td>" not in got, got
    assert got.count("<table") == 1, got
    assert "<p>甲&amp;乙</p>" in got, got
    assert '<h2 id="s01">节</h2>' in got, got


@case("scan: 带 query 的跨页锚点参与断链判定")
def _(root):
    args = scan_site(root)
    (root / "t.html").write_text(
        page("T", '<h2 id="s99">节</h2><p>甲。</p>'), encoding="utf-8"
    )
    (root / "ch19.html").write_text(
        page(
            "Ch19",
            '<h2 id="s01">概览</h2><p>正文。</p><a href="t.html?x=1#s01">q</a>',
        ),
        encoding="utf-8",
    )
    (root / "old" / "ch19.html").write_text(
        (root / "ch19.html").read_text(encoding="utf-8"), encoding="utf-8"
    )
    run(
        "wrap_up_scan.py",
        args + ["--exclude", "t"],
        1,
        ["锚点断链: ch19.html -> t.html#s01"],
    )


@case("family: 带 query 的跨页深链参与断链判定")
def _(root):
    family_run(
        root,
        expect_full(),
        1,
        ["ch19-1.html -> ch19.html#s99: FAIL"],
        edit=lambda r: append_body(
            r, "ch19-1.html", '<a href="ch19.html?x=1#s99">q</a>'
        ),
    )


@case("fidelity: anchor_links 与 html_targets 对 query 同口径")
def _(root):
    import fidelity_check as FC

    for src in (
        '<a href="a.html?x=1#s01">q</a>',
        '<a href="a.html?x=1&amp;y=2#s01">q</a>',
        "<a href='a.html?x=1#s01'>q</a>",
    ):
        assert FC.anchor_links(src) == [("a.html", "s01")], (src, FC.anchor_links(src))
        assert FC.html_targets(src) == ["a.html"], (src, FC.html_targets(src))


@case("scan: URL 编码锚点与 index 链接实存文件不误报断链")
def _(root):
    args = scan_site(root, index_extra='<a href="my%20page.html">M</a>')
    (root / "my page.html").write_text(
        page("M", '<h2 id="s01">节</h2><p>甲。</p>'), encoding="utf-8"
    )
    (root / "ch19.html").write_text(
        page(
            "Ch19",
            '<h2 id="s01">概览</h2><p>正文。</p><a href="my%20page.html#s01">m</a>',
        ),
        encoding="utf-8",
    )
    (root / "old" / "ch19.html").write_text(
        (root / "ch19.html").read_text(encoding="utf-8"), encoding="utf-8"
    )
    run(
        "wrap_up_scan.py",
        args + ["--exclude", "my page"],
        0,
        absent=["锚点断链", "index.html 断链"],
    )


@case("scan: 单引号/无引号 archify iframe 目标缺失仍记 problem")
def _(root):
    for frag in (
        "<iframe src='archify-missing.html'></iframe>",
        "<iframe src=archify-missing.html></iframe>",
    ):
        run(
            "wrap_up_scan.py",
            scan_site(root, page_extra=frag),
            1,
            ["iframe 目标缺失 archify-missing.html"],
        )


@case("fidelity: svg 内 h2 闭合不得提前结束外层 h2 标题")
def _(root):
    import fidelity_check as FC

    src = '<h2 id="s01">A<svg><h2 id="s02">B</h2></svg>C</h2><p>正文。</p>'
    p = FC.scan_src(src)[1]
    assert len(p.h2) == 1, p.h2
    assert FC.norm_title("".join(p.h2[0][3])) == "AC", p.h2
    assert p.unclosed == 0, p.unclosed


@case("fidelity: class 直接挂在 a 自身时 href 仍收")
def _(root):
    import fidelity_check as FC

    assert FC.class_hrefs('<a class="topnav" href="a.html">A</a>', "topnav") == [
        "a.html"
    ]
    assert FC.class_hrefs("<a class=\"x topnav\" href='b.html'>B</a>", "topnav") == [
        "b.html"
    ]


@case("fidelity: 未闭合 svg/template 吞后续 h2（已声明固有限制）")
def _(root):
    import fidelity_check as FC

    assert FC.snn_ids('<svg><h2 id="s01">T</h2>') == []
    assert FC.snn_ids('<template><h2 id="s01">T</h2>') == []
    assert FC.snn_ids('<svg></svg><h2 id="s01">T</h2>') == ["s01"]


@case("fidelity: strip_hidden 保真边界（实体补分号/闭合规范化/CDATA 剥除）")
def _(root):
    import fidelity_check as FC

    assert FC.strip_hidden("<p>a&amp b</p>") == "<p>a&amp; b</p>"
    assert FC.strip_hidden("<p>a&#38 b</p>") == "<p>a&#38; b</p>"
    assert FC.strip_hidden("<DIV>x</DIV>") == "<DIV>x</div>"
    assert FC.strip_hidden("<p>x</p >") == "<p>x</p>"
    assert FC.strip_hidden("<p>a</p><![CDATA[raw<x>]]><p>b</p>") == "<p>a</p><p>b</p>"
    raw = '<a href="a.html?x=1&ampy=2#s01">q</a>'
    assert FC.strip_hidden(raw) == raw, FC.strip_hidden(raw)


@case("fidelity: strip_hidden 不剥 skip-class 与壳层（启发式粗粒度）")
def _(root):
    import fidelity_check as FC

    src = (
        '<h2 id="s01">节</h2><p>正文甲</p>'
        '<p class="figcap">图 X-1 说明</p><footer>页脚文本</footer>'
    )
    got = FC.strip_hidden(src)
    assert "图 X-1 说明" in got and "页脚文本" in got, got
    assert "图 X-1 说明" not in FC.section_text(
        got, set(FC.DEFAULT_SKIP_CLASSES.split(","))
    )


@case("scan: 非 iframe 的 archify src 不计入 iframe 目标检查（设计内收窄）")
def _(root):
    run(
        "wrap_up_scan.py",
        scan_site(root, page_extra='<script src="archify-missing.html"></script>'),
        0,
        absent=["iframe 目标缺失"],
    )


@case("scan: 编码斜杠与加号锚点按 unquote 语义判定")
def _(root):
    args = scan_site(root)
    (root / "sub").mkdir()
    (root / "sub" / "page.html").write_text(
        page("S", '<h2 id="s01">节</h2><p>甲。</p>'), encoding="utf-8"
    )
    (root / "a+b.html").write_text(
        page("B", '<h2 id="s01">节</h2><p>甲。</p>'), encoding="utf-8"
    )
    (root / "ch19.html").write_text(
        page(
            "Ch19",
            '<h2 id="s01">概览</h2><p>正文。</p>'
            '<a href="sub%2Fpage.html#s01">s</a>'
            '<a href="a+b.html#s01">b</a>'
            '<a href="a%20b.html#s01">x</a>',
        ),
        encoding="utf-8",
    )
    (root / "old" / "ch19.html").write_text(
        (root / "ch19.html").read_text(encoding="utf-8"), encoding="utf-8"
    )
    run(
        "wrap_up_scan.py",
        args + ["--exclude", "a+b"],
        1,
        ["锚点断链: ch19.html -> a%20b.html#s01"],
        ["sub%2Fpage.html", "a+b.html"],
    )


@case("fidelity: 编码 query 与大写后缀目标页仍参与断链判定")
def _(root):
    import fidelity_check as FC

    for h, tgt in (
        ("a.html%3Fx=1#s01", "a.html%3Fx=1"),
        ("a.html%3fx=1#s01", "a.html%3fx=1"),
        ("a.HTML#s01", "a.HTML"),
        ("a.HTML?x=1#s01", "a.HTML"),
        ("a.HTML%3Fx=1#s01", "a.HTML%3Fx=1"),
        ("a.html?x=1#s01", "a.html"),
    ):
        src = f'<a href="{h}">q</a>'
        assert FC.anchor_links(src) == [(tgt, "s01")], (h, FC.anchor_links(src))
        assert FC.html_targets(src) == [tgt], (h, FC.html_targets(src))
    for h in ("a.html.bak#s01", "a.htmlx#s01", "#s01", "a.html%23s01"):
        src = f'<a href="{h}">q</a>'
        assert FC.anchor_links(src) == [], (h, FC.anchor_links(src))
        assert FC.html_targets(src) == [], (h, FC.html_targets(src))
    assert FC.link_path("a.html%3Fx=1#s01") == "a.html"
    assert FC.link_path("a.HTML?x=1#s") == "a.HTML"
    assert FC.link_path("my%20page.html#s01") == "my page.html"


@case("fidelity: hrefs_family 编码 query 先 unquote 再剥（三 helper 同口径）")
def _(root):
    import fidelity_check as FC

    (root / "a.html").write_text(
        '<h2 id="s01">节甲</h2><p>正文。</p>', encoding="utf-8"
    )
    titles = {str((root / "a.html").resolve()): {"s01": "节甲"}}
    for h in ("a.html#s01", "a.html?x=1#s01", "a.html%3Fx=1#s01"):
        (root / "old.html").write_text(f'<a href="{h}">x</a>', encoding="utf-8")
        got = FC.hrefs_family([str(root / "old.html")], set(titles), titles)
        assert dict(got) == {"#T:节甲": 1}, (h, dict(got))


@case("scan: 编码 query/大写后缀锚点断链不得静默判过")
def _(root):
    for href in ("missing.html%3Fx=1#s01", "MISSING.HTML#s01"):
        args = scan_site(root)
        (root / "ch19.html").write_text(
            page(
                "Ch19",
                f'<h2 id="s01">概览</h2><p>正文。</p><a href="{href}">q</a>',
            ),
            encoding="utf-8",
        )
        (root / "old" / "ch19.html").write_text(
            (root / "ch19.html").read_text(encoding="utf-8"), encoding="utf-8"
        )
        run("wrap_up_scan.py", args, 1, ["锚点断链: ch19.html -> " + href])


@case("scan: archify iframe 带 query/frag/大写后缀仍查目标存在性")
def _(root):
    for src, want in (
        ("archify-missing.html?v=1", "archify-missing.html"),
        ("archify-missing.html#f", "archify-missing.html"),
        ("archify-missing.html%3Fv=1", "archify-missing.html"),
        ("archify-missing.HTML", "archify-missing.HTML"),
    ):
        for q in ('"', "'", ""):
            run(
                "wrap_up_scan.py",
                scan_site(root, page_extra=f"<iframe src={q}{src}{q}></iframe>"),
                1,
                ["iframe 目标缺失 " + want],
            )


@case("scan: archify iframe 带 query/frag 实存目标不误报缺失")
def _(root):
    for src in ("archify-demo.html?v=1", "archify-demo.html#f"):
        run(
            "wrap_up_scan.py",
            scan_site(
                root,
                page_extra=f'<iframe src="{src}"></iframe>',
                art_extra="<p>图产物</p>",
            ),
            0,
            ["问题 0 项"],
            absent=["iframe 目标缺失"],
        )


ZT_SCRIPTS = (
    "measure_iframe_height.sh",
    "measure_shell_bottoms.py",
    "audit_iframe_overflow.py",
    "loopback_serve.py",
)
LOCAL_PROTO = "file" + "://"
CROSS_ORIGIN_FLAG = "--allow-file-access-from-files"
APPROVAL_ENV = "ARCHIFY_RENDER_APPROVED"


def zt_env(root, **extra):
    es, zs = root / "es.log", root / "zs.log"
    es.touch()
    zs.touch()
    return dict(os.environ, ZT_ES_LOG=str(es), ZT_ZS_LOG=str(zs), **extra)


def zt_run(root, child_code, env=None, code=0, contains=(), absent=(), opts=()):
    env = env if env is not None else zt_env(root)
    r = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / "dlp_watch.py"),
            *opts,
            "--",
            sys.executable,
            "-c",
            child_code,
        ],
        capture_output=True,
        text=True,
        env=env,
    )
    out = r.stdout + r.stderr
    assert r.returncode == code, (
        f"dlp_watch 期望 exit {code} 实际 {r.returncode}\n{out}"
    )
    for s in contains:
        assert s in out, f"dlp_watch 输出缺 {s!r}\n{out}"
    for s in absent:
        assert s not in out, f"dlp_watch 输出不应含 {s!r}\n{out}"
    return out


@case("zerotrust: 渲染脚本与共享供页 helper 源码不得含本地文件协议 URL")
def _(root):
    for name in ZT_SCRIPTS:
        p = SCRIPTS / name
        assert p.is_file(), f"缺 {name}"
        assert LOCAL_PROTO not in p.read_text(encoding="utf-8"), (
            f"{name} 仍含本地文件协议 URL：Chrome 打开本地文件即触发 file_send_limit 审计上报"
        )


@case("zerotrust: 渲染脚本不得带跨源本地读 flag（同源回环后不需要）")
def _(root):
    for name in ZT_SCRIPTS:
        assert CROSS_ORIGIN_FLAG not in (SCRIPTS / name).read_text(encoding="utf-8"), (
            name
        )


@case("zerotrust: 渲染脚本不得设 --user-data-dir（profile 落仓库内同样被判审计）")
def _(root):
    for name in ZT_SCRIPTS:
        assert "--user-data-dir" not in (SCRIPTS / name).read_text(encoding="utf-8"), (
            f"{name} 设了 --user-data-dir：指向仓库/交付目录内时 Chrome 打开自身 profile "
            "内部文件同样触发 file_send_limit（2026-12-09 18:08 实证）；"
            "改独立临时 profile 须先受控实测，未实测禁改"
        )


@case("zerotrust: 共享 helper 回环 URL + 窄化 bypass + 外部出站仍黑洞")
def _(root):
    import loopback_serve as L

    assert L.page_url(54321, "x.html") == "http://127.0.0.1:54321/x.html"
    a = L.chrome_args(1200, 800, 6000)
    assert "--proxy-server=127.0.0.1:1" in a, a
    assert "--proxy-bypass-list=<-loopback>" in a, a
    assert CROSS_ORIGIN_FLAG not in a, a
    b = L.chrome_args(1200, 800, 6000, bypass="127.0.0.1:54321")
    assert "--proxy-bypass-list=<-loopback>;127.0.0.1:54321" in b, b
    assert "--proxy-bypass-list=127.0.0.1:54321" not in b, b
    assert "--proxy-server=127.0.0.1:1" in b, b


@case("zerotrust: local_server 真实供页、仅绑回环、退出即关且副本即删")
def _(root):
    import urllib.error
    import urllib.request

    import loopback_serve as L

    with L.probe_copy("_probe-selfcheck", "<p>ok</p>") as cp:
        with L.local_server(root, probe_dir=cp.parent) as port:
            with urllib.request.urlopen(
                L.page_url(port, L.PROBE_PREFIX + cp.name), timeout=5
            ) as r:
                assert r.read().decode() == "<p>ok</p>"
            assert str(port) in L.page_url(port, cp.name)
        try:
            urllib.request.urlopen(L.page_url(port, "x"), timeout=2)
            raise AssertionError("服务退出后仍可达")
        except urllib.error.URLError:
            pass
    assert not cp.exists(), "probe_copy 退出后未删副本"
    assert not list(root.glob("_probe-selfcheck*")), root


@case("zerotrust: 未获用户显式授权时闸门拒绝渲染")
def _(root):
    import loopback_serve as L

    saved = os.environ.pop(APPROVAL_ENV, None)
    try:
        try:
            L.require_approval()
            raise AssertionError("缺渲染审批闸门：未批准仍可渲染")
        except RuntimeError as e:
            assert APPROVAL_ENV in str(e), e
        os.environ[APPROVAL_ENV] = "1"
        L.require_approval()
    finally:
        if saved is None:
            os.environ.pop(APPROVAL_ENV, None)
        else:
            os.environ[APPROVAL_ENV] = saved


@case("zerotrust: 未授权时两个 .py 干净拦停 exit 94，不抛 traceback 不启 Chrome")
def _(root):
    (root / "empty.html").write_text("", encoding="utf-8")
    env = dict(os.environ)
    env.pop(APPROVAL_ENV, None)
    for script, args in (
        ("audit_iframe_overflow.py", [root / "empty.html", "--require-pages"]),
        ("measure_shell_bottoms.py", [root]),
    ):
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / script)] + [str(a) for a in args],
            capture_output=True,
            text=True,
            env=env,
        )
        out = r.stdout + r.stderr
        assert r.returncode == 94, (script, r.returncode, out)
        assert "[ERROR]" in out and APPROVAL_ENV in out, (script, out)
        assert "Traceback" not in out, (script, out)


@case("zerotrust: 不可读页显式 ERROR exit 1，不得降级为空页 WARN（回环供页副作用）")
def _(root):
    p = root / "noaccess.html"
    p.write_text('<iframe src="archify-x.html"></iframe>', encoding="utf-8")
    os.chmod(p, 0)
    env = dict(os.environ)
    env.pop(APPROVAL_ENV, None)
    try:
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "audit_iframe_overflow.py"),
                str(p),
                "--require-pages",
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        out = r.stdout + r.stderr
        assert r.returncode == 1, (r.returncode, out)
        assert "[ERROR]" in out and "不可读" in out, out
        assert "[WARN]" not in out, out
        assert "合计溢出/错误数: 1" in out, out
    finally:
        os.chmod(p, 0o644)


@case("zerotrust: 不可读页三入口一致 fail-fast（bottoms RENDER_FAILED / .sh exit 91）")
def _(root):
    p = root / "shell.html"
    p.write_text("<p>x</p>", encoding="utf-8")
    os.chmod(p, 0)
    env = dict(os.environ)
    env.pop(APPROVAL_ENV, None)
    try:
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / "measure_shell_bottoms.py"), str(root)],
            capture_output=True,
            text=True,
            env=env,
        )
        out = r.stdout + r.stderr
        assert r.returncode == 1, (r.returncode, out)
        assert "RENDER_FAILED" in out and "不可读" in out, out
        assert "bottom=" not in out, out
        s = subprocess.run(
            ["bash", str(SCRIPTS / "measure_iframe_height.sh"), str(p), "1134"],
            capture_output=True,
            text=True,
            env=env,
        )
        so = s.stdout + s.stderr
        assert s.returncode == 91, (s.returncode, so)
        assert "不可读" in so, so
    finally:
        os.chmod(p, 0o644)


@case("zerotrust: 可读性校验归一共享 helper，三入口均实际接上")
def _(root):
    t = (SCRIPTS / "loopback_serve.py").read_text(encoding="utf-8")
    assert "def ensure_readable(" in t, "共享 helper 缺 ensure_readable"
    for name in ("audit_iframe_overflow.py", "measure_shell_bottoms.py"):
        s = (SCRIPTS / name).read_text(encoding="utf-8")
        assert "ensure_readable(" in s, f"{name} 未实际调用 ensure_readable"
    sh = (SCRIPTS / "measure_iframe_height.sh").read_text(encoding="utf-8")
    assert '[ -r "$src" ]' in sh, ".sh 缺可读性校验"


@case("zerotrust: 三个渲染入口均经闸门与回环供页（静态守卫）")
def _(root):
    for name in ZT_SCRIPTS[:3]:
        t = (SCRIPTS / name).read_text(encoding="utf-8")
        assert "loopback_serve" in t, f"{name} 未复用共享 helper"
        for call in ("require_approval()", "local_server(", "page_url("):
            assert call in t, f"{name} 未实际调用 {call}（仅 import 不算接上）"


@case("zerotrust: 看门狗增量过滤四分支（基线/轮转/无基线/不可读）")
def _(root):
    import dlp_watch as W

    fake = [
        "[t1] app:Chrome open file:/x/a.html",
        "[t2] unrelated line",
        '[t3] file send audit info:{"strategyType":"file_send_limit"}',
        "[t4] reportFileSend return: ok",
    ]
    got, note = W.new_events(fake[:1], fake)
    assert len(got) == 2 and not note and all("t1" not in x for x in got), (got, note)
    got, note = W.new_events(fake, fake[:2])
    assert note and "轮转" in note, note
    got, note = W.new_events(None, fake)
    assert len(got) == 3 and "基线" in note, (got, note)
    assert W.new_events(fake, None)[1] == "日志不可读"


@case("zerotrust: 看门狗跨基线多行事件不得漏检（基线末行是事件头，路径行跑后追加）")
def _(root):
    import dlp_watch as W

    head = "[2026-12-10 10:16:37.000] [info] file send audit info:{"
    before = ["[b0] pad", head]
    after = before + ['  "file" : "\\/repo\\/_probe-span-1.html",', "}"]
    got, note = W.new_events(before, after)
    assert not note, note
    assert W.attributed(got, ["_probe-"]), f"跨基线事件被整块丢弃: {got!r}"


@case("zerotrust: 看门狗末行原地重写须显式告知（同行容让不得掩盖重写）")
def _(root):
    import dlp_watch as W

    got, note = W.new_events(["safe"], ["ordinary"])
    assert note and "重写" in note, (got, note)


@case("zerotrust: 看门狗按路径归因，排除他人探针与背景噪声")
def _(root):
    import dlp_watch as W

    mixed = [
        "[t5] open file:/Users/x/other/_probe-tmp-999.html",
        "[t6] open file:/repo/validation/_zt-verify-abc/shell.html",
        "[t7] open file:/Users/x/Downloads/unrelated.pdf",
    ]
    got = W.attributed(mixed, ["_zt-verify-abc"])
    assert len(got) == 1 and "_zt-verify-abc" in got[0], got


@case("zerotrust: 看门狗日志不可读时拒绝渲染（不静默放行）")
def _(root):
    env = dict(
        os.environ, ZT_ES_LOG=str(root / "nope.log"), ZT_ZS_LOG=str(root / "nope2.log")
    )
    zt_run(root, "pass", env=env, code=1, contains=["日志不可读", "拒绝渲染"])


@case("zerotrust: 看门狗跑后日志不可读时不得宣称前提满足（exit 1）")
def _(root):
    env = zt_env(root)
    child = "import os,pathlib;p=pathlib.Path(os.environ['ZT_ES_LOG']);os.chmod(p,0)"
    try:
        zt_run(
            root,
            child,
            env=env,
            code=1,
            contains=["跑后日志不可读", "无法核验"],
            absent=["前提满足"],
        )
    finally:
        os.chmod(env["ZT_ES_LOG"], 0o644)


@case("zerotrust: 看门狗命中可归因告警即 exit 1 停批并打印证据")
def _(root):
    child = (
        "import os,pathlib;"
        "p=pathlib.Path(os.environ['ZT_ES_LOG']);"
        "p.write_text(p.read_text()+'[t9] app:Chrome open file:/x/_probe-overflow-1.html\\n')"
    )
    zt_run(root, child, code=1, contains=["STOP", "_probe-overflow-1.html", "不得继续"])


@case("zerotrust: 看门狗零可归因新增时放行并透传子进程 exit code")
def _(root):
    child = (
        "import os,pathlib,sys;"
        "p=pathlib.Path(os.environ['ZT_ES_LOG']);"
        "p.write_text(p.read_text()+'[t9] app:Chrome open file:/Users/x/Downloads/unrelated.pdf\\n');"
        "sys.exit(7)"
    )
    zt_run(root, child, code=7, contains=["前提满足", "背景=1"], absent=["STOP"])


@case("zerotrust: 看门狗不得自行授予渲染闸门")
def _(root):
    env = zt_env(root)
    env.pop(APPROVAL_ENV, None)
    child = f"import os,sys;sys.exit(0 if os.environ.get({APPROVAL_ENV!r})=='1' else 3)"
    zt_run(root, child, env=env, code=3, absent=["STOP"])


@case("zerotrust: 看门狗日志轮转后行数变多仍须失败退出（按行数切片会漏检）")
def _(root):
    env = zt_env(root)
    Path(env["ZT_ES_LOG"]).write_text("[b0] pad\n[b1] pad\n", encoding="utf-8")
    child = (
        "import os,pathlib,tempfile;"
        "p=pathlib.Path(os.environ['ZT_ES_LOG']);"
        "new='[t1] app:Chrome open file:/x/_probe-overflow-9.html\\n"
        "[t2] pad\\n[t3] pad\\n';"
        "fd,tmp=tempfile.mkstemp(dir=str(p.parent));"
        "os.write(fd,new.encode());os.close(fd);os.replace(tmp,p)"
    )
    zt_run(
        root,
        child,
        env=env,
        code=1,
        contains=["轮转", "无法完整核验增量"],
        absent=["前提满足", "自检失败"],
    )


@case("zerotrust: 看门狗日志原地重写（行数不减）须失败退出")
def _(root):
    env = zt_env(root)
    Path(env["ZT_ES_LOG"]).write_text("[b0] pad\n[b1] pad\n", encoding="utf-8")
    child = (
        "import os,pathlib;"
        "p=pathlib.Path(os.environ['ZT_ES_LOG']);"
        "p.write_text('[t1] app:Chrome open file:/x/_probe-overflow-9.html\\n[b1] pad\\n')"
    )
    zt_run(
        root,
        child,
        env=env,
        code=1,
        contains=["重写", "无法完整核验增量"],
        absent=["前提满足", "自检失败"],
    )


@case("zerotrust: 看门狗轮转后即使零告警也须失败退出（前提不可核验，不得宣称满足）")
def _(root):
    env = zt_env(root)
    Path(env["ZT_ES_LOG"]).write_text("[b0] pad\n[b1] pad\n", encoding="utf-8")
    child = (
        "import os,pathlib,tempfile;"
        "p=pathlib.Path(os.environ['ZT_ES_LOG']);"
        "fd,tmp=tempfile.mkstemp(dir=str(p.parent));"
        "os.write(fd,b'[n0] pad\\n[n1] pad\\n[n2] pad\\n[n3] pad\\n[n4] pad\\n');"
        "os.close(fd);os.replace(tmp,p)"
    )
    zt_run(
        root,
        child,
        env=env,
        code=1,
        contains=["轮转", "无法完整核验增量"],
        absent=["前提满足", "STOP", "自检失败"],
    )


@case("zerotrust: 看门狗重写后即使零告警也须失败退出（前提不可核验）")
def _(root):
    env = zt_env(root)
    Path(env["ZT_ES_LOG"]).write_text("[b0] pad\n[b1] pad\n", encoding="utf-8")
    child = (
        "import os,pathlib;"
        "p=pathlib.Path(os.environ['ZT_ES_LOG']);"
        "p.write_text('[n0] pad\\n[n1] pad\\n')"
    )
    zt_run(
        root,
        child,
        env=env,
        code=1,
        contains=["重写", "无法完整核验增量"],
        absent=["前提满足", "STOP", "自检失败"],
    )


@case("zerotrust: 看门狗多行 JSON 审计事件按块归因（路径在后续行）")
def _(root):
    block = (
        "[2026-12-09 12:36:04.665] [info] file send audit info:{\n"
        '  "strategyType" : "file_send_limit",\n'
        '  "fileList" : [\n    {\n'
        '      "file" : "\\/x\\/_probe-overflow-1.html",\n'
        '      "bytes" : 10\n    }\n  ]\n}\n'
    )
    child = (
        "import os,pathlib;"
        "p=pathlib.Path(os.environ['ZT_ES_LOG']);"
        f"p.write_text(p.read_text()+{block!r})"
    )
    zt_run(
        root,
        child,
        code=1,
        contains=["STOP", "_probe-overflow-1.html", "不得继续"],
        absent=["前提满足"],
    )


@case("zerotrust: 看门狗跨基线事件须停批（基线含事件头，路径行跑后追加）")
def _(root):
    (root / "es.log").write_text(
        "[b0] pad\n[2026-12-10 10:16:37.000] [info] file send audit info:{\n",
        encoding="utf-8",
    )
    tail = '  "file" : "\\/repo\\/_probe-span-1.html"\n}\n'
    child = (
        "import os,pathlib;"
        "p=pathlib.Path(os.environ['ZT_ES_LOG']);"
        f"p.write_text(p.read_text()+{tail!r})"
    )
    zt_run(
        root,
        child,
        code=1,
        contains=["STOP", "_probe-span-1.html"],
        absent=["前提满足"],
    )


@case("zerotrust: 看门狗事件块超长截断须显式告知（不得静默判过）")
def _(root):
    import dlp_watch as W

    lines = ["[2026-12-10 10:16:37.000] [info] file send audit info:{"]
    lines += [f'  "pad{i}" : 0,' for i in range(W.BLOCK_MAX_LINES + 5)]
    lines += ['  "file" : "\\/repo\\/_probe-long-1.html"', "}"]
    for before in ([], None):
        got, note = W.new_events(before, lines)
        assert note and "截断" in note, (before, got, note)


@case("zerotrust: 看门狗归一 JSON 转义斜杠（含 / 的 --marker 可归因）")
def _(root):
    block = (
        "[2026-12-09 12:36:04.665] [info] file send audit info:{\n"
        '  "file" : "\\/repo\\/delivery\\/ch1.html"\n}\n'
    )
    child = (
        "import os,pathlib;"
        "p=pathlib.Path(os.environ['ZT_ES_LOG']);"
        f"p.write_text(p.read_text()+{block!r})"
    )
    zt_run(
        root,
        child,
        opts=["--marker", "/repo/delivery"],
        code=1,
        contains=["STOP", "ch1.html"],
        absent=["前提满足"],
    )


@case("zerotrust: 看门狗拒绝空 --marker（空串匹配一切会把背景噪声全归因本批）")
def _(root):
    zt_run(root, "pass", opts=["--marker", ""], code=2, contains=["不得为空"])


@case("zerotrust: 看门狗 --selfcheck 仅作用于自身选项（不得截获子命令参数）")
def _(root):
    r = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / "dlp_watch.py"),
            "--",
            sys.executable,
            "-c",
            "import sys;print('CHILD-RAN');sys.exit(7)",
            "--selfcheck",
        ],
        capture_output=True,
        text=True,
        env=zt_env(root),
    )
    out = r.stdout + r.stderr
    assert r.returncode == 7, f"子命令被自检截获或未执行: exit={r.returncode}\n{out}"
    assert "CHILD-RAN" in out, out


@case("zerotrust: 看门狗缺省归因覆盖项目渲染 profile（_chrome- 前缀）")
def _(root):
    import dlp_watch as W

    assert "_chrome-" in W.DEFAULT_MARKERS, W.DEFAULT_MARKERS
    block = (
        "[2026-12-10 10:16:37.000] [info] file send audit info:{\n"
        '  "file" : "\\/Users\\/x\\/AIOTK\\/validation\\/_chrome-oxf3enuh\\/GPUCache\\/index"\n}\n'
    )
    child = (
        "import os,pathlib;"
        "p=pathlib.Path(os.environ['ZT_ES_LOG']);"
        f"p.write_text(p.read_text()+{block!r})"
    )
    zt_run(
        root,
        child,
        code=1,
        contains=["STOP", "_chrome-oxf3enuh"],
        absent=["前提满足"],
    )


@case("zerotrust: probe_copy 不覆盖不删除用户文件，交付目录零残留")
def _(root):
    import loopback_serve as L

    sentinel = root / f"_probe-overflow-{os.getpid()}.html"
    sentinel.write_text("USER-DATA", encoding="utf-8")
    before = sorted(p.name for p in root.iterdir())
    with L.probe_copy("_probe-overflow", "<p>w</p>") as wp:
        assert wp.read_text(encoding="utf-8") == "<p>w</p>"
        assert sentinel.read_text(encoding="utf-8") == "USER-DATA", "副本覆盖了用户文件"
    assert sentinel.read_text(encoding="utf-8") == "USER-DATA", "用户文件被删"
    assert sorted(p.name for p in root.iterdir()) == before, "交付目录被写入探针"


@case("zerotrust: 只读交付目录仍可探针供页（副本不落交付目录）")
def _(root):
    import urllib.request

    import loopback_serve as L

    (root / "a.html").write_text("<p>A</p>", encoding="utf-8")
    os.chmod(root, 0o555)
    try:
        with L.probe_copy("_probe-height", "<p>W</p>") as wp:
            with L.local_server(root, probe_dir=wp.parent) as port:
                with urllib.request.urlopen(
                    L.page_url(port, L.PROBE_PREFIX + wp.name), timeout=5
                ) as r:
                    assert r.read().decode() == "<p>W</p>"
                with urllib.request.urlopen(L.page_url(port, "a.html"), timeout=5) as r:
                    assert r.read().decode() == "<p>A</p>"
    finally:
        os.chmod(root, 0o755)


@case("zerotrust: 供页根覆盖 ../ 上级引用（否则回环供页 404 被当正常页）")
def _(root):
    import urllib.request

    import loopback_serve as L

    (root / "artifact.html").write_text("<p>ART</p>", encoding="utf-8")
    sub = root / "sub"
    sub.mkdir()
    shell = sub / "shell.html"
    shell.write_text('<iframe src="../artifact.html"></iframe>', encoding="utf-8")
    sr = L.serve_root_for(shell)
    assert sr == root.resolve(), sr
    with L.local_server(sr) as port:
        with urllib.request.urlopen(L.page_url(port, "artifact.html"), timeout=5) as r:
            assert r.read().decode() == "<p>ART</p>"
        with urllib.request.urlopen(L.page_url(port, "sub/shell.html"), timeout=5) as r:
            assert "../artifact.html" in r.read().decode()


@case("zerotrust: 供页根扩根有上界且拒绝文件系统根（超限须显式报错）")
def _(root):
    import loopback_serve as L

    deep = root
    for i in range(12):
        deep = deep / f"d{i}"
    deep.mkdir(parents=True)
    page = deep / "shell.html"
    page.write_text(
        '<iframe src="' + "../" * 12 + 'x.html"></iframe>', encoding="utf-8"
    )
    try:
        L.serve_root_for(page)
    except RuntimeError as e:
        assert "serve-root" in str(e), e
    else:
        raise AssertionError("超上界扩根未报错")
    with tempfile.TemporaryDirectory(prefix="zt-root-", dir="/tmp") as td:
        shallow = Path(td) / "shell.html"
        shallow.write_text(
            '<iframe src="' + "../" * 8 + 'x.html"></iframe>', encoding="utf-8"
        )
        try:
            L.serve_root_for(shallow)
        except RuntimeError as e:
            assert "文件系统根" in str(e), e
        else:
            raise AssertionError("扩到文件系统根未报错")


@case("zerotrust: 供页根超上界时 bottoms 干净拦停 exit 94（不抛 traceback）")
def _(root):
    deep = root
    for i in range(12):
        deep = deep / f"d{i}"
    deep.mkdir(parents=True)
    (deep / "p.html").write_text(
        '<iframe src="' + "../" * 12 + 'x.html"></iframe>', encoding="utf-8"
    )
    env = dict(os.environ)
    env.pop(APPROVAL_ENV, None)
    r = subprocess.run(
        [sys.executable, str(SCRIPTS / "measure_shell_bottoms.py"), str(deep)],
        capture_output=True,
        text=True,
        env=env,
    )
    out = r.stdout + r.stderr
    assert r.returncode == 94, (r.returncode, out)
    assert "超上界" in out and "Traceback" not in out, out


@case("zerotrust: 供页根识别非前缀 ../ 与百分号编码（否则资源 404 静默判过）")
def _(root):
    import urllib.request

    import loopback_serve as L

    (root / "artifact.html").write_text("<p>ART</p>", encoding="utf-8")
    sub = root / "sub"
    sub.mkdir()
    shell = sub / "shell.html"
    for src in ("assets/../../artifact.html", "%2e%2e/artifact.html", ".."):
        shell.write_text(f'<iframe src="{src}"></iframe>', encoding="utf-8")
        got = L.serve_root_for(shell)
        assert got == root.resolve(), (src, got)
    shell.write_text(
        '<iframe src="assets/../../artifact.html"></iframe>', encoding="utf-8"
    )
    with L.local_server(L.serve_root_for(shell)) as port:
        with urllib.request.urlopen(L.page_url(port, "artifact.html"), timeout=5) as r:
            assert r.read().decode() == "<p>ART</p>"


@case("zerotrust: 特殊文件名 URL 编码后真实可达（# ? 空格 引号）")
def _(root):
    import urllib.request

    import loopback_serve as L

    names = ["page#1.html", "a b.html", 'q"x.html', "p?y.html"]
    for n in names:
        (root / n).write_text(f"<p>{n}</p>", encoding="utf-8")
    with L.local_server(root) as port:
        for n in names:
            u = L.page_url(port, n)
            assert "#" not in u and "?" not in u and " " not in u, u
            with urllib.request.urlopen(u, timeout=5) as r:
                assert r.read().decode() == f"<p>{n}</p>", (n, u)


@case("zerotrust: 回环服务禁目录列表与符号链接越界")
def _(root):
    import urllib.error
    import urllib.request

    import loopback_serve as L

    outside = root / "secret.txt"
    outside.write_text("SECRET", encoding="utf-8")
    served = root / "served"
    served.mkdir()
    (served / "ok.html").write_text("OK", encoding="utf-8")
    (served / "link.html").symlink_to(outside)
    with L.local_server(served) as port:
        for path in ("/", "/link.html"):
            try:
                with urllib.request.urlopen(
                    f"http://127.0.0.1:{port}{path}", timeout=5
                ) as r:
                    body = r.read().decode()
                raise AssertionError(f"{path} 应被拒绝，实际 {r.status} {body[:60]!r}")
            except urllib.error.HTTPError as e:
                assert e.code in (403, 404), (path, e.code)


@case("zerotrust: iframe src 须 URL 编码 + HTML 转义（特殊文件名不破坏 wrapper）")
def _(root):
    import loopback_serve as L

    s = L.rel_src(root / 'a"b#c.html', root)
    assert s.startswith("/"), s
    assert '"' not in s and "#" not in s and " " not in s, s
    assert "%22" in s and "%23" in s, s
    assert L.rel_src(root / "sub" / "x.html", root) == "/sub/x.html"


@case(
    "zerotrust: rel_src 与 serve_root_for 符号链接命名空间一致（否则 iframe 404 静默判过）"
)
def _(root):
    import loopback_serve as L

    real = root / "real"
    (real / "sub").mkdir(parents=True)
    page = real / "sub" / "x.html"
    page.write_text('<link href="../assets/a.css">', encoding="utf-8")
    alias = root / "alias"
    alias.symlink_to(real, target_is_directory=True)
    apage = alias / "sub" / "x.html"
    sr = L.serve_root_for(apage)
    got = L.rel_src(apage, sr)
    assert got == "/sub/x.html", (
        f"符号链接根下 rel_src 产出 {got!r}：serve_root_for 已 resolve 而 page 未 resolve，"
        "relpath 跨命名空间产出 ../ 前缀，浏览器归一后 404 错误文档被当正常页"
    )


@case("zerotrust: bottoms 符号链接根下不得崩溃（须走到闸门 exit 94）")
def _(root):
    real = root / "real"
    deep = real / "sub" / "deep"
    deep.mkdir(parents=True)
    (deep / "pg.html").write_text(
        '<link href="../../assets/a.css"><p>x</p>', encoding="utf-8"
    )
    alias = root / "alias"
    alias.symlink_to(real, target_is_directory=True)
    env = dict(os.environ)
    env.pop(APPROVAL_ENV, None)
    r = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / "measure_shell_bottoms.py"),
            str(alias / "sub" / "deep"),
        ],
        capture_output=True,
        text=True,
        env=env,
    )
    out = r.stdout + r.stderr
    assert r.returncode == 94, (r.returncode, out)
    assert "ValueError" not in out and "Traceback" not in out, out


@case("zerotrust: 三入口实际接上供页根解析与探针 URL（静态守卫）")
def _(root):
    for name in (
        "audit_iframe_overflow.py",
        "measure_shell_bottoms.py",
        "measure_iframe_height.sh",
    ):
        t = (SCRIPTS / name).read_text(encoding="utf-8")
        assert "serve_root_for(" in t, f"{name} 未解析供页根（../ 资源会 404）"
    for name in ("audit_iframe_overflow.py", "measure_iframe_height.sh"):
        t = (SCRIPTS / name).read_text(encoding="utf-8")
        assert "rel_src(" in t, f"{name} iframe src 未编码转义"
        assert "PROBE_PREFIX" in t, f"{name} 未用探针前缀 URL"


def main():
    failed = 0
    for name, fn in CASES:
        with tempfile.TemporaryDirectory(prefix="selfcheck-") as td:
            try:
                fn(Path(td))
                print(f"OK   {name}")
            except AssertionError as e:
                failed += 1
                print(f"FAIL {name}\n{e}")
    print(
        f"\nSELFCHECK {'FAIL' if failed else 'OK'} ({len(CASES)} 用例，失败 {failed})"
    )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
