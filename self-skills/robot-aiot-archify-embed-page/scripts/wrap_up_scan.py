#!/usr/bin/env python3
"""全站一致性扫描：锚点序列/外链家族并集/assets/远程字体/渲染期自动外联/sha receipt/geometry/index 收录。

口径（references/rebuild-mode.md §6、split-mode.md §6、archify-gate-fixes.md）：
  - 外链守恒用家族并集：fam_root = 页名去 -N 后缀，家族 = 根页 + 同名 -N 子页；
    旧 href 在家族并集内丢失才报（拆分场景逐页相等会误报，母页归零属正确行为）。
  - ✅ 前缀归一化后比对；URL-encoded 链接先 unquote 再查存在性（外链/锚点断链/index 断链
    三条路径同口径，`my%20page.html#s01` 指向实存 `my page.html` 不得误报断链）。
  - receipt 双目录：只认 <receipt-dir>/<slug>/*.finalize.json（取最后一份）的 artifact.sha256，
    与文件实 sha 比对；新 artifact 须另建该目录放 receipt + 字节副本（gate-fixes 口径）。
  - 基线源有效性先验：--baseline-dir 须存在且是目录；未给时须是 git 仓库且 --git-ref 能解析为提交。
    基线源无效 → 全部页 ids_match / 旧外链比对 SKIP 并显式记录，不误报为内容差异。
  - 单页不在基线（新建页）→ 该页 ids_match / 旧外链比对 SKIP 并显式记录。
  - problems 非空 → exit 1。输出 JSON 含 skips 清单（失败可见）。
  - 渲染期自动加载型外联扫描覆盖**页面 + archify-* artifact + index.html**：
    script/img/link/iframe/source/embed/video/audio/object/input/track/base 与 SVG image/use/feImage
    的 src/href/data/poster/srcset/xlink:href、iframe srcdoc 内嵌 HTML（递归）、
    meta http-equiv=refresh 的 url、<style> 块与 style 属性内 CSS url()/@import 的远程值
    （http/https/协议相对 //）均记 problem；
    **<a href> 文本链接不计**（须点击才加载），link 的纯元数据 rel（canonical/alternate 等）不计，
    HTML 注释、pre/code 内示例文本、template 子树不计（不渲染；扫代码块示例会与
    「代码块纯文本保留不动 + artifact 字节禁改」形成误报死锁）。
    远程字体项（fonts.googleapis/gstatic）保留独立计数，与本项可重叠。
    **已知边界**：JS 运行时动态请求（fetch/new Image().src/动态 import）静态扫不到，
    须受控环境流量观测兜底。
  - h2 锚点序列、锚点断链、index 收录与 archify iframe 提取均复用 fidelity_check 解析器
    （scan_src/anchor_links/html_targets/iframe_srcs/link_path，sibling import）：属性顺序、单/双/无引号、
    字符实体均覆盖，注释与 template 内 h2/id/href/iframe 不计——避免旧正则只认 `<h2 id="sNN"`
    首属性双引号导致两侧同为空而 ids_match 静默判真，也避免注释内 href 假断链、
    单引号 href/iframe 漏检。目标页 .html 判定走 link_path + 大小写不敏感后缀：
    `a.html?x=1#s01`、`a.html%3Fx=1#s01`、`a.HTML#s01` 均须参与断链判定；
    archify iframe 同样先归一再判后缀，`archify-x.html?v=1`/`#f`/`.HTML` 不得逃过目标存在性检查
    （存在性按归一后的真实路径查，实存目标不误报缺失）。
  - 必检项声明：--require-baseline（重建模式必带）把「基线源无效/不可用」与「单页基线缺失且未声明
    --new-page」两类 SKIP 升级为 problem（防 --git-prefix/--git-ref/--baseline-dir 写错导致全页静默 SKIP）；
    --new-page 只豁免该页的旧版比较，不豁免基线源有效性；
    --require-index（家族/站点交付必带）把「index.html 不存在」SKIP 升级为 problem。
    带任一必检声明时扫描到 0 个页面也记 problem（防 --pages-glob 拼错/排除全部页后空扫描判 PASS）。
    未声明的 SKIP 仍须人工判 N/A 依据，exit 0 不等于总 PASS（见 references/task-flow.md）。

用法:
  python3 wrap_up_scan.py <root> [--pages-glob '*.html'] [--git-ref HEAD] [--git-prefix '']
      [--baseline-dir DIR] [--articles-prefix '../../articles/'] [--subtitle-marker '']
      [--receipt-dir validation/archify] [--exclude NAME]... [--out wrap_up_scan.json]
      [--require-baseline] [--require-index] [--new-page NAME]...
--new-page：显式声明新建页（stem 或文件名，可重复，如拆分子页）；--require-baseline 下
  基线缺失页只有在此清单内才记 SKIP，否则记 problem。
--git-prefix：root 不是 git 仓库根时补路径前缀（如 sub/dir/）。
--subtitle-marker：promote 追加句标记（rebuild-mode §4），空则跳过该项。
--articles-prefix：内容外链前缀，空则跳过外链项。--exclude：排除页名（stem 或文件名，如非 archify- 前缀的 artifact）。
清理纪律保留的临时探针/对照 html 副本须 --exclude 或移出扫描根，否则按页面计入并误报 index 缺页。
依赖同目录 check_svg_geometry.py（自包含 import）；仅 stdlib。
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_svg_geometry import check_file
from fidelity_check import (
    VOID,
    anchor_links,
    html_targets,
    iframe_srcs,
    link_path,
    scan_src,
    snn_ids,
)

AUTOLOAD_TAG_SET = {
    "script",
    "img",
    "link",
    "iframe",
    "source",
    "embed",
    "video",
    "audio",
    "object",
    "input",
    "track",
    "base",
    "image",
    "use",
    "feimage",
}
AUTOLOAD_ATTRS = (
    "src",
    "href",
    "data",
    "poster",
    "srcset",
    "imagesrcset",
    "xlink:href",
)
REMOTE_RE = re.compile(r"^(?:https?:)?//", re.I)
CSS_URL_RE = re.compile(r"""url\(\s*['"]?((?:https?:)?//[^'")\s]+)""", re.I)
CSS_IMPORT_RE = re.compile(
    r"""@import\s+(?:url\(\s*['"]?|['"])((?:https?:)?//[^'")\s]+)""", re.I
)
LINK_META_REL = {
    "canonical",
    "alternate",
    "author",
    "license",
    "help",
    "search",
    "prev",
    "next",
    "bookmark",
}


SRCDOC_MAX_DEPTH = 4


class _Loads(HTMLParser):
    """渲染期自动外联收集器。

    用解析器而非正则扫原始 HTML：注释内的标签不计（注释不渲染，正则扫会误报）、
    属性值含 `>` 不被截断、srcdoc 属性值自动实体解码、大小写与换行天然覆盖。
    CSS 只取 <style> 块与 style 属性——**不扫 pre/code 里的 CSS 示例文本**
    （offline-env.md：代码块纯文本永不 fetch、artifact 字节禁改，扫它会形成误报死锁）。
    template 子树不渲染，跳过；svg 子树渲染，其 image/use/feImage 须计。
    link rel 豁免判据是「**纯**元数据 rel」（令牌集非空且为 LINK_META_REL 子集），
    不是「有交集」——`rel="canonical stylesheet"` 浏览器仍会 fetch 该 CSS，必须计。
    `alternate stylesheet` 例外豁免：alternate 样式表非用户选择不自动 fetch。
    srcdoc 递归超 SRCDOC_MAX_DEPTH 时**记一条 problem**（未扫全 = unknown，不得静默判过）。
    """

    def __init__(self, depth=0):
        super().__init__(convert_charrefs=True)
        self.hits = []
        self.css = []
        self.depth = depth
        self._stack = []
        self._hide = None
        self._style = None

    def _add(self, src, url):
        if REMOTE_RE.match(url):
            self.hits.append((src, url))

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag not in VOID:
            self._stack.append(tag)
            if self._hide is None and tag == "template":
                self._hide = len(self._stack)
        if self._hide is not None:
            return
        if tag == "style":
            self._style = len(self._stack)
        if a.get("style"):
            self.css.append(a["style"])
        if tag == "meta":
            if (a.get("http-equiv") or "").lower() == "refresh":
                m = re.search(r"url\s*=\s*(.+)$", a.get("content") or "", re.I)
                if m:
                    self._add("<meta refresh>", m.group(1).strip().strip("'\""))
            return
        if tag not in AUTOLOAD_TAG_SET:
            return
        if tag == "link":
            rels = set((a.get("rel") or "").lower().split())
            if rels and (rels <= LINK_META_REL or "alternate" in rels):
                return
        for k in AUTOLOAD_ATTRS:
            v = (a.get(k) or "").strip()
            if not v:
                continue
            if k in ("srcset", "imagesrcset"):
                for cand in v.split(","):
                    cand = cand.strip()
                    if cand:
                        self._add(f"<{tag} {k}>", cand.split()[0])
            else:
                self._add(f"<{tag} {k}>", v)
        if tag == "iframe" and a.get("srcdoc"):
            if self.depth < SRCDOC_MAX_DEPTH:
                self.hits.extend(autoload_remote(a["srcdoc"], self.depth + 1))
            else:
                self.hits.append(
                    (
                        "<srcdoc depth>",
                        f"嵌套超上限 {SRCDOC_MAX_DEPTH}，内层未扫，须人工裁决",
                    )
                )

    def handle_endtag(self, tag):
        if tag in self._stack:
            while self._stack and self._stack[-1] != tag:
                self._stack.pop()
            self._stack.pop()
        if self._hide is not None and len(self._stack) < self._hide:
            self._hide = None
        if self._style is not None and len(self._stack) < self._style:
            self._style = None

    def handle_data(self, data):
        if self._hide is None and self._style is not None:
            self.css.append(data)


def autoload_remote(html, _depth=0):
    """渲染期自动加载型外联清单 [(来源, url)]。

    只算浏览器打开页面即自动发起请求的引用：script/img/link/iframe/source/embed/video/audio/
    object/input/track/base 与 SVG image/use/feImage 的
    src/href/data/poster/srcset/imagesrcset/xlink:href、
    iframe srcdoc 内嵌 HTML（递归，深度上限 SRCDOC_MAX_DEPTH=4，超限记 problem 不静默）、
    meta http-equiv=refresh 的 url、以及 <style> 块与 style 属性内 CSS url()/@import 的远程值。
    **不含 <a href> 文本链接**（须用户点击才加载）；link 的**纯**元数据 rel
    （canonical/alternate/author/license/help/search/prev/next/bookmark）不计，
    混合 rel（如 `canonical stylesheet`）仍计；`alternate stylesheet` 例外豁免（非用户选择不 fetch）。
    HTML 注释与 pre/code 内的示例文本不计；template 子树不计。
    协议相对 //host 与 http/https 均计；data:/file:/blob:/相对路径不计。
    @import 命中的 URL 记入集合，url() 侧跳过同一 URL——**按 URL 去重而非按语句剔除**，
    故 @import 无尾分号（语句正则剔不掉）时同样不双重计数。
    **已知边界**：JS 运行时动态发起的请求（fetch/new Image().src/动态 import）静态扫不到，
    须靠受控环境流量观测兜底（见 references/offline-env.md）。
    """
    p = _Loads(_depth)
    p.feed(html)
    p.close()
    css = "\n".join(p.css)
    imported = set()
    for m in CSS_IMPORT_RE.finditer(css):
        imported.add(m.group(1))
        p.hits.append(("css @import", m.group(1)))
    for m in CSS_URL_RE.finditer(css):
        if m.group(1) not in imported:
            p.hits.append(("css url()", m.group(1)))
    return p.hits


def git_old(root, page, ref, prefix):
    r = subprocess.run(
        ["git", "show", f"{ref}:{prefix}{page}.html"],
        capture_output=True,
        text=True,
        cwd=root,
    )
    return r.stdout if r.returncode == 0 else None


def main():
    ap = argparse.ArgumentParser(description="全站一致性扫描（家族并集口径）")
    ap.add_argument("root")
    ap.add_argument("--pages-glob", default="*.html")
    ap.add_argument("--git-ref", default="HEAD")
    ap.add_argument("--git-prefix", default="")
    ap.add_argument("--baseline-dir", default=None, help="非 git 项目的旧版基线目录")
    ap.add_argument("--articles-prefix", default="../../articles/")
    ap.add_argument("--subtitle-marker", default="")
    ap.add_argument("--receipt-dir", default="validation/archify")
    ap.add_argument("--exclude", action="append", default=[])
    ap.add_argument("--out", default=None)
    ap.add_argument(
        "--require-baseline",
        action="store_true",
        help="基线不可用时按 problem 处理（重建模式必检）",
    )
    ap.add_argument(
        "--require-index",
        action="store_true",
        help="index.html 缺失时按 problem 处理（家族/站点交付必检）",
    )
    ap.add_argument(
        "--new-page",
        action="append",
        default=[],
        help="显式声明新建页（可重复）；--require-baseline 下未声明的基线缺失按 problem",
    )
    args = ap.parse_args()
    root = Path(args.root).resolve()
    excluded = {e[:-5] if e.endswith(".html") else e for e in args.exclude}
    new_pages = {e[:-5] if e.endswith(".html") else e for e in args.new_page}
    pages = sorted(
        f.stem
        for f in root.glob(args.pages_glob)
        if f.stem != "index"
        and not f.name.startswith("archify-")
        and f.stem not in excluded
    )
    skips = []
    problems = []
    if not pages:
        msg = (
            f"扫描到 0 个页面（--pages-glob={args.pages_glob!r} "
            f"--exclude={sorted(excluded)}）"
        )
        if args.require_baseline or args.require_index:
            problems.append(msg + "：必检扫描不得为空")
        else:
            skips.append(msg)
    baseline_dir = Path(args.baseline_dir).resolve() if args.baseline_dir else None
    git_ok = False
    if baseline_dir is not None:
        src_ok = baseline_dir.is_dir()
        src_msg = f"--baseline-dir 无效（不存在或不是目录）: {baseline_dir}"
    else:
        r = subprocess.run(
            ["git", "rev-parse", "--git-dir"], capture_output=True, cwd=root
        )
        repo_ok = r.returncode == 0
        ref_ok = False
        if repo_ok:
            r = subprocess.run(
                ["git", "rev-parse", "--verify", f"{args.git_ref}^{{commit}}"],
                capture_output=True,
                cwd=root,
            )
            ref_ok = r.returncode == 0
        git_ok = repo_ok and ref_ok
        src_ok = git_ok
        src_msg = (
            "git 基线不可用（非 git 仓库且未给 --baseline-dir）"
            if not repo_ok
            else f"--git-ref 无法解析为提交: {args.git_ref}"
        )
    if not src_ok:
        msg = src_msg + "：ids_match/旧外链比对全 SKIP"
        if args.require_baseline:
            problems.append(msg + "（--require-baseline 必检未满足）")
        else:
            skips.append(msg)
    art_re = (
        re.compile(r'href="(' + re.escape(args.articles_prefix) + r'[^"]+)"')
        if args.articles_prefix
        else None
    )
    if art_re is None:
        skips.append("--articles-prefix 为空：外链守恒/断链检查 SKIP")

    pages_rec = {}
    for page in pages:
        html = (root / f"{page}.html").read_text(encoding="utf-8")
        if baseline_dir is not None:
            bf = baseline_dir / f"{page}.html"
            old = bf.read_text(encoding="utf-8") if bf.exists() else None
        elif git_ok:
            old = git_old(root, page, args.git_ref, args.git_prefix)
        else:
            old = None
        if old is None and src_ok:
            if args.require_baseline and page not in new_pages:
                problems.append(
                    f"{page}: 基线缺失且未用 --new-page 声明为新建页"
                    "（--require-baseline 必检未满足，核 --git-ref/--git-prefix/--baseline-dir）"
                )
            else:
                skips.append(f"{page}: 不在基线（新建页），ids_match/旧外链比对 SKIP")
        old_h2 = snn_ids(old) if old is not None else []
        new_ids = snn_ids(html)
        iframes = [
            t
            for t in (link_path(s) for s in iframe_srcs(html))
            if t.startswith("archify-") and t.lower().endswith(".html")
        ]
        assets = len(re.findall(r'(?:href|src)="(?:\.\./)?assets/', html))
        remote_fonts = len(re.findall(r"fonts\.googleapis|fonts\.gstatic", html))
        autoload = autoload_remote(html)
        subtitle = (args.subtitle_marker in html) if args.subtitle_marker else None
        articles = art_re.findall(html) if art_re else []
        old_articles = art_re.findall(old) if (art_re and old) else []
        fam_root = re.sub(r"-\d+$", "", page)
        fam_files = [root / f"{fam_root}.html"] + sorted(
            root.glob(f"{fam_root}-*.html")
        )
        fam_articles = set()
        for ff in fam_files:
            if ff.exists() and art_re:
                fam_articles.update(art_re.findall(ff.read_text(encoding="utf-8")))
        fam_norm = {a.replace("✅", "") for a in fam_articles}
        lost = [a for a in old_articles if a.replace("✅", "") not in fam_norm]
        missing = [a for a in articles if not (root / unquote(a)).resolve().exists()]
        h1 = re.search(r"\.diagram-frame\s*\{[^}]*height:\s*(\d+)px", html)
        h2 = re.search(r"\.frame-2\s*\{[^}]*height:\s*(\d+)px", html)
        heights = ([h1.group(1)] if h1 else []) + ([h2.group(1)] if h2 else [])
        rec = {
            "baseline_found": old is not None,
            "sections_old": len(old_h2) if old is not None else None,
            "sections_new": len(new_ids),
            "ids_match": (old_h2 == new_ids) if old is not None else None,
            "iframes": iframes,
            "assets_refs": assets,
            "remote_font_refs": remote_fonts,
            "autoload_remote": autoload,
            "subtitle": subtitle,
            "articles_new": len(articles),
            "articles_old": len(old_articles),
            "articles_lost_in_family": lost,
            "articles_missing": missing,
            "iframe_heights": heights,
        }
        pages_rec[page] = rec
        if rec["ids_match"] is False:
            problems.append(f"{page}: 锚点序列与旧版不一致 old={old_h2} new={new_ids}")
        if assets:
            problems.append(f"{page}: assets 引用 {assets}")
        if remote_fonts:
            problems.append(f"{page}: 远程字体引用 {remote_fonts}（应内嵌离线）")
        if autoload:
            problems.append(
                f"{page}: 渲染期自动外联 {len(autoload)} 处 {autoload[:5]}"
                "（交付页渲染须零自动加载外联；<a href> 文本链接不计）"
            )
        if subtitle is False:
            problems.append(
                f"{page}: subtitle 追加句缺失（marker={args.subtitle_marker!r}）"
            )
        if lost:
            problems.append(f"{page}: 旧版外链在章节家族内丢失 {lost}")
        if missing:
            problems.append(f"{page}: 外链断链 {missing}")
        for f in iframes:
            if not (root / f).exists():
                problems.append(f"{page}: iframe 目标缺失 {f}")

    anchors_total = anchors_broken = 0
    for f in sorted(root.glob("*.html")):
        if f.name.startswith("archify-") or f.stem in excluded:
            continue
        html = f.read_text(encoding="utf-8")
        for tgt, frag in anchor_links(html):
            if "://" in tgt:
                continue
            anchors_total += 1
            t = root / unquote(tgt)
            if (
                not t.exists()
                or frag not in scan_src(t.read_text(encoding="utf-8"))[1].ids
            ):
                anchors_broken += 1
                problems.append(f"锚点断链: {f.name} -> {tgt}#{frag}")

    artifacts = {}
    for f in sorted(root.glob("archify-*.html")):
        slug = f.name[len("archify-") : -len(".html")]
        sha = hashlib.sha256(f.read_bytes()).hexdigest()
        receipt_dir = root / args.receipt_dir / slug
        receipts = (
            sorted(receipt_dir.glob("*.finalize.json")) if receipt_dir.exists() else []
        )
        receipt_sha = None
        if receipts:
            d = json.loads(receipts[-1].read_text(encoding="utf-8"))
            receipt_sha = d.get("artifact", {}).get("sha256")
        n_findings = len(check_file(f))
        art_autoload = autoload_remote(f.read_text(encoding="utf-8"))
        artifacts[f.name] = {
            "sha256_8": sha[:8],
            "receipt_sha_match": receipt_sha == sha,
            "receipt_found": bool(receipts),
            "geometry_findings": n_findings,
            "autoload_remote": art_autoload,
        }
        if art_autoload:
            problems.append(
                f"{f.name}: 渲染期自动外联 {len(art_autoload)} 处 {art_autoload[:5]}"
                "（iframe 产物同属交付页，须零自动加载外联）"
            )
        if receipt_sha != sha:
            problems.append(
                f"{f.name}: sha 与 receipt 不一致 (receipt={str(receipt_sha)[:8]})"
            )
        if n_findings:
            problems.append(f"{f.name}: geometry {n_findings} findings")

    index_rec = None
    index_file = root / "index.html"
    if index_file.exists():
        index_html = index_file.read_text(encoding="utf-8")
        index_links = set(html_targets(index_html))
        index_missing = [p for p in pages if f"{p}.html" not in index_links]
        index_broken = [
            l
            for l in sorted(index_links)
            if "://" not in l and not (root / unquote(l)).exists()
        ]
        index_autoload = autoload_remote(index_html)
        if index_autoload:
            problems.append(
                f"index.html: 渲染期自动外联 {len(index_autoload)} 处 {index_autoload[:5]}"
                "（交付页渲染须零自动加载外联）"
            )
        if index_missing:
            problems.append(f"index.html 未收录页面: {index_missing}")
        if index_broken:
            problems.append(f"index.html 断链: {index_broken}")
        index_rec = {
            "links": len(index_links),
            "missing_pages": index_missing,
            "broken": index_broken,
            "autoload_remote": index_autoload,
        }
    else:
        msg = "index.html 不存在：index 收录检查 SKIP"
        if args.require_index:
            problems.append(msg + "（--require-index 必检未满足）")
        else:
            skips.append(msg)

    out = {
        "pages": pages_rec,
        "artifacts": artifacts,
        "anchors": {"total": anchors_total, "broken": anchors_broken},
        "index": index_rec,
        "skips": skips,
        "problems": problems,
    }
    out_path = Path(args.out) if args.out else root / "wrap_up_scan.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(
        f"页面 {len(pages_rec)} | artifact {len(artifacts)} | 锚点 {anchors_total} 断链 {anchors_broken}"
    )
    if index_rec:
        print(
            f"index 收录 {index_rec['links']} 缺页 {len(index_rec['missing_pages'])} 断链 {len(index_rec['broken'])}"
        )
    for s in skips:
        print(f"  [SKIP] {s}")
    print(f"问题 {len(problems)} 项:")
    for p in problems:
        print(f"  {p}")
    print(f"written {out_path}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
