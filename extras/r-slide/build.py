#!/usr/bin/env python3
"""Assemble a single-file, zero-CDN slide deck from just its content.

    build.py <sections.html> <out.html> --title "…" [--footer "…"]

Why this exists: `template.html` used to be the whole framework AND a finished
21-slide Elasticsearch deck in one 28k-character file. Making a new deck meant
reading all 28k, lifting <style>/<script> out by hand, then deleting 21 slides
of someone else's content — ~13k characters of pure transcription per deck,
every time. Measured 2026-09-09: of 12 decks in the output folder, only 4 still
had the current <style>; the other 8 were frozen on older copies, so template
fixes (light mode, the two fit() measurement bugs) never reached them and a new
deck copied from an old one copied the bugs back.

Now the machinery lives in one place and gets inlined at build time:

    deck.css           the whole visual system (light + dark via CSS vars)
    deck.js            keyboard nav, theme toggle, fit() autoscale
    deck-footer.html   footer skeleton, {{FOOTER}} is the running title

Single file, zero CDN is preserved — css and js are inlined, not linked, so the
output still works offline and behind the resident server.

You write ONLY the sections file: a sequence of <section class="slide">…</section>.
"""
import argparse
import os
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent


def read(name):
    p = HERE / name
    if not p.exists():
        sys.exit(f"缺少 {p} —— 框架文件不完整，别用手抄的方式绕过去")
    return p.read_text(encoding="utf-8").rstrip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sections")
    ap.add_argument("out")
    ap.add_argument("--title", required=True, help="<title>，浏览器标签页")
    ap.add_argument("--footer", default=None, help="页脚跑马标题，默认同 --title")
    a = ap.parse_args()

    sections = pathlib.Path(a.sections).read_text(encoding="utf-8").strip()
    footer = read("deck-footer.html").replace("{{FOOTER}}", a.footer or a.title)

    out = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>{a.title}</title>
<style>
{read('deck.css')}
</style>
</head>
<body>
<div id="bar"></div>
<div id="deck">

{sections}
</div>
{footer}
<script>
{read('deck.js')}
</script>
</body>
</html>
"""
    dest = pathlib.Path(os.path.expanduser(a.out))
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(out, encoding="utf-8")

    ext = re.findall(r'(?:src|href)="https?://[^"]+"', out)
    hard = re.findall(r'style="[^"]*(?:color|background)\s*:\s*#[0-9a-fA-F]', out)
    print("写入:", dest)
    # 不能用 out.count('class="slide"') —— 会漏掉 class="slide cover" / "slide airy"
    print("  页数         :", len(re.findall(r'class="slide(?:[ "])', out)))
    print("  主题按钮 #th :", 'id="th"' in out)
    print("  fit() 自适应 :", "function fit" in out or "fit(" in out)
    print("  外部引用     :", ext or "无（单文件零 CDN）")
    print("  写死颜色     :", f"{len(hard)} 处 —— 必须改成 CSS 变量" if hard else "无")
    if ext or hard:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
