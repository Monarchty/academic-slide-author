# 输出结构与字段说明

## 1. result.json（必填，写入 /app/output/result.json）

```json
{
  "case_id": "ppt-case-001",
  "status": "success",
  "sources": {
    "material": ["/input/materials/paper.pdf"],
    "template": "/input/template.pptx",
    "starting_deck": null
  },
  "uncertainty": [
    "Figure 4 为低分辨率位图，无法可靠取数，已按原图引用而非重绘。",
    "正文 p.12 的 95% CI 上界与 Table 2 数字存在 0.01 差异，页面按 Table 2 原文取值。"
  ],
  "change_records": [
    {
      "version": 1,
      "what": "按主线生成 12 页初稿",
      "why": "满足 target_slides=12 与结果优先页序",
      "diff": "versions/v1/deck.pptx",
      "rollback": "回退到 versions/v1/deck.pptx"
    }
  ],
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

规则：

- `case_id` 必须逐字等于 `/input/case.json` 的 `case_id`。
- **output_contract 回填**：不要套用上面的示例键名，而是读取 case.json 里真实的 `output_contract`，把它的字段名原样作为 result.json 的顶层键（或按 case 要求放进嵌套对象），每个字段填上真实产出的相对路径/对象。示例中的 `"output_contract": {...}` 仅表示"该处放原契约字段"，实际写作时把它们展开到 result.json 顶层或 case 指定位置。
- `status` 取值 `success | partial | failed`：产出齐备且校验通过=success；有可交付但存在明确限制=partial（必须写 uncertainty）；关键产出缺失=failed。
- `uncertainty`：每项必须是具体的、可定位的（哪张图/哪个数字/哪个槽位），禁止泛写。
- `change_records`：至少 1 条；每轮修改留版本文件路径或逆向操作，保证可回退。

## 2. page_plan.json（页级规划）

```json
{
  "main_line": "问题X → 方法Y → 结果Z → 限制L → 结论C",
  "audience": "导师",
  "time_minutes": 15,
  "target_slides": 12,
  "pages": [
    {
      "index": 1,
      "claim": "一句话主张",
      "role": "problem",
      "bullets": ["要点1", "要点2"],
      "figure": null,
      "table": null,
      "source_refs": [{"type": "page", "ref": "p.1"}],
      "speaker_notes": "本页讲什么、如何过渡、预计用时"
    }
  ]
}
```

字段约束：`role` 建议取 `background|problem|gap|method|result|limitation|conclusion|outlook`；`bullets` 每条 ≤ 1 行；含数字时必须为源材料逐字原文。

## 3. evidence_map.json（页级证据映射）

```json
{
  "main_line": "...",
  "pages": [
    {
      "page": 1,
      "claim": "一句话主张",
      "role": "problem",
      "source_refs": [{"type": "figure", "ref": "Figure 1"}],
      "figures": ["Figure 1"],
      "tables": [],
      "numbers": [
        {"value": "0.032", "unit": "g/mL", "source_location": "p.5 Fig.3 caption", "verbatim": "0.032 g/mL"}
      ]
    }
  ]
}
```

规则：`value` 与 `verbatim` 必须逐字一致；每个 `claim` 至少一个 `source_refs`；`figures`/`tables` 只列该页实际引用者。

## 4. source_index.json（源材料事实索引）

```json
{
  "research_question": {"text": "原文句", "location": "p.1"},
  "method": [{"text": "要点", "location": "p.3"}],
  "results": [{"text": "关键结果句", "location": "p.7", "numbers": ["0.032 g/mL"]}],
  "limitations": [{"text": "限制", "location": "p.9"}],
  "figures": [{"id": "Figure 1", "caption": "图注原文", "page": 3}],
  "tables": [{"id": "Table 1", "caption": "表题原文", "page": 5, "key_values": [["0.032","g/mL"]]}],
  "references": [{"cite": "Smith 2023", "num": "[1]"}]
}
```

## 5. verification_report.md（渲染与一致性校验）

必含四段：导出结果（成功/失败+命令）、逐页检查（溢出/字体/裁切/页脚）、数字一致性（页面数字 vs source_index）、修复记录（改了什么、复检结果）。
