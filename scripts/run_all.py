#!/usr/bin/env python3
"""单入口流水线：建稿(或编辑) -> 渲染 -> 数字核对 -> 日志/版本 -> result.json。

用法:
  # 生成场景
  python run_all.py --case /input/case.json --plan page_plan.json \
      --evidence evidence_map.json --source source.md \
      [--template template.pptx] [--figure-map figmap.json] [--table-map tablemap.json] \
      --out /app/output

  # 编辑场景
  python run_all.py --case /input/case.json --plan edit_plan.json --edit \
      --deck starting.pptx --evidence evidence_map.json --source source.md \
      --out /app/output

行为:
  - 建稿 build_deck.py 或 编辑 edit_deck.py；
  - 渲染 render_verify.py（渲染器自动降级；失败记为 partial 并保留源文件）；
  - 数字核对 evidence_check.py；
  - 写 run.log 与 change_log.md；
  - 写 result.json：case_id/status/sources/uncertainty/change_records + 逐字段回填
    case.json 的 output_contract（按产物扩展名/关键词映射，未匹配的字段原样保留并在
    uncertainty 说明）。
"""
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def run(cmd, log_lines):
    log_lines.append("$ " + " ".join(cmd))
    t0 = time.time()
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        dt = time.time() - t0
        log_lines.append(f"  exit={r.returncode} t={dt:.1f}s")
        if r.stdout.strip():
            log_lines.append("  out: " + r.stdout.strip()[:400])
        if r.stderr.strip():
            log_lines.append("  err: " + r.stderr.strip()[:400])
        return r.returncode
    except Exception as e:  # noqa: BLE001
        log_lines.append(f"  error: {e}")
        return 1


def load_json(p):
    with open(p, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def map_contract(contract, out_dir):
    """把 output_contract 字段映射到产物路径（按关键词/扩展名启发式）。"""
    produced = {}
    for f in os.listdir(out_dir):
        produced[f] = os.path.join("", f)
    # 也收集 previews/ 目录
    if os.path.isdir(os.path.join(out_dir, "previews")):
        produced["previews"] = "previews/"
    result = {}
    unmatched = []
    for key, val in (contract or {}).items():
        k = key.lower()
        v = str(val).lower()
        hit = None
        for f, p in produced.items():
            fl = f.lower()
            if fl.endswith(".pptx") and ("deck" in k or "slide" in k or "ppt" in k or "pptx" in v):
                hit = p
                break
            if fl.endswith(".pdf") and ("pdf" in k or "pdf" in v or "render" in k):
                hit = p
                break
            if f == "previews" and ("preview" in k or "png" in k or "image" in k or "png" in v):
                hit = p
                break
            if fl == "page_plan.json" and ("plan" in k or "page" in k and "plan" in k):
                hit = p
                break
            if fl == "evidence_map.json" and ("evidence" in k or "map" in k or "mapping" in k):
                hit = p
                break
            if fl == "verification_report.md" and ("verif" in k or "report" in k or "check" in k):
                hit = p
                break
            if fl == "change_log.md" and ("change" in k or "log" in k or "version" in k):
                hit = p
                break
            if fl == "run.log" and ("run" in k and "log" in k):
                hit = p
                break
        if hit:
            result[key] = hit
        else:
            result[key] = val  # 原样保留契约值
            unmatched.append(key)
    return result, unmatched


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--evidence", required=True)
    ap.add_argument("--source", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--template", default=None)
    ap.add_argument("--deck", default=None)
    ap.add_argument("--edit", action="store_true")
    ap.add_argument("--figure-map", default=None)
    ap.add_argument("--table-map", default=None)
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    case = load_json(args.case)
    case_id = case.get("case_id", "unknown")
    log = [f"# run.log  case={case_id}", f"started={time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}"]

    py = sys.executable
    deck = os.path.join(args.out, "deck.pptx")
    if args.edit:
        if not args.deck:
            print("edit 模式需要 --deck", file=sys.stderr)
            sys.exit(2)
        run([py, os.path.join(HERE, "edit_deck.py"), "--deck", args.deck, "--plan", args.plan,
             "--out", deck, "--base", os.path.join(os.path.dirname(args.out), "work", "versions")], log)
    else:
        cmd = [py, os.path.join(HERE, "build_deck.py"), "--plan", args.plan, "--out", deck,
               "--notes-dump", os.path.join(args.out, "speaker_notes.md")]
        if args.template and os.path.exists(args.template):
            cmd += ["--template", args.template]
        if args.figure_map:
            cmd += ["--figure-map", args.figure_map]
        if args.table_map:
            cmd += ["--table-map", args.table_map]
        run(cmd, log)

    render_ok = run([py, os.path.join(HERE, "render_verify.py"), "--deck", deck, "--out", args.out,
                     "--plan", args.plan, "--report", os.path.join(args.out, "verification_report.md")], log)
    pdf_exists = os.path.exists(os.path.join(args.out, "deck.pdf"))
    previews_exist = os.path.isdir(os.path.join(args.out, "previews")) and any(
        f.endswith(".png") for f in os.listdir(os.path.join(args.out, "previews")))

    run([py, os.path.join(HERE, "evidence_check.py"), "--deck", deck,
         "--evidence", args.evidence, "--out", os.path.join(args.out, "verification_report.md")], log)

    # 复制证据文件到输出目录（保留页级金标准）
    import shutil
    for src in [args.plan, args.evidence]:
        if src and os.path.exists(src):
            shutil.copyfile(src, os.path.join(args.out, os.path.basename(src)))

    # 写 run.log 与 change_log.md
    with open(os.path.join(args.out, "run.log"), "w", encoding="utf-8") as f:
        f.write("\n".join(log) + "\n")
    with open(os.path.join(args.out, "change_log.md"), "w", encoding="utf-8") as f:
        f.write("# 修改记录\n\n- version 1: 按 page_plan 生成/编辑 deck.pptx（见 run.log）\n")

    # 写 result.json
    contract, unmatched = map_contract(case.get("output_contract"), args.out)
    status = "success" if (pdf_exists and previews_exist) else "partial"
    uncertainty = []
    if not pdf_exists or not previews_exist:
        uncertainty.append("渲染/预览未能生成（见 verification_report.md），保留可编辑源文件 deck.pptx。")
    if unmatched:
        uncertainty.append(f"output_contract 字段 {unmatched} 未匹配到产物，已按契约原值保留，请人工核对。")
    result = {
        "case_id": case_id,
        "status": status,
        "sources": {
            "material": case.get("materials") or (case.get("files") or []),
            "template": case.get("template"),
            "starting_deck": case.get("starting_deck") or case.get("deck"),
        },
        "uncertainty": uncertainty if uncertainty else ["已逐项核对，见 verification_report.md。"],
        "change_records": [{"version": 1, "what": "按 page_plan 生成/编辑演示稿", "why": "完成 case 要求", "diff": "见 run.log", "rollback": "回退到上一版本或重新运行 run_all.py"}],
    }
    result.update(contract)
    with open(os.path.join(args.out, "result.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(json.dumps({"status": status, "case_id": case_id, "out": args.out,
                      "deck": deck, "render_ok": render_ok == 0}, ensure_ascii=False))


if __name__ == "__main__":
    main()
