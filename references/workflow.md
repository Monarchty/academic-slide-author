# 工作流详细分步（7 阶段）

> 本文是 `SKILL.md` 第 3 节的展开。阶段顺序不可跳；但若 case 为"纯编辑"（提供 starting_deck 且无全新建稿需求），阶段 2/3 简化为"读取起始稿现状 + 定位待改页"。

## 阶段 0：盘点输入

执行：

1. 读取 `/input/case.json`，打印全部键值（原样，不重命名）。
2. 列出 `/input/` 与 case.json 中 `materials`/`assets` 指向的所有文件：真实路径、大小、扩展名。
3. 判定任务类型：
   - `generate`：无 starting_deck，从材料+模板建新稿。
   - `edit`：有 starting_deck，要求按指令改内容/插图表/换受众/换语言。
   - `mixed`：有起始稿但需大量重排或新增页。
4. 提取硬约束：页数上限、时长、受众、语言、字号/配色/页脚要求。
5. 产出 `work/00_inventory.md`，列出以上四点 + 可用工具清单（pdf-text、ocr、office-renderer、scientific-python、font-discovery、browser-automation 等）。

判定标准：inventory 必须能回答"我要交付什么、给谁看、多少页、用什么建"。

## 阶段 1：源材料抽取

执行：

1. 对每个 PDF：`pdftotext -layout <pdf> <txt>`（或用 pdf-text-tool）；若正文抽取为乱码/扫描件，改用 OCR 工具。**读实际文件，不要按文件名或领域标签假设内容。**
2. 结构化抽取，逐条记录到 `work/source_index.json`：
   - `research_question`：研究问题（原文句 + 位置）
   - `method`：方法要点（原文句/短语 + 位置）
   - `results`：关键结果（每个含精确数字、单位、统计量 + 位置）
   - `limitations`：限制/假设
   - `figures`：图清单（编号、图注原文、所在页）
   - `tables`：表清单（编号、表题、关键数值、所在页）
   - `references`：被正文引用的关键参考文献（作者+年+编号，按需）
   - `numbers`：所有出现在页面的数字及其**精确原文**（禁止改写、禁止取整）
3. 写 `work/01_source_index.md`（人类可读版）。

判定标准：任何日后会写进幻灯片的数字，都能在 `source_index.json` 里找到**逐字原文 + 位置**。

## 阶段 2：叙事规划（页级主张 + 页序）

执行：

1. 从源材料提炼「一句话主线」：`main_line = "问题X → 用方法Y → 得到结果Z → 限制L → 结论C"`。
2. 生成 `page_plan.json`（符合 `templates/page_plan.schema.json`），字段：
   - `main_line`、`audience`、`time_minutes`、`target_slides`
   - `pages[]`：
     - `index`、`claim`（一句话主张）、`role`（`background|problem|gap|method|result|limitation|conclusion|outlook` 等）
     - `bullets[]`（每条为短句/短语，含关键数字时用精确原文）
     - `figure`/`table`（引用编号，可空）
     - `source_refs[]`（本页证据位置，如 `{"type":"page","ref":"p.5"}`、`{"type":"figure","ref":"Figure 3"}`、`{"type":"table","ref":"Table 2"}`）
     - `speaker_notes`（讲稿：本页讲什么、如何过渡、预计用时）
3. 页序规则：先问题/背景 → 方法 → 关键结果（最重要的结果单独成页）→ 限制 → 结论/下一步；次要结果合并或放入附录页（附录页不计入正篇页数则注明）。
4. 页数控制：超过 `target_slides` 时按"删次要结果、合并方法、结论前移"的顺序压缩，保留主线完整。

判定标准：把每页 `claim` 顺序读一遍，即等于 `main_line`；每页只承载一个主张。

## 阶段 3：模板适配

执行：

1. 若有 `template`（.pptx / .potx）：
   - 用 `python-pptx` 读取 `slide_masters`、`slide_layouts`、各 layout 的 `placeholders`（idx、type、位置、默认字体）。
   - 建立槽位映射：`内容类型(标题/正文/图/表/页脚) ↔ layout + placeholder idx`。
   - 记录主题字体、配色、页脚文案，写入 `work/03_template_map.json`。
2. 若只有起始稿（编辑场景）：把起始稿当作模板约束来源，读取其母版/版式/配色；只允许改目标页内容，不新建风格。
3. 若无模板：使用 `templates/default_theme.py` 的内置学术风常量（无衬线标题 + 正文字体、克制配色、页脚页码）。

判定标准：任何新页都必须落在既有版式占位符内，或由既有占位符复制而来；不凭空新造版式。

## 阶段 4：建稿或编辑

### 4a 建稿（generate）

用 `scripts/build_deck.py`：

```bash
python scripts/build_deck.py --plan page_plan.json --template template.pptx \
  --assets /input/materials --out /app/output/deck.pptx \
  --notes-dump /app/output/speaker_notes.md
```

脚本行为：按 page_plan 逐页选择版式、填 title/bullets、插入图/表（数据表重绘 or 原图）、写 speaker notes、写页脚；不覆盖母版默认。

### 4b 编辑（edit）

用 `scripts/edit_deck.py`：

```bash
python scripts/edit_deck.py --deck starting.pptx --plan edit_plan.json \
  --out /app/output/deck.pptx --base /app/work/versions/
```

脚本行为：打开起始稿 → 按 `edit_plan.json` 定位目标页（按页码或标题匹配）→ 只改目标页的标题/要点/图/备注 → 写版本化副本 → 生成 `change_log.md` 的 diff 条目。**不 touch 其他页与母版。**

### 图/表插入

- 重绘：`scripts/render_verify.py` 配套的 `plot_*` 辅助函数（见脚本内注释），或直接用 matplotlib 从数据表画，图注写"由 Table:N 重绘"。
- 引用原图：python-pptx `add_picture(原图路径)`，按版面等比缩放，不裁切内容。

判定标准：打开 `deck.pptx` 可见每页 title/bullets/图表/备注齐全，版式与模板一致。

## 阶段 5：证据映射

用 `scripts/evidence_check.py --build` 或手工生成 `evidence_map.json`（符合 `templates/evidence_map.schema.json`）：

```json
{
  "main_line": "...",
  "pages": [
    {
      "page": 1,
      "claim": "...",
      "role": "problem",
      "source_refs": [{"type":"page","ref":"p.1"}],
      "figures": ["Figure 1"],
      "tables": [],
      "numbers": [
        {"value": "0.032", "unit": "g/mL", "source_location": "p.5, Figure 3 caption", "verbatim": "0.032 g/mL"}
      ]
    }
  ]
}
```

规则：`numbers[].value` 必须等于 `verbatim`（逐字），否则为编造；每个 claim 至少一个 `source_refs`。

判定标准：他人仅凭 `evidence_map.json` + 源材料，就能逐页复核每个数字与每张图。

## 阶段 6：渲染与校验

用 `scripts/render_verify.py`：

```bash
python scripts/render_verify.py --deck /app/output/deck.pptx --out /app/output/ \
  --renderer soffice   # 或 --renderer office-renderer / libreoffice
python scripts/evidence_check.py --deck /app/output/deck.pptx \
  --evidence evidence_map.json --source source_index.json --out verification_report.md
```

检查项：

1. 导出 PDF 成功、页数与 page_plan 一致、页序正确。
2. 逐页渲染 PNG，肉眼/脚本检查文字溢出边界、图片裁切、字体替换、页脚错位。
3. `evidence_check.py` 比对页面文本中的数字与 `source_index.json` 的逐字原文，列出不一致（=疑似编造/取整）。
4. 发现问题 → 回改 `page_plan.json` 或 deck → 重新导出，直到通过或明确记为 `partial`。

判定标准：`verification_report.md` 含"导出成功/失败、逐页检查结果、数字一致性结果、修复记录"。

## 阶段 7：版本记录与输出

1. 写 `change_log.md`：每轮 `version / what / why / diff / rollback`（回退方式=上一版本文件路径或逆向操作）；写 `run.log`：每阶段命令、退出状态、耗时、关键产物路径。
2. 组装 `/app/output/`（见 SKILL.md 第 6 节），把中间证据从 `/app/work/` 复制必要项到 `/app/output/`（`source_index.json`、`page_plan.json`、`evidence_map.json`）。
3. 写 `result.json`：`case_id` + `status` + `sources` + `uncertainty` + `change_records` + output_contract 全部字段。
4. 自查：SKILL.md 第 7 节六要素逐项打勾；`result.json` 是合法 JSON；无账号凭证/API Key 写入。

判定标准：评审仅凭 `/app/output/` 即可复跑并逐项复核，无需再翻过程临时文件。
