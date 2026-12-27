#!/usr/bin/env python3
"""局部编辑既有演示稿：只改目标页，保留母版与其他页，写版本化副本与逐页 diff。

用法:
  python edit_deck.py --deck starting.pptx --plan edit_plan.json \
      --out deck.pptx --base versions/ [--diff-out change_log_entry.md]

edit_plan.json 结构:
  {
    "edits": [
      {"page": 3, "title": "新标题(可空=不改)", "bullets": ["新要点...", ...],
       "figure": {"path": "img.png", "left_in": 4.0, "top_in": 2.2, "width_in": 5.5},
       "remove_figure": false, "notes": "新讲稿(可空=不改)", "reason": "为什么改"}
    ]
  }

定位: 优先 page 数字(1-based)；title 若给且 page 为 null 则按标题唯一匹配。
"""
import argparse
import json
import os
import shutil
import sys
import time

# 跨平台: 强制 stdout/stderr 使用 UTF-8
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

from pptx import Presentation
from pptx.util import Inches


def find_slide(prs, edit):
    if edit.get("page") is not None:
        idx = int(edit["page"]) - 1
        if 0 <= idx < len(prs.slides._sldIdLst):
            return idx
    if edit.get("title"):
        target = edit["title"].strip().lower()
        for i, slide in enumerate(prs.slides):
            title = ""
            ts = get_title_shape(slide)
            if ts is not None:
                title = ts.text_frame.text.strip().lower()
            if title == target:
                return i
    return None


def diff_text(old, new):
    if old == new:
        return ""
    return f"- {old!r} -> {new!r}"


def get_title_shape(slide):
    if slide.shapes.title is not None:
        return slide.shapes.title
    # 回退：顶部区域的文本框（标题通常最靠上）
    cands = [sh for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.strip()]
    if not cands:
        return None
    return min(cands, key=lambda sh: (sh.top or 0, sh.left or 0))


def get_body_shape(slide):
    for ph in slide.placeholders:
        if ph.placeholder_format.idx == 1:
            return ph
    # 回退：除标题外面积最大的文本框
    title = get_title_shape(slide)
    cands = [sh for sh in slide.shapes
             if sh.has_text_frame and sh is not title and sh.text_frame.text.strip()]
    if not cands:
        return None
    return max(cands, key=lambda sh: ((sh.width or 0) * (sh.height or 0)))


def apply_edit(slide, edit, change_log):
    log = {"page": edit.get("page"), "reason": edit.get("reason", "")}

    if edit.get("title"):
        title_shape = get_title_shape(slide)
        if title_shape is not None:
            old = title_shape.text_frame.text
            title_shape.text_frame.text = edit["title"]
            log["title"] = diff_text(old, edit["title"])

    if edit.get("bullets") is not None:
        body = get_body_shape(slide)
        if body is not None:
            old = body.text_frame.text
            tf = body.text_frame
            tf.text = ""
            for i, b in enumerate(edit["bullets"]):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                p.text = b
                p.level = 0
            log["bullets"] = diff_text(old, "\n".join(edit["bullets"]))

    fig = edit.get("figure")
    if fig:
        path = fig["path"]
        if not os.path.exists(path):
            raise FileNotFoundError(f"figure file not found: {path}")
        left = Inches(fig.get("left_in", 4.0))
        top = Inches(fig.get("top_in", 2.2))
        width = Inches(fig.get("width_in", 5.5))
        slide.shapes.add_picture(path, left, top, width=width)
        log["figure"] = f"added {path}"

    if edit.get("remove_figure"):
        removed = 0
        for shape in list(slide.shapes):
            if shape.shape_type == 13:  # PICTURE
                shape._element.getparent().remove(shape._element)
                removed += 1
        log["removed_figures"] = removed

    if edit.get("notes"):
        slide.notes_slide.notes_text_frame.text = edit["notes"]
        log["notes"] = "updated"

    return log


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deck", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--base", default="versions/")
    ap.add_argument("--diff-out", default=None)
    args = ap.parse_args()

    plan = json.load(open(args.plan, "r", encoding="utf-8-sig"))
    prs = Presentation(args.deck)
    change_log = []
    for edit in plan.get("edits", []):
        idx = find_slide(prs, edit)
        if idx is None:
            change_log.append({"status": "not_found", "page": edit.get("page"),
                               "title": edit.get("title"), "reason": edit.get("reason", "")})
            continue
        entry = apply_edit(prs.slides[idx], edit, change_log)
        entry["slide_index"] = idx + 1
        entry["status"] = "applied"
        change_log.append(entry)

    # 版本化副本
    os.makedirs(args.base, exist_ok=True)
    ts = time.strftime("%Y%m%d-%H%M%S")
    version_dir = os.path.join(args.base, f"v_{ts}")
    os.makedirs(version_dir, exist_ok=True)
    backup = os.path.join(version_dir, os.path.basename(args.deck))
    shutil.copyfile(args.deck, backup)

    prs.save(args.out)
    result = {"status": "ok", "out": args.out, "backup": backup,
              "edits": change_log, "version": version_dir}
    if args.diff_out:
        with open(args.diff_out, "w", encoding="utf-8") as f:
            f.write("# 编辑 diff\n\n```json\n" + json.dumps(change_log, ensure_ascii=False, indent=2) + "\n```\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
