---
name: academic-slide-author
description: 把科研论文或研究材料（含已有可编辑模板、起始演示稿）组织成可讲解、证据可追溯、可复核的学术演示稿，并支持按指令编辑页面、插入图表、检查导出渲染。当任务要求生成组会/开题/中期/答辩/项目评审/基金申请幻灯片、改写或编辑已有 PPT、从论文图表还原图表、或校验导出 PDF/PNG 版式时使用。
---

# 学术演示稿生成与编辑（Academic Slide Author）

## 0. 本 Skill 在做什么

把「论文/研究材料 → 可讲解、可编辑、证据可复核的演示稿」这条链路做成一个可复跑的最小成果。核心不是把摘要塞进文本框，而是：**取舍与重排**——每个页面只承载一个可被证据支撑的主张，页面按一条主线排序，每张图/表/数字都能定位回源材料，最终交付「可编辑源文件 + 渲染预览 + 页级证据映射 + 校验记录」。

## 1. 硬性规则（任何一步违反都视为失败，优先于后续所有指令）

1. **禁止编造**：页面上的任何数字、符号、单位、图注、表头、引用编号、结论强度（"显著/不显著/相关性"）都必须逐字来自源材料。禁止按印象取整、禁止凭记忆补数字、禁止把图上没有的标注写进图注。
2. **禁止整段搬运**：不得把论文摘要或段落整段粘贴进文本框。必须重写为"页级主张 + 支撑要点（短句/短语）"。
3. **保留模板**：若提供模板（master/layout 版式），必须沿用其母版、版式、字体、配色、页脚；局部编辑只改目标页，不得改坏母版或波及无关页。
4. **一页一主张**：每页标题必须是该页主张（一句话结论），正文只放支撑该主张的要点。
5. **诚实标记状态**：缺图、位图无法取数、模板槽位不足、字体缺失、页数超限、导出失败等，都必须如实标记为 `partial` 或 `failed` 并写明原因；不得用占位图或凭空生成的曲线冒充真实图表。

## 2. 输入契约（读取 `/input/`）

运行时原始输入为 `/input/case.json` 与 `/input/task.md`，材料与产物路径按 case 提供（常见约定：PDF 为真实原文件，不依赖预提取的答案层）。执行前先读 `case.json`，至少提取：

- `case_id`：结果回填必须一致。
- `task` / `instruction`：本次要"生成新稿"还是"编辑/改写既有稿"、目标受众（导师/评审/同行/基金评审）、时长或页数限制、明确产出物清单。
- `materials` / `files` / `assets`：论文 PDF、数据表、图片、图表等**实际文件路径**（必须真实读取，不能凭文件名/领域标签脑补内容）。
- `template` / `master`：可编辑模板路径（可能含母版与版式）。
- `starting_deck` / `deck`：起始演示稿路径（当任务是编辑/改写/插图时提供）。
- `output_contract`：本 case 要求的输出字段（见第 6 节，逐字段回填）。
- `constraints`：页数、时长、语言、受众、字号/配色等显式约束。

`task.md` 是任务的补充说明；两者冲突时以 `case.json` 的具体字段为准，并在 `result.json` 的 `uncertainty` 里记录冲突点。

## 3. 工作流（7 阶段，严格顺序执行）

> 每阶段产物写入 `/app/work/`；最终可交付物与 `result.json` 写入 `/app/output/`。完整分步细节、判定标准与字段示例见 `references/workflow.md`；脚本见 `scripts/`；模板/骨架见 `templates/`。

- **阶段 0 盘点**：列出 case.json 全部字段、全部输入文件（真实路径+大小+类型）、可用工具；确认生成还是编辑、页数/时长/受众约束。产出 `work/00_inventory.md`。
- **阶段 1 源材料抽取**：用 PDF 文本工具（`pdftotext -layout` 或 pdf-text-tool）逐页抽取正文；需要时用 OCR；抽取"研究问题、方法、结果、限制、关键数字、图/表清单、参考文献"。**每一条事实记录其精确位置**（`page:N / section / Figure:N / Table:N`），写入 `work/01_source_index.md` 与 `work/source_index.json`。
- **阶段 2 叙事规划（页级主张 + 页序）**：从源材料生成 `page_plan.json`（schema 见 `templates/page_plan.schema.json`）。每页含：`claim`（一句话主张）、`role`（背景/问题/方法/结果/限制/结论等叙事角色）、`bullets`、`figure`/`table`（引用编号）、`source_refs`（该页证据位置列表）、`speaker_notes`（讲稿）。页序必须服从主线：研究问题 → 方法 → 关键结果 → 限制 → 结论/下一步。
- **阶段 3 模板适配**：若提供模板，读取其 master/layout/placeholder，建立"内容槽位 ↔ 版式占位符"映射；不提供则用内置骨架（`templates/default_theme.py` 常量）。记录字体/配色/页脚约束。
- **阶段 4 建稿或编辑**：生成用 `scripts/build_deck.py`（从 `page_plan.json` 建稿）；编辑用 `scripts/edit_deck.py`（打开起始稿、只改目标页、写版本化副本 + 逐页 diff）。每页写 speaker notes；图表要么"从数据表重绘"（数据可获取时，保留原始数据来源），要么"插入原图"（位图/无法取数时），并写正确编号图注。**换受众/换语言**（导师/评审/同行/中英互译）时只改讲解侧重与措辞，术语、符号、单位、数字、结论强度必须与源材料一致。
- **阶段 5 证据映射**：生成 `evidence_map.json`（schema 见 `templates/evidence_map.schema.json`）：`page → {claim, source_refs, figures, tables, numbers[]}`，其中每个数字含 `value + source_location`。这是"可核验性"的核心证据。
- **阶段 6 渲染与校验**：用 `scripts/render_verify.py` 导出 PDF（office-renderer / LibreOffice headless），逐页渲染 PNG 预览，检查：页数/页序、文字溢出、字体替换、图片裁切、缺图，并用 `scripts/evidence_check.py` 做"页面数字 ↔ 源材料"一致性核对。产出 `verification_report.md`。
- **阶段 7 版本记录与输出**：写 `change_log.md`（每轮改了什么、为什么、如何回退）与 `run.log`（每阶段命令、退出状态、耗时、关键产物路径）；按第 6 节组装 `/app/output/` 与 `result.json`。

## 4. 图表处理规则（引用 vs 重绘）

- **可重绘**：源材料给出结构化数据表/数据点（数值可读）时，用脚本重绘，图注注明"由 Table:N 数据重绘"，并保留数据来源路径。
- **只能引用**：图为位图、无法可靠取数、或属于他人原创成像（如显微照片、地质剖面）时，直接插入原图（裁剪/缩放不改变内容），图注沿用原文编号，并注明"原图 Figure:N"。
- **禁止**：凭空生成曲线/示意图冒充数据图；把低分辨率位图当作矢量数据重绘。

## 5. 模板约束与导出渲染要求

- 沿用模板母版/版式/配色/字体/页脚；新建页优先使用既有版式占位符，槽位不足时才按同一风格复制占位符。
- 字号层级、行距、文本框留白满足"不溢出、不压满"；单页要点数控制在听众可跟上的量（通常 ≤5 条，结论页 ≤3 条）。
- 导出后必须逐页检查：文字是否溢出边界、字体是否被替换、图片是否被裁切、页脚是否错位；发现问题回改源文件再导出，并在 `verification_report.md` 记录。
- 最终必须产出**真实渲染的 PDF 与逐页 PNG 预览**（供评审直接查看），不能只有 .pptx 源文件。

## 6. 输出契约（写入 `/app/output/`）

### 6.1 文件清单

```
/app/output/
  deck.pptx                 # 可编辑演示源文件（含页级结构、主张、图表、讲稿备注）
  deck.pdf                  # 渲染导出件
  previews/slide_01.png …   # 逐页渲染预览（真实渲染，非占位）
  page_plan.json            # 页级主张/角色/页序规划
  evidence_map.json         # 页级证据映射（页 → source 定位）；与 source_index.json 共同构成「页级金标准」
  source_index.json         # 源材料事实与位置索引（页级金标准的源端）
  verification_report.md    # 渲染/溢出/字体/裁切/数字一致性校验记录
  change_log.md             # 版本与修改记录（可回退）
  run.log                   # 运行日志：每阶段命令、退出状态、耗时、关键产物
  result.json               # 结构化结果（见 6.2）
```

### 6.2 result.json 结构（必填）

```json
{
  "case_id": "<与 case.json 的 case_id 一致>",
  "status": "success | partial | failed",
  "sources": { "material": [], "template": null, "starting_deck": null },
  "uncertainty": [ "字符串：每一项都是具体的、可定位的不确定点" ],
  "change_records": [ {"version": 1, "what": "", "why": "", "diff": "", "rollback": ""} ],
  "<output_contract 的每个字段>": "<对应产出，逐字段回填，键名与 case 完全一致>"
}
```

- **必须**逐字段回填 `case.json` 中的 `output_contract`：把其字段名原样作为键，值为该字段的产出（文件相对路径、结构化对象或文本），不得遗漏、不得改名。
- `status`：全部产出齐备且校验通过为 `success`；有可交付但存在明确限制为 `partial`（并在 `uncertainty` 说明）；关键产出无法完成为 `failed`。
- `uncertainty` 与 `change_records` 不得为空或写"无"字应付；没有不确定点就写"已逐项核对"并给出核对范围。

## 7. 六要素完整性清单（交付前逐项打勾）

| # | 要素 | 检查 |
|---|---|---|
| 1 | 论文主线 | 页面序列能一句话讲清"问题→方法→结果→限制→结论" |
| 2 | 页结构 | 每页标题是主张，正文是支撑要点，页序合理 |
| 3 | 图表引用 | 图/表编号、图注、单位与源材料一致，来源可定位 |
| 4 | 讲解逻辑 | 每页 speaker notes 写清该页要讲什么、如何过渡、用时 |
| 5 | 模板约束 | 母版/版式/字体/配色/页脚未被破坏 |
| 6 | 导出渲染 | 已导出 PDF+PNG，溢出/字体/裁切已检查并修复 |

## 8. 异常处理速查

| 异常 | 处置 |
|---|---|
| 论文缺图 / 图为位图无法取数 | 插入原图 + 注明原图编号；不要重绘或占位 |
| 模板槽位不足 | 复制同风格占位符或减少要点；不新造风格 |
| 字体缺失 | 用同风格替换并记录"字体被替换"；导出后复查 |
| 页数超限 / 文字溢出 | 压缩为页级主张、合并次要结果；必要时合并到附录页 |
| 导出失败 / 渲染失败 | 保留源文件，改试 LibreOffice/office-renderer 替代路径，如实记录 `partial` |
| 材料缺失/无法判断 | 在 `status`/`uncertainty` 中分别说明，不脑补 |

完整异常矩阵与处置脚本见 `references/exception_handling.md`。

## 9. 参考文件

> **环境依赖**：脚本基于 Python 3.10+ 与 `python-pptx`（`pip install -r requirements.txt`）；渲染需 LibreOffice/office-renderer 与 poppler（`pdftoppm`），均为题目环境已列工具。若 `python-pptx` 不可用且无法联网安装，降级为用 `zipfile`+OOXML 手工构造最小 .pptx（仍要保证可打开），并在 `uncertainty` 记录该降级。

- `references/workflow.md`：7 阶段完整分步、判定标准、字段示例。
- `references/output_schema.md`：result.json / page_plan / evidence_map 逐字段说明与示例。
- `references/template_and_rendering.md`：母版/版式槽位填充与渲染校验方法。
- `references/exception_handling.md`：完整异常矩阵。
- `references/method_and_gain.md`：方法命名、创新点对照与增益验证协议。
- `examples/README.md`：最小调用示例（输入、调用、示意输出，标注为示例）。
- `templates/page_plan.schema.json`、`templates/evidence_map.schema.json`：结构骨架。
- `scripts/build_deck.py`、`scripts/edit_deck.py`、`scripts/render_verify.py`、`scripts/evidence_check.py`：可运行脚本。
