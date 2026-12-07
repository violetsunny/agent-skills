#!/usr/bin/env python3
"""verbatim 保真比对：剥标签比对两版页面纯文本，可选 href 多重集比对。

口径（references/rebuild-mode.md §2）：
  - 剥标签后空串拼接再归一化空白（两侧统一用空串，不能用空格，否则大量假阳性）。
  - void 标签（meta/link/br/img 等 13 个）不计入配对。
  - --skip-classes 整块跳过 = intentional miss 白名单（默认 lead/subtitle/figcap/footer-note/footer/eyebrow/header-eyebrow，
    均为 diagram-design editorial 壳通用组件名）。
  - --href-multiset：文本 diff 不覆盖链接，另行比对全部 a[href] 多重集并输出差集（补 §2 链接口径）。
  - --family 子页...（拆分家族模式，references/split-mode.md）：new 为母页，正文可能已搬入子页，
    整页全文相等必然 DIFF，故改为按 h2 标题文本逐节比对「旧整页 vs 母页+子页并集」：
    h2 与 a[href] 用 HTMLParser 提取（属性顺序、单双引号、字符实体、无 id 的 h2 均覆盖），
    跳过块按标签栈跟踪深度（嵌套同名标签不会提前结束跳过）。
    旧页或家族识别到 0 个 h2 → 判 FAIL，不得空扫描通过；整页模式旧页纯文本为空同样判 DIFF。
    同名节按**多重集消费**候选：先找文本精确相等且未被消费者，无则优先取不含 --stub-marker
    （默认「完整内容见」）的全文块、取最长者；一个候选只能抵扣一个旧节，份数不守恒判 MISSING。
    marker 在剥标签后的文本上匹配（内联标签拆开「完整内容<em>见</em>」仍识别为 stub）；
    全部候选都含 marker 时列 INFO 交人工裁决，不静默取最长。
    节块延伸到下一个 h2（末节到文件尾），**不在壳层起点截断**——截断会让壳层边界之后到
    下一 h2 之间的正文落在所有比对块之外，两侧同结构时删除该段仍判 IDENTICAL（静默丢失）。
    壳层子树（nav / footer / div.pagenav）文本由 section_text 跳过，壳层之后的正文保留比对。
    template 子树**不渲染**，其内 h2、a[href]、元素 id 一律不计；svg 子树**渲染**，
    其 a[href] 与元素 id 照收（svg 内 <a> 是真实链接、svg 内 id 可被 #frag 定位），
    但不计章节 h2，h2 标题文本也不吸收 svg/script/style 内文本（无障碍 <title> 非可见正文）。
    未闭合 h2 按下一 h2 起点或文件尾强制闭合收录并列 INFO，不静默丢弃整节。
    标题须保留，id 可重编号。**节块边界须两侧一致**：doclist 等清单在旧页落在某节内、
    在新家族落在节外（或反之）会计入不同节文本而报 DIFF，须人工裁决或统一布局。
    首节之前的正文（剔 nav/header/footer 与 skip-classes）比对旧页 vs 母页，不一致列 INFO。
    未被消费的候选：标题是新增的列 INFO 新增节；同标题多余全文块列 INFO 未匹配候选节
    （仅**母页**含 marker 的 stub 属预期剩余不列，子页含 marker 的多余块仍列）。
    家族模式 href 比对：家族内锚点按**目标页**节标题归一（子页 id 重编号后 旧 #s05 == 新 子页.html#s01）。
    目标页按 resolve() 后的绝对路径查表（旧页与家族页同名时不串表），tgt 走 link_path
    （剥 fragment → unquote → 剥 query，编码 query 同口径）、fragment 先 unquote，
    页内锚点（tgt 为空）恒用所在页自己的标题表。家族外链接两侧原样比对。
    只判「旧链接丢失」为差异；新增链接（家族导航/深链）列为 INFO 供人工裁决，不判 FAIL。
    节标题被改写会判 MISSING，须人工裁决或保留原标题。
    **固有限制**（均恒列 INFO 或须人工裁决，不依赖 --href-multiset）：
    同一页内重复 h2 标题（含无 id 的 h2）按标题归一无法区分指向哪一节，可能掩盖深链丢失；
    重复节 id 取首个（浏览器 #frag 语义），指向后续同 id 节的深链语义丢失须人工裁决；
    家族外链接的相对路径前缀差异（../x.html vs x.html）须人工裁决；
    **子页首节之前的正文不参与比对**（子页节前属壳层，旧页节前只与母页比）；
    **svg 子树的可见文本（<text> 等）不参与纯文本比对**（剥文本时整体跳过 svg，
    与 a[href]/id 照收的口径不同）：svg 内文字增删须靠 check_svg_geometry.py 与截图目视兜底；
    **未闭合的 skip-class / SKIP_TAGS（svg/template/iframe/script/style/head/title）块
    会吞掉其后正文与 h2**（畸形 HTML，_skip_depth/_hide_depth 永不复位），
    两侧同畸形时删除静默，须靠 family_review_checks.py 标签平衡与 snn_ids==chips 兜底。
    strip_hidden() 另给「按原始标签计数」的检查（family 节内容启发式）提供渲染后 HTML：
    剥 template/svg 等不渲染子树与注释，逐字保留其余标签，避免 template 内 table/长文本
    冒充真实节内容判 PASS；a[href]/id 提取仍走 scan_src（svg 内 a/id 照收），两者口径不同。
    所有 INFO 汇总为「待人工裁决 INFO: N」；exit 0 只证明机械检查通过，INFO 项须按
    references/task-flow.md §7 逐条裁决后才可关闭。

用法: python3 fidelity_check.py <old.html> <new.html> [--skip-classes a,b,c] [--href-multiset]
      python3 fidelity_check.py <old.html> <母页.html> --family 子页1.html 子页2.html [--href-multiset]
exit 0 = 文本 IDENTICAL（带 --href-multiset 时且 href 多重集相等）；exit 1 = 存在差异。
家族模式 exit 0 = 全部旧节在家族内找到同名节且文本一致、份数守恒（带 --href-multiset 时且旧链接无丢失）。仅 stdlib。
"""

import argparse
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

SKIP_TAGS = {
    "svg",
    "style",
    "script",
    "head",
    "iframe",
    "title",
    "meta",
    "link",
    "template",
}
HIDE_TAGS = {"template"}
SID_RE = re.compile(r"s\d+")
VOID = {
    "meta",
    "link",
    "br",
    "img",
    "hr",
    "input",
    "area",
    "base",
    "col",
    "embed",
    "source",
    "track",
    "wbr",
}
DEFAULT_SKIP_CLASSES = "lead,subtitle,figcap,footer-note,footer,eyebrow,header-eyebrow"


class Extract(HTMLParser):
    """剥标签取纯文本；跳过块用标签栈跟踪深度，嵌套同名标签不会提前结束跳过。"""

    def __init__(self, skip_classes, extra_skip_tags=()):
        super().__init__(convert_charrefs=True)
        self.out = []
        self.skip_classes = skip_classes
        self.extra_skip_tags = set(extra_skip_tags)
        self._stack = []
        self._skip_depth = None

    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            return
        self._stack.append(tag)
        if self._skip_depth is None:
            cls = dict(attrs).get("class", "") or ""
            if (
                tag in SKIP_TAGS
                or tag in self.extra_skip_tags
                or any(c in self.skip_classes for c in cls.split())
            ):
                self._skip_depth = len(self._stack)

    def handle_endtag(self, tag):
        if tag in self._stack:
            while self._stack and self._stack[-1] != tag:
                self._stack.pop()
            self._stack.pop()
        if self._skip_depth is not None and len(self._stack) < self._skip_depth:
            self._skip_depth = None

    def handle_data(self, data):
        if self._skip_depth is None:
            self.out.append(data)


def block_text(html, skip_classes, extra_skip_tags=()):
    p = Extract(skip_classes, extra_skip_tags)
    p.feed(html)
    p.close()
    return re.sub(r"\s+", " ", "".join(p.out)).strip()


def text(path, skip_classes):
    return block_text(open(path, encoding="utf-8").read(), skip_classes)


class _Rendered(HTMLParser):
    """重输出**渲染内容** HTML：剥除 HIDE_TAGS/SKIP_TAGS 子树、注释与 CDATA/处理指令。

    convert_charrefs=False + 原样回写数据/实体，下游 table/pre/card/文本计数正则与深链正则
    无需改动即可作用在渲染后 HTML 上。跳过块按标签栈跟踪深度（嵌套同名标签不提前结束跳过）；
    void 标签不压栈。**保真边界**（均渲染等价，不影响起始标签计数与深链正则）：
      - 起始标签与属性值经 get_starttag_text() 逐字保留（含大小写/引号/空白/属性内实体）；
      - 闭合标签按解析器规范化重建（小写、去空白），与起始标签不对称；
      - **无分号**实体（`&amp` 后接非字母数字）回写时补分号，每处源长度 +1；
      - CDATA/PI 浏览器按 bogus comment 处理（不渲染），故整体剥除。
    """

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.out = []
        self._stack = []
        self._skip_depth = None

    def _hidden(self, tag):
        return tag in HIDE_TAGS or tag in SKIP_TAGS

    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self._stack.append(tag)
        if self._skip_depth is not None:
            return
        if self._hidden(tag):
            if tag not in VOID:
                self._skip_depth = len(self._stack)
        else:
            self.out.append(self.get_starttag_text())

    def handle_startendtag(self, tag, attrs):
        if self._skip_depth is None and not self._hidden(tag):
            self.out.append(self.get_starttag_text())

    def handle_endtag(self, tag):
        if tag in self._stack:
            while self._stack and self._stack[-1] != tag:
                self._stack.pop()
            self._stack.pop()
        if self._skip_depth is not None:
            if len(self._stack) < self._skip_depth:
                self._skip_depth = None
        else:
            self.out.append(f"</{tag}>")

    def handle_data(self, data):
        if self._skip_depth is None:
            self.out.append(data)

    def handle_entityref(self, name):
        if self._skip_depth is None:
            self.out.append(f"&{name};")

    def handle_charref(self, name):
        if self._skip_depth is None:
            self.out.append(f"&#{name};")

    def handle_decl(self, decl):
        if self._skip_depth is None:
            self.out.append(f"<!{decl}>")


def strip_hidden(src):
    """剥除不渲染子树（template/svg/script/style/head/iframe/title/meta/link）与注释后的 HTML。

    供「节内容启发式」等按原始标签计数的检查使用：template 不渲染，其 table/pre/长文本
    不得计入真实节内容（否则真实渲染内容不足的子页会被误判内容无丢失 PASS）。
    与 section_text 仅在**不渲染子树轴**对齐；skip-class（figcap/lead/footer 等）与壳层
    （nav/footer/pagenav）本函数**不剥**，启发式仍计入其文本——粗粒度存在性检查，
    逐字丢失由 fidelity_check 的 section_text 比对兜底。
    a[href]/id 提取仍须用 scan_src（svg 内 a/id 照收），两者口径不同。
    """
    p = _Rendered()
    p.feed(src)
    p.close()
    return "".join(p.out)


SHELL_TAGS = {"footer", "nav"}
SHELL_CLASSES = {"pagenav"}
PRE_SKIP_TAGS = {"nav", "header", "footer"}


class Scan(HTMLParser):
    """解析器取 h2 边界/id/标题、全部元素 id、a[href] 与 iframe[src]。

    单双引号、无引号、属性顺序、字符实体均覆盖；注释内不计。
    两类子树语义**不同**，不可混用一个集合：
      - HIDE_TAGS（template）**不渲染**：h2/a/id/文本全不计。
      - SKIP_TAGS（含 svg）**渲染**：a[href] 与元素 id 照收（svg 内 <a> 是真实链接、
        svg 内 id 可被浏览器 #frag 定位），但不计章节 h2，且 h2 标题文本不吸收其内文本
        （svg <title>/<desc> 是无障碍描述、script/style 非可见正文）。
    未闭合 h2 按下一 h2 起点或文件尾强制闭合收录并计 unclosed，不静默丢弃整节。
    h2 闭合与开启同受 _skip_depth 守卫：svg 内畸形嵌套 h2 的 </h2> 不得提前闭合外层真实 h2
    （否则外层标题尾部文本静默丢失且不报 unclosed）。
    """

    def __init__(self, src):
        super().__init__(convert_charrefs=True)
        self.src = src
        self._lines = [0]
        for i, ch in enumerate(src):
            if ch == "\n":
                self._lines.append(i + 1)
        self.h2 = []
        self.hrefs = []
        self.iframes = []
        self.ids = set()
        self.unclosed = 0
        self._open_h2 = None
        self._stack = []
        self._hide_depth = None
        self._skip_depth = None

    def _off(self):
        line, col = self.getpos()
        return self._lines[line - 1] + col

    def handle_starttag(self, tag, attrs):
        off = self._off()
        a = dict(attrs)
        if tag not in VOID:
            self._stack.append(tag)
            if self._hide_depth is None and tag in HIDE_TAGS:
                self._hide_depth = len(self._stack)
            if self._skip_depth is None and tag in SKIP_TAGS:
                self._skip_depth = len(self._stack)
        if self._hide_depth is not None:
            return
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "h2" and self._skip_depth is None:
            if self._open_h2 is not None:
                self._open_h2[1] = off
                self.h2.append(self._open_h2)
                self.unclosed += 1
            self._open_h2 = [off, None, a.get("id"), []]
        if tag == "a" and a.get("href"):
            self.hrefs.append(a["href"])
        if tag == "iframe" and a.get("src"):
            self.iframes.append(a["src"])

    def handle_endtag(self, tag):
        off = self._off()
        if tag in self._stack:
            while self._stack and self._stack[-1] != tag:
                self._stack.pop()
            self._stack.pop()
        if self._hide_depth is not None and len(self._stack) < self._hide_depth:
            self._hide_depth = None
        if self._skip_depth is not None and len(self._stack) < self._skip_depth:
            self._skip_depth = None
        if self._hide_depth is not None:
            return
        if tag == "h2" and self._open_h2 is not None and self._skip_depth is None:
            gt = self.src.find(">", off)
            self._open_h2[1] = gt + 1 if gt >= 0 else len(self.src)
            self.h2.append(self._open_h2)
            self._open_h2 = None

    def handle_data(self, data):
        if (
            self._open_h2 is not None
            and self._hide_depth is None
            and self._skip_depth is None
        ):
            self._open_h2[3].append(data)

    def close(self):
        super().close()
        if self._open_h2 is not None:
            self._open_h2[1] = len(self.src)
            self.h2.append(self._open_h2)
            self._open_h2 = None
            self.unclosed += 1


def scan_src(src):
    p = Scan(src)
    p.feed(src)
    p.close()
    p.h2.sort(key=lambda x: x[0])
    return src, p


def scan(path):
    return scan_src(open(path, encoding="utf-8").read())


def hrefs(path):
    return Counter(scan(path)[1].hrefs)


def snn_ids(src):
    """本页 h2 的 sNN id（文档序）；解析器口径，注释/template 内不计，svg 内不计章节 h2。"""
    return [
        sid for _a, _b, sid, _p in scan_src(src)[1].h2 if sid and SID_RE.fullmatch(sid)
    ]


def all_section_ids(src):
    """本页**全部** h2 的 id（文档序，不限 sNN）；章节覆盖必检用，非 sNN 节同样须登记或给 N/A。"""
    return [sid for _a, _b, sid, _p in scan_src(src)[1].h2 if sid]


def link_path(h):
    """href/src → 目标页文件路径：剥 fragment 后 unquote，再剥 query（覆盖 `%3F` 编码 query）。

    先 unquote 再剥 query 是口径关键：`a.html%3Fx=1` 解码后才暴露 query 分隔符，
    反过来先剥 query 会让编码 query 整条逃过 .html 判定。
    返回路径**保留原始大小写**：查存在性须按真实文件名，大小写不敏感只用于后缀判定。
    """
    return unquote(h.split("#", 1)[0]).split("?", 1)[0]


def anchor_links(src):
    """跨页锚点 [(目标页, fragment)]；解析器口径，单/双/无引号与实体均覆盖，注释内不计。

    目标页判定走 link_path + 大小写不敏感后缀（与 html_targets/hrefs_family 同口径）：
    `a.html?x=1#s01`、`a.html%3Fx=1#s01`、`a.HTML#s01` 都是真实跨页深链，
    漏判会让断链整条静默跳过（anchors_total 都不计）。
    返回值保留原始 tgt（剥 fragment 与字面 query），调用方 unquote 一次，不双重解码。
    """
    out = []
    for h in scan_src(src)[1].hrefs:
        tgt, sep, frag = h.partition("#")
        tgt = tgt.split("?", 1)[0]
        if sep and frag and link_path(tgt).lower().endswith(".html"):
            out.append((tgt, frag))
    return out


def html_targets(src):
    """a[href] 中指向 .html 的目标页（剥 fragment 与 query）；解析器口径，注释内不计。

    后缀判定同 anchor_links（link_path + lower）：编码 query 与大写后缀均须收录，
    否则 index 收录/断链检查整条漏检。返回值同样保留原始大小写与编码。
    """
    out = []
    for h in scan_src(src)[1].hrefs:
        t = h.split("#", 1)[0].split("?", 1)[0]
        if link_path(h).lower().endswith(".html"):
            out.append(t)
    return out


def iframe_srcs(src):
    """全部 iframe[src]；解析器口径，单/双/无引号均覆盖，注释与 template 内不计。"""
    return scan_src(src)[1].iframes


class _ClassLinks(HTMLParser):
    """取指定 class 子树内的 a[href]；class 按令牌匹配（多 class 共存也识别）。"""

    def __init__(self, want):
        super().__init__(convert_charrefs=True)
        self.want = want
        self.out = []
        self.found = False
        self._stack = []
        self._depth = None

    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            return
        self._stack.append(tag)
        a = dict(attrs)
        if self._depth is None:
            if self.want in (a.get("class") or "").split():
                self.found = True
                self._depth = len(self._stack)
                if tag == "a" and a.get("href"):
                    self.out.append(a["href"])
        elif tag == "a" and a.get("href"):
            self.out.append(a["href"])

    def handle_endtag(self, tag):
        if tag in self._stack:
            while self._stack and self._stack[-1] != tag:
                self._stack.pop()
            self._stack.pop()
        if self._depth is not None and len(self._stack) < self._depth:
            self._depth = None


def class_hrefs(src, cls):
    """指定 class 子树内的 a[href]；该 class 不存在时返回 None（区别于存在但无链接的 []）。"""
    p = _ClassLinks(cls)
    p.feed(src)
    p.close()
    return p.out if p.found else None


def norm_title(x):
    return re.sub(r"\s+", " ", x).strip()


def section_blocks(path):
    """返回 [(标题, 节 HTML)]；节延伸到下一个 h2（末节到文件尾）。

    不在壳层起点截断：截断会让「壳层边界之后到下一 h2 之间」的正文落入任何比对块之外，
    两侧同结构时删除该段仍判 IDENTICAL（静默丢失）。壳层文本改由 section_text 跳过。
    """
    src, p = scan(path)
    out = []
    for i, (start, _end, _sid, parts) in enumerate(p.h2):
        stop = p.h2[i + 1][0] if i + 1 < len(p.h2) else len(src)
        out.append((norm_title("".join(parts)), src[start:stop]))
    return out


def section_text(html, skip_classes):
    """节正文纯文本：跳过壳层子树（nav/footer/pagenav）与 skip-classes，但保留壳层之后的正文。"""
    return block_text(html, skip_classes | SHELL_CLASSES, SHELL_TAGS)


def pre_section_html(path):
    """首个 h2 之前的 HTML；无 h2 时返回空串（由零节守卫处理）。"""
    src, p = scan(path)
    return src[: p.h2[0][0]] if p.h2 else ""


def page_titles(path):
    """id → 标题；重复 id 取**首个**（浏览器 #frag 解析到首个同 id 元素），并另列 INFO。"""
    out = {}
    for _s, _e, sid, parts in scan(path)[1].h2:
        if sid:
            out.setdefault(sid, norm_title("".join(parts)))
    return out


def hrefs_family(paths, norm_paths, titles):
    """家族内锚点按**目标页**节标题归一：子页 id 重编号后 旧#s05 == 新 子页.html#s01。

    titles/norm_paths 均以 resolve() 后绝对路径为键，旧页与家族页同名时不串表。
    """
    c = Counter()
    for p in paths:
        here = str(Path(p).resolve())
        for h in scan(p)[1].hrefs:
            if "#" in h:
                tgt, frag = h.split("#", 1)
                frag = unquote(frag)
                if tgt:
                    tp = str((Path(p).parent / link_path(tgt)).resolve())
                else:
                    tp = here
                if not tgt or tp in norm_paths:
                    h = "#T:" + titles.get(tp, {}).get(frag, frag)
            c[h] += 1
    return c


def print_diff(a, b):
    import difflib

    aw, bw = a.split(" "), b.split(" ")
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, aw, bw).get_opcodes():
        if op != "equal":
            print(f"  [{op}] OLD: {' '.join(aw[i1:i2])[:300]!r}")
            print(f"        NEW: {' '.join(bw[j1:j2])[:300]!r}")


def family_diff(old, news, skip_classes, stub_marker):
    """按标题+正文多重集消费候选：一个新节只能抵扣一个旧节，份数不守恒判 MISSING。"""
    old_secs = section_blocks(old)
    new_secs = [(p, t, h) for p in news for t, h in section_blocks(p)]
    print(
        f"FAMILY  old={old} 家族页={len(news)} 旧节={len(old_secs)} 新节={len(new_secs)}"
    )
    if not old_secs or not new_secs:
        print(
            f"  [FAIL 零节] 旧节={len(old_secs)} 新节={len(new_secs)}"
            "（未识别到 h2，不得空扫描判过；核页面结构或人工裁决）"
        )
        return 1, 0
    bad = infos = 0
    by_title = {}
    for p, t, h in new_secs:
        by_title.setdefault(t, []).append([p, section_text(h, skip_classes), False])
    for title, html in old_secs:
        a = section_text(html, skip_classes)
        cands = [c for c in by_title.get(title, []) if not c[2]]
        if not cands:
            bad += 1
            print(
                f"  [MISSING] {title!r}"
                "（家族内无未被匹配的同名 h2；标题须保留、份数须守恒，id 可重编号）"
            )
            continue
        pick = next((c for c in cands if c[1] == a), None)
        if pick is None:
            full = [c for c in cands if stub_marker not in c[1]]
            if not full:
                infos += 1
                print(
                    f"  [INFO 全候选含 stub 标记] {title!r}"
                    f"（{len(cands)} 块均含 {stub_marker!r}，取最长者比对，须人工裁决）"
                )
                full = cands
            pick = max(full, key=lambda c: len(c[1]))
        pick[2] = True
        b = pick[1]
        if a == b:
            print(f"  [IDENTICAL] {title!r} ({len(a)} chars) <- {pick[0]}")
        else:
            bad += 1
            print(f"  [DIFF] {title!r} old={len(a)} new={len(b)} <- {pick[0]}")
            print_diff(a, b)
    old_titles = {t for t, _ in old_secs}
    for title, cands in by_title.items():
        for c in cands:
            if c[2]:
                continue
            if title not in old_titles:
                infos += 1
                print(f"  [INFO 新增节] {c[0]} {title!r}（人工裁决是否属规格允许）")
            elif c[0] != news[0] or stub_marker not in c[1]:
                infos += 1
                print(
                    f"  [INFO 未匹配候选节] {c[0]} {title!r}"
                    "（同标题多余全文块，人工裁决是否属规格允许）"
                )
    pre_old = block_text(pre_section_html(old), skip_classes, PRE_SKIP_TAGS)
    pre_new = block_text(pre_section_html(news[0]), skip_classes, PRE_SKIP_TAGS)
    if pre_old != pre_new:
        infos += 1
        print(
            f"  [INFO 节前内容] 旧页 vs 母页首节前正文不一致"
            f" old={len(pre_old)} new={len(pre_new)}（人工裁决）"
        )
        print_diff(pre_old, pre_new)
    print(f"节级 DIFF/MISSING: {bad}")
    return bad, infos


def main():
    ap = argparse.ArgumentParser(
        description="verbatim 保真比对（文本 + 可选 href 多重集）"
    )
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--skip-classes", default=DEFAULT_SKIP_CLASSES)
    ap.add_argument("--href-multiset", action="store_true")
    ap.add_argument(
        "--family",
        nargs="+",
        default=None,
        help="拆分子页（可多个）；给出时 new 为母页，按 h2 标题逐节比对旧整页与家族并集",
    )
    ap.add_argument(
        "--stub-marker",
        default="完整内容见",
        help="母页 stub 标记；同名节优先选不含该标记的全文块（家族模式）",
    )
    args = ap.parse_args()
    skip_classes = set(args.skip_classes.split(","))
    diff = False
    infos = 0
    news = [args.new] + args.family if args.family else None
    if args.family:
        pages = [args.old] + news
        titles = {str(Path(p).resolve()): page_titles(p) for p in pages}
        for p in pages:
            sp = scan(p)[1]
            tt = [t for t, _ in section_blocks(p)]
            dup = sorted({t for t, n in Counter(tt).items() if n > 1})
            if dup:
                infos += 1
                print(
                    f"  [INFO 重复节标题] {p}: {dup}"
                    "（按标题归一无法区分指向哪一节，深链须人工裁决）"
                )
            ids = [sid for _s, _e, sid, _q in sp.h2 if sid]
            dup_id = sorted({i for i, n in Counter(ids).items() if n > 1})
            if dup_id:
                infos += 1
                print(
                    f"  [INFO 重复节 id] {p}: {dup_id}"
                    "（浏览器解析到首个同 id 元素，归一取首个，深链须人工裁决）"
                )
            if sp.unclosed:
                infos += 1
                print(
                    f"  [INFO 未闭合 h2] {p}: {sp.unclosed} 处"
                    "（已按下一 h2 起点/文件尾强制闭合收录，须修 HTML）"
                )
        bad, n = family_diff(args.old, news, skip_classes, args.stub_marker)
        infos += n
        diff = bad > 0
    else:
        a, b = text(args.old, skip_classes), text(args.new, skip_classes)
        if not a:
            diff = True
            print(f"DIFF  {args.old} 旧页纯文本为空（基线无效，不得判 IDENTICAL）")
        elif a == b:
            print(f"IDENTICAL  {args.old}  ({len(a)} chars)")
        else:
            diff = True
            print(f"DIFF  {args.old}  old={len(a)} new={len(b)}")
            print_diff(a, b)
    if args.href_multiset:
        if args.family:
            ca = hrefs_family([args.old], set(titles), titles)
            cb = hrefs_family(news, set(titles), titles)
            lost, extra = ca - cb, cb - ca
            if not lost:
                print(f"HREF IDENTICAL  (家族并集，旧链接 {sum(ca.values())} 条无丢失)")
            else:
                diff = True
                print(f"HREF DIFF  old={sum(ca.values())} 家族={sum(cb.values())}")
                for h, n in sorted(lost.items()):
                    print(f"  [lost x{n}] {h}")
            for h, n in sorted(extra.items()):
                infos += 1
                print(f"  [INFO 新增 x{n}] {h}（家族导航/深链属预期差异，人工裁决）")
        else:
            ca, cb = hrefs(args.old), hrefs(args.new)
            lost, extra = ca - cb, cb - ca
            if not lost and not extra:
                print(f"HREF IDENTICAL  ({sum(ca.values())} links)")
            else:
                diff = True
                print(f"HREF DIFF  old={sum(ca.values())} new={sum(cb.values())}")
                for h, n in sorted(lost.items()):
                    print(f"  [lost x{n}] {h}")
                for h, n in sorted(extra.items()):
                    print(f"  [extra x{n}] {h}")
    if infos:
        print(
            f"待人工裁决 INFO: {infos}"
            "（exit 0 只证明机械检查通过，INFO 项须逐条裁决，见 references/task-flow.md §7）"
        )
    return 1 if diff else 0


if __name__ == "__main__":
    sys.exit(main())
