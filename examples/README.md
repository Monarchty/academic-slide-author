# 最小调用示例

> **说明**：以下为**示意示例**，输入是构造的样例研究摘要（非正式测试案例），输出结构展示接口与完整流程；正式三案例由平台在运行时提供，不在此预生成答案。

## 1. 输入（示意 `/input/case.json`）

```json
{
  "case_id": "ppt-example-001",
  "task": "generate",
  "audience": "导师",
  "time_minutes": 12,
  "target_slides": 8,
  "language": "zh-CN",
  "materials": ["/input/materials/example_paper.pdf"],
  "template": "/input/template.pptx",
  "starting_deck": null,
  "output_contract": {
    "slides": "deck.pptx",
    "rendered_pdf": "deck.pdf",
    "previews": "previews/",
    "page_plan": "page_plan.json",
    "evidence_map": "evidence_map.json",
    "verification": "verification_report.md"
  }
}
```

## 2. 调用方式（示意）

```bash
# 阶段 1：抽取源材料事实索引
pdftotext -layout /input/materials/example_paper.pdf /app/work/paper.txt

# 阶段 2：生成页级规划 page_plan.json（由 Skill 按源材料提炼）
# 阶段 4：建稿
python scripts/build_deck.py --plan page_plan.json --template /input/template.pptx \
  --figure-map figmap.json --out /app/output/deck.pptx \
  --notes-dump /app/output/speaker_notes.md

# 阶段 6：渲染与校验
python scripts/render_verify.py --deck /app/output/deck.pptx --out /app/output/ \
  --plan page_plan.json --renderer soffice
python scripts/evidence_check.py --deck /app/output/deck.pptx \
  --evidence evidence_map.json --out /app/output/verification_report.md
```

## 3. 示意输出（result.json，标注为示例）

```json
{
  "case_id": "ppt-example-001",
  "status": "success",
  "sources": {
    "material": ["/input/materials/example_paper.pdf"],
    "template": "/input/template.pptx",
    "starting_deck": null
  },
  "uncertainty": ["本示例为构造样例，仅演示接口。"],
  "change_records": [
    {"version": 1, "what": "生成 8 页初稿", "why": "满足 target_slides=8", "diff": "versions/v1/deck.pptx", "rollback": "回退到 versions/v1/deck.pptx"}
  ],
  "slides": "deck.pptx",
  "rendered_pdf": "deck.pdf",
  "previews": "previews/",
  "page_plan": "page_plan.json",
  "evidence_map": "evidence_map.json",
  "verification": "verification_report.md"
}
```

> 注意：真实运行时 `output_contract` 的字段名以 `/input/case.json` 为准，逐字段原样回填；本示例只是形状说明。
