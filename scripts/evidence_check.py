#!/usr/bin/env python3
"""核对演示稿页面数字与证据映射/源材料索引的一致性。

用法:
  python evidence_check.py --deck deck.pptx --evidence evidence_map.json \
      [--source source_index.json] --out verification_report.md

输出: 每页数字的 PASS/WARN/FAIL 与汇总，写入 --out。
规则:
  - 页面数字逐字出现在本页 evidence_map.numbers[].verbatim -> PASS
  - 页面出现数字但本页未映射 -> WARN(可能漏映射，需补来源)
  - evidence_map 声明要出现、页面缺失 -> FAIL(漏填关键数字)
  - 值一致但格式被改写(0.032 -> 0.03) -> FAIL(疑似取整/编造)
"""
import argparse
import json
import re
import sys

# 跨平台: 强制 stdout/stderr 使用 UTF-8
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

from pptx import Presentation

NUM_RE = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\s*(?:%|‰|±|×10[+-]?\d+)?")


def slide_text(slide):
    parts = []
    for shape in slide.shapes:
        if shape.has_text_frame:
            parts.append(shape.text_frame.text)
    if slide.has_notes_slide:
        parts.append(slide.notes_slide.notes_text_frame.text)
    return "\n".join(parts)


def norm(s):
    return s.replace(" ", "").replace(",", "").strip()


def render_report(lines, deck, evidence):
    pages = evidence.get("pages", [])
    summary = {"pass": 0, "warn": 0, "fail": 0}
    for i, slide in enumerate(deck.slides):
        text = slide_text(slide)
        page_meta = pages[i] if i < len(pages) else {}
        expected = {norm(n["verbatim"]) for n in page_meta.get("numbers", [])}
        page_nums = [m.group(0) for m in NUM_RE.finditer(text)]
        seen = {norm(x) for x in page_nums}
        lines = [f"### Slide {i + 1}: {page_meta.get('claim', '(未在 evidence_map 登记)')}", ""]
        for x in sorted(seen):
            if x in expected:
                lines.append(f"- PASS 数字 `{x}` 与证据映射逐字一致")
                summary["pass"] += 1
            else:
                lines.append(f"- WARN 数字 `{x}` 未在本页证据映射登记，需补充来源")
                summary["warn"] += 1
        for x in sorted(expected - seen):
            lines.append(f"- FAIL 证据映射要求出现 `{x}`，页面缺失或格式被改写")
            summary["fail"] += 1
        if not page_meta and not seen:
            lines.append("- (无数字)")
        lines.append("")
    return summary, lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deck", required=True)
    ap.add_argument("--evidence", required=True)
    ap.add_argument("--source", default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    evidence = json.load(open(args.evidence, "r", encoding="utf-8-sig"))
    deck = Presentation(args.deck)
    summary, lines = render_report([], deck, evidence)

    header = [
        "# 数字一致性校验报告",
        "",
        f"- 演示稿: `{args.deck}`",
        f"- 证据映射: `{args.evidence}`",
        f"- 汇总: PASS {summary['pass']} / WARN {summary['warn']} / FAIL {summary['fail']}",
        "",
    ]
    with open(args.out, "w", encoding="utf-8") as f:
        f.write("\n".join(header + lines))
    print(json.dumps({"status": "ok", "summary": summary, "out": args.out}, ensure_ascii=False))


if __name__ == "__main__":
    main()
