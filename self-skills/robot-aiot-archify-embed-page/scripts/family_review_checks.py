#!/usr/bin/env python3
"""拆分家族提交前独立复核（只读）：锚点/内容无丢失/doclist/图号/规则合规/深链/标签平衡。

对应 references/rebuild-mode.md §9 复核票与 split-mode.md §6 结构校验。
通用项（ids==chips/规则合规/深链/标签平衡）恒跑；期望值项（锚点序列/内容分布/doclist 计数/图号映射）
须 --expect expect.json，无则显式报 SKIP。
必检 SKIP 不得判总 PASS：缺 --expect、--expect 读取/解析失败、--expect 不完整（任一页缺 ids、
任一子页缺 content_sections、任一页缺 fig/artifact/doclist_count 且未给 na 理由）、章节覆盖遗漏
（本页 h2 未登记进 content_sections/stub_sections 也未给 na 理由）、expect 字段类型非法、
na 不是字典（含 []/false/0/"" 等假值）、na 键不是检查名或本页节 id、缺 <body> 边界、
缺锚点导航且无期望 ids、缺 _inbound 且未声明 --no-inbound，均记 required SKIP 并 exit 1
（--no-inbound 是显式 N/A 声明，须有依据：新建家族无既有入链页）。
类型非法的 expect 字段校验后即删除（消毒），下游按「缺期望值」处理，不得拿非法值继续 set()/循环。
空 {} 或不完整 expect 不得靠 --no-inbound 蒙混 exit 0。
本脚本只证明结构与启发式检查，不替代 fidelity_check.py 的逐字保真比对。
secret 检测用通用正则（任何非脱敏占位的 sk- 令牌即 FAIL），不携带任何真实 key 前缀；
令牌边界用 ASCII 字母数字 lookbehind 而非 `\\b`——`\\b` 在令牌紧贴中文时不成立（`文档sk-…`
两侧都是 Unicode 词字符），会同时造成漏检与脱敏失效；前置为 ASCII 字母/数字时不视为独立令牌。
扫描行只给命中数量与行号，且 **log() 出口统一脱敏**——清单逐字输出、深链 href、N/A 理由等
任何含令牌原文的行都替换为 [REDACTED]，stdout 与 --out 报告均不得出现令牌原文。
节/锚点/id/href/iframe 提取直接复用 fidelity_check 解析器（scan_src/snn_ids/all_section_ids/
anchor_links/iframe_srcs/class_hrefs，同目录 sibling import），口径真正一致：
属性顺序、单/双/无引号、字符实体均覆盖；注释、script、template 内的 h2 与 id 不计，
svg **渲染**——其 a[href] 与元素 id 照收，但不计章节 h2（svg <title> 非可见正文）。
避免「整节被注释掉仍判内容无丢失 PASS」「data-id/注释里的 id 冒充锚点存在」「注释内 href
假断链」「单引号 href/iframe 漏检」四类静默漏检/误报。
结构检查（导航 chips/入链/doclist/figcap/iframe/深链/标签平衡）用剥注释后的 markup()；
**节内容启发式（sections() 内部）与全页 table/pre 分布（rendered()）**再剥 template/svg
等不渲染子树——template 内 h2 不计章节后不再充当节边界，其 table/pre/长文本会并入前一真实节，
使真实渲染内容不足的子页误判内容无丢失 PASS（与 fidelity_check.section_text 口径分裂）。
secret/远程字体/裸 assets 扫描仍用原始全文，不得因剥注释而漏检。
章节覆盖必检认**全部** h2 id（不限 sNN）：非 sNN 节同样须登记进 content/stub_sections 或给 na 理由。
标签平衡含 h2（未闭合 h2 兜底），节块延伸到下一个 h2（不在壳层起点截断）。

用法:
  python3 family_review_checks.py <root> --pages 母页.html 子页1.html 子页2.html
      [--expect expect.json] [--out review_output.txt] [--stub-marker 完整内容见]
--pages 第一页为母页。expect.json:
  {
    "母页.html": {"ids": ["s01",...], "doclist_count": 19, "fig": "图 X-0",
                  "artifact": "archify-....html", "stub_sections": ["s02",...],
                  "na": {"s01": "母页保留全文非 stub"}},
    "子页1.html": {"ids": [...], "doclist_count": 7, "fig": "图 X-1",
                  "artifact": "...", "content_sections": ["s02",...],
                  "na": {"artifact": "本子页无 iframe 产物"}},
    "_inbound": {"page": "下一章.html", "family_prefix": "ch19"}
  }
na 是显式 N/A 声明：键为检查名（fig/artifact/doclist_count）或本页节 id，值为非空理由字符串。
缺期望值又缺 na 理由 = 必检未满足（REQUIRED-SKIP，exit 1），不得静默当作 N/A。
章节覆盖：子页每个 h2 须登记进 content_sections，母页每个 h2 须登记进 stub_sections，否则给 na 理由。
_inbound 可选：page/family_prefix 须为非空字符串且 page 是 root 下可读文件（空串/目录/缺文件记 REQUIRED-SKIP，
不崩溃也不退化为全页匹配）；入链页对家族的全部深链必须存在且 id 在位，无入链报 FAIL。
stub 判定：table/pre=0 且段落>=1 且「stub-marker + 深链」在位；子页内容节：table/pre/card>0 且文本>200 且无 stub 标记。
doclist 并集：母页清单 == 子页清单按 --pages 顺序拼接（原始 + 实体解码双口径）；
仅当全部页都参与计数必检（doclist_count 有效）时才跑，任一页 na/缺期望值则记 N/A 并列出未参与页，
缺期望值的页仍单独记 REQUIRED-SKIP，不得因并集 N/A 吞掉漏检。
任何 FAIL → exit 1。证据落盘 --out（默认 <root>/family_review_output.txt）。
index.html 自身 assets/style.css 是 assets 禁令唯一例外（split-mode §5），报 FAIL 时按存量裁决，不阻塞新页提交。仅 stdlib。
"""

import argparse
import html as H
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

from fidelity_check import (
    all_section_ids,
    anchor_links,
    class_hrefs,
    iframe_srcs,
    scan_src,
    snn_ids,
    strip_hidden,
)

SECRET_RE = re.compile(r"(?<![A-Za-z0-9])sk-(?!xxx\b)[A-Za-z0-9]{8,}")
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
OUT = []


def log(s=""):
    """统一出口脱敏：任何含令牌原文的行（清单/深链/N-A 理由）都不得写进 stdout 或 --out。"""
    s = SECRET_RE.sub("[REDACTED]", s)
    OUT.append(s)
    print(s)


def parsed(s):
    return scan_src(s)[1]


def section_ids(s):
    """本页 h2 的 sNN id（文档序）；委托 fidelity_check.snn_ids，口径一致。"""
    return snn_ids(s)


def sections(s):
    """id → **渲染内容**节 HTML（全部有 id 的 h2，不限 sNN）；节延伸到下一个 h2。

    内部先 strip_hidden 剥掉 template/svg 等不渲染子树，调用方无须自觉传渲染后 HTML：
    节块按偏移切片，原始全文切片会把节内注释里的 table/pre/marker 一并计入，造成
    「真实节内部被注释仍判内容 PASS」与 marker 假阳性；只剥注释不剥 template 则会把
    template 内 table/长文本并入前一真实节（template 内 h2 不计章节后不再充当边界），
    使真实渲染内容不足的子页误判内容无丢失 PASS，且与 fidelity_check.section_text 口径分裂。
    """
    s = strip_hidden(s)
    src, p = scan_src(s)
    out = {}
    for i, (start, _end, sid, _parts) in enumerate(p.h2):
        if not sid:
            continue
        stop = p.h2[i + 1][0] if i + 1 < len(p.h2) else len(src)
        out.setdefault(sid, src[start:stop])
    return out


def strip_tags(x):
    return re.sub(r"<[^>]+>", "", x)


def has_id(src, sid):
    """id 存在性：取解析器收集的真实元素 id 集合。

    不用正则搜原始 src——`\\bid` 会命中 data-id/aria-id，且注释与 JS 字符串里的
    id="sNN" 同样命中，断锚会被误判 PASS。
    """
    return sid in parsed(src).ids


def main():
    ap = argparse.ArgumentParser(description="拆分家族提交前独立复核（只读）")
    ap.add_argument("root")
    ap.add_argument("--pages", nargs="+", required=True, help="第一页为母页")
    ap.add_argument("--expect", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--stub-marker", default="完整内容见")
    ap.add_argument(
        "--no-inbound",
        action="store_true",
        help="显式声明入链检查 N/A（新建家族无既有入链页），否则缺 _inbound 按必检 SKIP 处理",
    )
    args = ap.parse_args()
    required_skips = []
    root = Path(args.root).resolve()
    pages = args.pages
    parent = pages[0]
    missing = [f for f in pages if not (root / f).is_file()]
    if missing:
        print(f"页面文件不存在: {missing}")
        return 2
    expect = None
    if args.expect:
        try:
            expect = json.loads(Path(args.expect).read_text(encoding="utf-8"))
        except (OSError, ValueError) as ex:
            required_skips.append(f"--expect 读取/解析失败: {type(ex).__name__}: {ex}")
            expect = None
    if expect is not None and not isinstance(expect, dict):
        required_skips.append("--expect 顶层须为 JSON 对象（页名 → 期望值）")
        expect = None
    if expect is not None:
        for f in pages:
            if not isinstance(expect.get(f), dict):
                required_skips.append(f"{f}: --expect 该页条目须为 JSON 对象")
                expect[f] = {}
    if expect is None:
        required_skips.append(
            "期望值项（锚点序列/内容分布/doclist 计数/图号映射）缺 --expect"
        )
    else:
        for f in pages:
            if not (expect.get(f) or {}).get("ids"):
                required_skips.append(f"{f}: --expect 缺 ids（锚点序列必检）")
        for f in pages[1:]:
            if not (expect.get(f) or {}).get("content_sections"):
                required_skips.append(
                    f"{f}: --expect 缺 content_sections（子页内容无丢失必检）"
                )
    cache = {}

    def read(name):
        if name not in cache:
            p = root / name
            cache[name] = p.read_text(encoding="utf-8") if p.is_file() else ""
        return cache[name]

    def markup(name):
        """结构检查用：剥 HTML 注释（注释不渲染，不得当成真实节/清单/导航/标签）。

        secret / 远程字体 / 裸 assets 扫描仍用 read() 原始全文，不得因剥注释而漏检。
        """
        return COMMENT_RE.sub("", read(name))

    def rendered(name):
        """全页 table/pre 分布用：剥注释后再剥 template/svg 等不渲染子树。

        须与 sections() 内部口径一致，否则「全页含 template、分节不含」会重新出现口径分裂。
        分节只统计首 h2 起的节块，节前内容天然不计入分节（该分布行仅 log，无 PASS/FAIL 判定）。
        结构/清单/导航/标签平衡仍用 markup()，secret 仍用 read()。
        """
        return strip_hidden(markup(name))

    for f in pages:
        read(f)
    if (root / "index.html").exists():
        read("index.html")
    inb = (expect or {}).get("_inbound")
    if inb is not None:
        why = None
        if not (
            isinstance(inb, dict)
            and isinstance(inb.get("page"), str)
            and inb["page"].strip()
            and isinstance(inb.get("family_prefix"), str)
            and inb["family_prefix"].strip()
        ):
            why = "须为含非空 page/family_prefix 字符串的 JSON 对象"
        elif not (root / inb["page"]).is_file():
            why = f"page 不是可读文件: {inb['page']!r}"
        if why:
            required_skips.append(f"--expect._inbound {why}")
            inb = None
    if inb:
        read(inb["page"])

    na = {}
    if expect is not None:
        for f in pages:
            e = expect[f]
            for k in ("ids", "content_sections", "stub_sections"):
                if k in e and not (
                    isinstance(e[k], list) and all(isinstance(x, str) for x in e[k])
                ):
                    required_skips.append(f"{f}: expect.{k} 须为字符串列表")
                    del e[k]
            for k in ("fig", "artifact"):
                if k in e and not (isinstance(e[k], str) and e[k].strip()):
                    required_skips.append(f"{f}: expect.{k} 须为非空字符串")
                    del e[k]
            if "doclist_count" in e and (
                isinstance(e["doclist_count"], bool)
                or not isinstance(e["doclist_count"], int)
            ):
                required_skips.append(f"{f}: expect.doclist_count 须为整数")
                del e["doclist_count"]
            page_na = e.get("na")
            if page_na is None:
                page_na = {}
            elif not isinstance(page_na, dict):
                required_skips.append(
                    f"{f}: expect.na 须为 {{检查名或节id: 理由}} 字典"
                )
                page_na = {}
            ids = all_section_ids(markup(f))
            allowed = {"fig", "artifact", "doclist_count"} | set(ids)
            good_na = {}
            for k, v in page_na.items():
                if k not in allowed:
                    required_skips.append(
                        f"{f}: na 键 {k!r} 不是检查名（fig/artifact/doclist_count）或本页节 id"
                    )
                elif not isinstance(v, str) or not v.strip():
                    required_skips.append(f"{f}: na[{k!r}] 缺非空 N/A 理由")
                else:
                    good_na[k] = v.strip()
            na[f] = good_na
            key = "stub_sections" if f == parent else "content_sections"
            covered = set(e.get(key) or []) | set(good_na)
            for sid in ids:
                if sid not in covered:
                    required_skips.append(
                        f"{f}: 节 {sid} 未登记进 {key} 也未给 na 理由（章节覆盖必检未满足）"
                    )

    def expect_or_na(f, key):
        e = (expect or {}).get(f) or {}
        if key in e:
            v = e[key]
            valid = (
                isinstance(v, int) and not isinstance(v, bool)
                if key == "doclist_count"
                else isinstance(v, str) and bool(v.strip())
            )
            return (v, "ok") if valid else (None, "missing")
        if key in na.get(f, {}):
            return na[f][key], "na"
        return None, "missing"

    log("=== 1 锚点完整性 ===")
    for f in pages:
        ids = section_ids(read(f))
        nav_links = class_hrefs(markup(f), "anchor-chips")
        nav = nav_links is not None
        chips = [h[1:] for h in (nav_links or []) if re.fullmatch(r"#s\d+", h)]
        want = (expect or {}).get(f, {}).get("ids")
        if want is not None:
            ok = ids == want and chips == want
            log(
                f"{f}: h2={ids} chips={chips} 期望={want} -> {'PASS' if ok else 'FAIL'}"
            )
        elif nav:
            ok = ids == chips
            log(
                f"{f}: h2={ids} chips={chips} (ids==chips) -> {'PASS' if ok else 'FAIL'}"
            )
        else:
            required_skips.append(f"{f}: 无 anchor-chips 导航且未给期望 ids")
            log(
                f"{f}: h2={ids} chips={chips} -> SKIP（无导航且无期望 ids，必检未满足）"
            )
    if inb:
        pf, prefix = inb["page"], inb["family_prefix"]
        links = [
            (t, a)
            for t, a in anchor_links(markup(pf))
            if t.startswith(prefix) and re.fullmatch(r"s\d+", a)
        ]
        for tgt, anc in links:
            tgt = unquote(tgt)
            ok = (root / tgt).exists() and has_id(read(tgt), anc)
            log(f"{pf} -> {tgt}#{anc}: {'PASS' if ok else 'FAIL'}")
        if not links:
            log(f"{pf} 无 {prefix}*#sNN 入链 FAIL")
    elif args.no_inbound:
        log("入链深链检查 N/A（--no-inbound 显式声明：新建家族无既有入链页）")
    else:
        required_skips.append(
            "入链深链检查（--expect._inbound 未给且未声明 --no-inbound）"
        )
        log("入链深链检查 SKIP（--expect._inbound 未给，必检未满足）")

    log("\n=== 2 内容无丢失 ===")
    if expect is not None:
        sec = {f: sections(markup(f)) for f in pages}
        for f in pages[1:]:
            for sid in expect.get(f, {}).get("content_sections", []):
                b = sec[f].get(sid)
                if b is None:
                    log(f"{f} {sid}: 节缺失 FAIL")
                    continue
                nt, np = len(re.findall(r"<table\b", b)), len(re.findall(r"<pre\b", b))
                nc = len(re.findall(r'class="[^"]*\bcard\b', b))
                txt = len(strip_tags(b).strip())
                ok = (nt + np + nc) > 0 and txt > 200 and args.stub_marker not in b
                log(
                    f"{f} {sid}: table={nt} pre={np} card={nc} 文本长={txt} -> {'PASS' if ok else 'FAIL'}"
                )
        for sid in expect.get(parent, {}).get("stub_sections", []):
            b = sec[parent].get(sid)
            if b is None:
                log(f"{parent} {sid}: 节缺失 FAIL")
                continue
            nt, np = len(re.findall(r"<table\b", b)), len(re.findall(r"<pre\b", b))
            prose = len(re.findall(r"<p\b", b))
            deep = re.findall(
                re.escape(args.stub_marker)
                + r"""\s*<a\s+href=["']?([^"'\s>]+\.html#[^"'\s>]+)["']?""",
                b,
            )
            deep_ok = all(
                (root / unquote(d.split("#")[0])).exists()
                and has_id(read(unquote(d.split("#")[0])), d.split("#")[1])
                for d in deep
            )
            ok = nt == 0 and np == 0 and prose >= 1 and len(deep) >= 1 and deep_ok
            log(
                f"{parent} {sid}: table={nt} pre={np} 段落={prose} 深链={deep} -> {'PASS' if ok else 'FAIL'}"
            )
        for f in pages:
            for sid, reason in na.get(f, {}).items():
                if sid in sec[f]:
                    log(f"{f} {sid}: 节检查 N/A（{reason}）")
        log("table/pre 分布（分节仅统计首 h2 起节块，节前内容不计）:")
        for f in pages:
            per = {
                sid: (len(re.findall(r"<table\b", b)), len(re.findall(r"<pre\b", b)))
                for sid, b in sec[f].items()
            }
            tot_t = len(re.findall(r"<table\b", rendered(f)))
            tot_p = len(re.findall(r"<pre\b", rendered(f)))
            log(f"  {f}: 全页 table={tot_t} pre={tot_p} | 分节(table,pre)={per}")
    else:
        log("SKIP（--expect 未给或为空）")

    log("\n=== 3 文档清单 ===")

    def doclist(f):
        m = re.search(r'<ul class="doclist">(.*?)</ul>', markup(f), re.S)
        return (
            [x.strip() for x in re.findall(r"<li>(.*?)</li>", m.group(1), re.S)]
            if m
            else []
        )

    if expect is not None:
        dl = {f: doclist(f) for f in pages}
        active = []
        for f in pages:
            want_n, st = expect_or_na(f, "doclist_count")
            if st == "ok":
                active.append(f)
                log(
                    f"{f} doclist={len(dl[f])} 项 (期望{want_n}) -> {'PASS' if len(dl[f]) == want_n else 'FAIL'}"
                )
            elif st == "na":
                log(f"{f} doclist 计数 N/A（{want_n}）")
            else:
                required_skips.append(
                    f"{f}: --expect 缺有效 doclist_count 且未给 na 理由（文档清单必检）"
                )
                log(f"{f} doclist 计数 REQUIRED-SKIP（缺期望值且无 N/A 理由）")
        if len(active) == len(pages):
            concat = [x for f in pages[1:] for x in dl[f]]
            same_raw = dl[parent] == concat
            same_unesc = [H.unescape(x) for x in dl[parent]] == [
                H.unescape(x) for x in concat
            ]
            log(
                f"{len(dl[parent])} == {len(concat)} 逐字(原始): {same_raw} | 逐字(实体解码后): {same_unesc} -> {'PASS' if same_raw else 'FAIL'}"
            )
            if not same_raw:
                for i, (a, b) in enumerate(zip(dl[parent], concat)):
                    if a != b:
                        log(f"  差异#{i}: 母页={a!r} vs 子页={b!r}")
                log(f"  长度: {len(dl[parent])} vs {len(concat)}")
            for f in pages:
                log(f"  {f} 清单: {dl[f]}")
        else:
            log(
                "doclist 并集 N/A（未参与计数必检的页: "
                f"{[f for f in pages if f not in active]}，逐字并集不成立）"
            )
    else:
        log("SKIP（--expect 未给或为空）")

    log("\n=== 4 图号与 iframe ===")
    if expect is not None:
        for f in pages:
            fig, fig_st = expect_or_na(f, "fig")
            art, art_st = expect_or_na(f, "artifact")
            for key, st in (("fig", fig_st), ("artifact", art_st)):
                if st == "missing":
                    required_skips.append(
                        f"{f}: --expect 缺有效 {key} 且未给 na 理由（图号/iframe 产物必检）"
                    )
            if fig_st != "ok" and art_st != "ok":
                if fig_st == "na" and art_st == "na":
                    log(f"{f}: 图号/iframe N/A（fig: {fig}；artifact: {art}）")
                else:
                    log(f"{f}: 图号/iframe REQUIRED-SKIP（缺期望值且无 N/A 理由）")
                continue
            caps = re.findall(r'<p class="figcap">(.*?)</p>', markup(f), re.S)
            srcs = iframe_srcs(markup(f))
            has_fig = any(fig in c for c in caps) if fig_st == "ok" else None
            ok = True
            if fig_st == "ok":
                ok &= has_fig
            if art_st == "ok":
                ok &= srcs == [art] and (root / art).exists()
            notes = " ".join(
                f"{k} N/A（{v}）"
                for k, v, st in (("fig", fig, fig_st), ("artifact", art, art_st))
                if st == "na"
            )
            log(
                f"{f}: figcap含{fig if fig_st == 'ok' else 'N/A'}={has_fig} "
                f"iframe={srcs} 期望={art if art_st == 'ok' else 'N/A'} {notes} "
                f"-> {'PASS' if ok else 'FAIL'}"
            )
    else:
        log("SKIP（--expect 未给或为空）")

    log("\n=== 5 规则合规 ===")
    check_files = pages + (
        ["index.html"]
        if (root / "index.html").exists() and "index.html" not in pages
        else []
    )
    for f in check_files:
        s = read(f)
        a = re.findall(r'(?:href|src)="(?:\.\./)?assets/', s)
        rf = re.findall(r"fonts\.googleapis|fonts\.gstatic", s)
        kk = list(SECRET_RE.finditer(s))
        ok = not a and not rf and not kk
        loc = (
            " 行" + ",".join(str(s[: m.start()].count("\n") + 1) for m in kk[:10])
            if kk
            else ""
        )
        log(
            f"{f}: 裸assets={len(a)} 远程字体={len(rf)} 真实apiKey={len(kk)} 处{loc}"
            f" -> {'PASS' if ok else 'FAIL'}"
        )
    names = list(check_files)
    for f in pages:
        names += iframe_srcs(markup(f))
    bad = [n for n in names if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*\.html", n)]
    log(f"文件名 kebab-case: {names} 违规={bad} -> {'PASS' if not bad else 'FAIL'}")

    log("\n=== 6 深链 ===")
    allok = True
    for f in pages:
        for tgt, anc in anchor_links(markup(f)):
            if "://" in tgt:
                continue
            tgt = unquote(tgt)
            ok = (root / tgt).exists() and has_id(read(tgt), anc)
            allok &= ok
            log(f"{f} -> {tgt}#{anc}: {'PASS' if ok else 'FAIL'}")
    for f in pages:
        for nav in ["topnav", "pagenav"]:
            hrefs = [h for h in (class_hrefs(markup(f), nav) or []) if "#" not in h]
            for h in hrefs:
                if "://" in h:
                    continue
                h = unquote(h)
                ok = (root / h).exists()
                allok &= ok
                log(f"{f} {nav} -> {h}: {'PASS' if ok else 'FAIL'}")
    log(f"深链总体: {'PASS' if allok else 'FAIL'}")

    log("\n=== 8 标签平衡（body 内） ===")
    for f in pages:
        bm = re.search(r"<body.*?>(.*)</body>", markup(f), re.S)
        if not bm:
            required_skips.append(f"{f}: 缺 <body>…</body> 边界（标签平衡必检未满足）")
            log(f"{f}: 标签平衡 REQUIRED-SKIP（缺 body 边界，不得空扫描判过）")
            continue
        body = bm.group(1)
        body_ns = re.sub(r"<script\b.*?</script>", "", body, flags=re.S)
        row = []
        ok = True
        for tag in ["div", "p", "table", "pre", "code", "a", "ul", "li", "h2"]:
            o = len(re.findall(r"<" + tag + r"(?=[\s>])", body_ns))
            c = len(re.findall(r"</" + tag + r"\s*>", body_ns))
            o_raw = len(re.findall(r"<" + tag + r"(?=[\s>])", body))
            c_raw = len(re.findall(r"</" + tag + r"\s*>", body))
            ok &= o == c
            row.append(
                f"{tag}:{o}/{c}"
                + (f"(含script:{o_raw}/{c_raw})" if (o_raw, c_raw) != (o, c) else "")
            )
        log(f"{f}: {' '.join(row)} -> {'PASS' if ok else 'FAIL'}")

    fails = sum(1 for l in OUT if l.endswith("FAIL"))
    log(f"\n合计 FAIL: {fails} | 必检 SKIP: {len(required_skips)}")
    for s in required_skips:
        log(f"  [REQUIRED-SKIP] {s}")
    out_path = Path(args.out) if args.out else root / "family_review_output.txt"
    out_path.write_text("\n".join(OUT) + "\n", encoding="utf-8")
    print(f"written {out_path}")
    return 1 if (fails or required_skips) else 0


if __name__ == "__main__":
    sys.exit(main())
