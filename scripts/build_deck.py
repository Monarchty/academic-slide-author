#!/usr/bin/env python3
"""从 page_plan.json 构建可编辑 PPTX 演示稿。

用法:
  python build_deck.py --plan page_plan.json \
      [--template template.pptx] \
      [--figure-map figmap.json] [--table-map tablemap.json] \
      --out deck.pptx [--notes-dump speaker_notes.md]

行为:
  - 有 --template 时使用其母版/版式与占位符（不覆盖主题样式）；
  - 无模板时用 templates/default_theme.py 的学术风常量新建文本框；
  - 每页标题 = claim，正文 = bullets，speaker notes 写入 notes 面板；
  - 图/表按 map 插入：图片等比缩放，csv 表渲染为表格。
"""
import argparse
import csv
import json
import os
import sys

# 跨平台: 强制 stdout/stderr 使用 UTF-8, 避免 Windows GBK 控制台编码错误
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "templates"))
import default_theme as T  # noqa: E402


def hex_rgb(h):
    h = h.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def load_json(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def set_text(tf, text, font=T.BODY_FONT, size=T.BODY_SIZE, color=T.COLOR_BODY, bold=False):
    tf.text = text
    for p in tf.paragraphs:
        for r in p.runs:
            r.font.name = font
            r.font.size = Pt(size)
            r.font.color.rgb = hex_rgb(color)
            r.font.bold = bold


def pick_layout(prs):
    """优先选择含标题(idx0)与正文(idx1)占位符的版式；否则退回 0 或 6。"""
    for i, layout in enumerate(prs.slide_layouts):
        idxs = {ph.placeholder_format.idx for ph in layout.placeholders}
        if 0 in idxs and 1 in idxs:
            return i
    for i, layout in enumerate(prs.slide_layouts):
        if any(ph.placeholder_format.idx == 0 for ph in layout.placeholders):
            return i
    return 6 if len(prs.slide_layouts) > 6 else 0


def fill_template_slide(slide, page):
    title_ph = None
    body_ph = None
    for ph in slide.placeholders:
        idx = ph.placeholder_format.idx
        if idx == 0:
            title_ph = ph
        elif idx == 1:
            body_ph = ph
    if title_ph is not None:
        title_ph.text_frame.text = page.get("claim", "")
    if body_ph is not None:
        tf = body_ph.text_frame
        tf.text = ""
        bullets = page.get("bullets", [])
        for i, b in enumerate(bullets):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = b
            p.level = 0


def fill_blank_slide(slide, page, prs):
    W, H = prs.slide_width, prs.slide_height
    # 标题框
    tb = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), W - Inches(1.0), Inches(0.9))
    set_text(tb.text_frame, page.get("claim", ""), size=T.TITLE_SIZE, color=T.COLOR_TITLE, bold=True)
    # 正文框
    body = slide.shapes.add_textbox(Inches(0.5), Inches(1.4), W - Inches(1.0), Inches(4.8))
    tf = body.text_frame
    tf.text = ""
    bullets = page.get("bullets", [])
    for i, b in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = "• " + b
        p.level = 0
        for r in p.runs:
            r.font.name = T.BODY_FONT
            r.font.size = Pt(T.BULLET_SIZE)
            r.font.color.rgb = hex_rgb(T.COLOR_BODY)
    # 页脚
    foot = slide.shapes.add_textbox(Inches(0.5), H - Inches(0.4), W - Inches(1.0), Inches(0.3))
    set_text(foot.text_frame, "", size=T.FOOTER_SIZE, color=T.COLOR_FOOTER)


def insert_figure(slide, page, figure_map, prs):
    fig = page.get("figure")
    if not fig or not figure_map or fig not in figure_map:
        return
    path = figure_map[fig]
    if not os.path.exists(path):
        raise FileNotFoundError(f"figure file not found: {path}")
    W = prs.slide_width
    box_w, box_h = Inches(5.0), Inches(3.6)
    slide.shapes.add_picture(path, W - Inches(5.4), Inches(2.2), width=box_w, height=box_h)


def insert_table(slide, page, table_map):
    tab = page.get("table")
    if not tab or not table_map or tab not in table_map:
        return
    spec = table_map[tab]
    path = spec["file"]
    max_rows = int(spec.get("max_rows", 6))
    rows = []
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        for i, row in enumerate(csv.reader(f)):
            rows.append(row)
            if len(rows) >= max_rows:
                break
    if not rows:
        return
    n_cols = max(len(r) for r in rows)
    shape = slide.shapes.add_table(len(rows), n_cols, Inches(0.5), Inches(2.2), Inches(9.0), Inches(3.0))
    tbl = shape.table
    for r, row in enumerate(rows):
        for c in range(n_cols):
            tbl.cell(r, c).text = row[c] if c < len(row) else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True)
    ap.add_argument("--template", default=None)
    ap.add_argument("--figure-map", default=None)
    ap.add_argument("--table-map", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--notes-dump", default=None)
    args = ap.parse_args()

    plan = load_json(args.plan)
    figure_map = load_json(args.figure_map) if args.figure_map else {}
    table_map = load_json(args.table_map) if args.table_map else {}

    if args.template and os.path.exists(args.template):
        prs = Presentation(args.template)
        layout_idx = pick_layout(prs)
        layout = prs.slide_layouts[layout_idx]
        use_template = True
    else:
        prs = Presentation()
        prs.slide_width = Inches(T.SLIDE_WIDTH_IN)
        prs.slide_height = Inches(T.SLIDE_HEIGHT_IN)
        layout = prs.slide_layouts[6]  # blank
        use_template = False

    notes_lines = []
    for page in plan.get("pages", []):
        slide = prs.slides.add_slide(layout)
        if use_template:
            fill_template_slide(slide, page)
        else:
            fill_blank_slide(slide, page, prs)
        insert_figure(slide, page, figure_map, prs)
        insert_table(slide, page, table_map)
        note = page.get("speaker_notes", "")
        if note:
            slide.notes_slide.notes_text_frame.text = note
        notes_lines.append(f"## Slide {page.get('index', len(notes_lines) + 1)}: {page.get('claim', '')}\n{note}\n")

    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    prs.save(args.out)
    if args.notes_dump:
        with open(args.notes_dump, "w", encoding="utf-8") as f:
            f.write("\n".join(notes_lines))
    print(json.dumps({"status": "ok", "out": args.out, "slides": len(prs.slides._sldIdLst)},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
