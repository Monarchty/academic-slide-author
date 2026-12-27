#!/usr/bin/env python3
"""渲染演示稿为 PDF、逐页 PNG，并做基本版式校验。

用法:
  python render_verify.py --deck deck.pptx --out /app/output/ \
      [--renderer soffice] [--plan page_plan.json] [--report verification_report.md]

渲染: 按 --renderer 选择 office-renderer / soffice / libreoffice，失败自动降级尝试。
校验: PDF 页数、每页 PNG 生成、文本框溢出估算(字符数×行高 vs 框高)。
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

# 跨平台: 强制 stdout/stderr 使用 UTF-8
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

from pptx import Presentation
from pptx.util import Emu


def render_pdf(deck, out_dir, renderer):
    """按优先级尝试多种渲染器/参数形态，返回首个成功导出的 PDF 路径。

    不预设 office-renderer 的唯一接口：同时尝试 --in/--out、位置参数、-i/-o、
    --input/--output 等常见形态；soffice/libreoffice 用 --convert-to pdf 兜底。
    """
    pdf_path = os.path.join(out_dir, os.path.splitext(os.path.basename(deck))[0] + ".pdf")
    candidates = []
    if renderer == "office-renderer":
        candidates += [
            ["office-renderer", "--in", deck, "--out", pdf_path],
            ["office-renderer", "--input", deck, "--output", pdf_path],
            ["office-renderer", "-i", deck, "-o", pdf_path],
            ["office-renderer", deck, pdf_path],
        ]
    candidates += [
        ["soffice", "--headless", "--convert-to", "pdf", "--outdir", out_dir, deck],
        ["libreoffice", "--headless", "--convert-to", "pdf", "--outdir", out_dir, deck],
    ]
    last_err = None
    for cmd in candidates:
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        except FileNotFoundError as e:
            last_err = f"{cmd[0]} not found"
            continue
        except Exception as e:  # noqa: BLE001
            last_err = str(e)
            continue
        if r.returncode == 0 and os.path.exists(pdf_path):
            return pdf_path
        last_err = (r.stderr or r.stdout).strip()[:500] or f"exit {r.returncode}"
    raise RuntimeError(f"render failed: {last_err}")


def render_pngs(pdf, out_dir):
    previews = os.path.join(out_dir, "previews")
    os.makedirs(previews, exist_ok=True)
    r = subprocess.run(["pdftoppm", "-png", "-r", "110", pdf, os.path.join(previews, "slide")],
                       capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        raise RuntimeError(f"pdftoppm failed: {r.stderr.strip()[:300]}")
    return sorted(os.path.join(previews, f) for f in os.listdir(previews) if f.endswith(".png"))


def overflow_estimate(prs, page_count):
    """粗估每页文本框是否可能溢出；返回 (warn_count, lines)。"""
    lines = []
    warn = 0
    for i, slide in enumerate(prs.slides):
        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
            text = shape.text_frame.text
            if not text.strip():
                continue
            box_h = Emu(shape.height).inches if shape.height else 1.0
            box_w = Emu(shape.width).inches if shape.width else 1.0
            # 粗估: 每英寸约 6 行 * 字号换算; 这里用字符数/每行字符估算行数
            chars_per_line = max(1, int(box_w * 1.7))
            est_lines = sum(max(1, -(-len(ln) // chars_per_line)) for ln in text.split("\n"))
            est_height = est_lines * 0.28  # 每行约 0.28 英寸
            if est_height > box_h * 1.05:
                warn += 1
                lines.append(f"- WARN Slide {i+1} shape `{shape.name}` 可能溢出(估算 {est_height:.2f}in > 框 {box_h:.2f}in)")
    return warn, lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deck", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--renderer", default="soffice")
    ap.add_argument("--plan", default=None)
    ap.add_argument("--report", default=None)
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    log = []
    try:
        pdf = render_pdf(args.deck, args.out, args.renderer)
        log.append(f"- 导出 PDF 成功: `{pdf}`")
    except Exception as e:  # noqa: BLE001
        log.append(f"- 导出 PDF 失败: {e}")
        pdf = None

    pngs = []
    if pdf:
        try:
            pngs = render_pngs(pdf, args.out)
            log.append(f"- 逐页 PNG 生成 {len(pngs)} 张")
        except Exception as e:  # noqa: BLE001
            log.append(f"- 逐页 PNG 失败: {e}")

    prs = Presentation(args.deck)
    plan_pages = len(json.load(open(args.plan, "r", encoding="utf-8-sig")).get("pages", [])) if args.plan else None
    if plan_pages is not None:
        actual = len(prs.slides._sldIdLst)
        if actual == plan_pages:
            log.append(f"- 页数校验: {actual} == 规划 {plan_pages} PASS")
        else:
            log.append(f"- 页数校验: {actual} != 规划 {plan_pages} FAIL")

    warn, ov_lines = overflow_estimate(prs, len(prs.slides._sldIdLst))
    log += ov_lines

    report_path = args.report or os.path.join(args.out, "verification_report.md")
    header = ["# 渲染与版式校验报告", "", f"- 源文件: `{args.deck}`", ""]
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(header + log) + "\n")
    print(json.dumps({"status": "ok", "pdf": pdf, "pngs": len(pngs),
                      "overflow_warn": warn, "report": report_path}, ensure_ascii=False))


if __name__ == "__main__":
    main()
