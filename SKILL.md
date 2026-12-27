---
name: academic-slide-author
description: 把科研论文或研究材料（可含模板与起始演示稿）做成可讲解、证据可追溯、可复核的学术演示稿，并支持按指令编辑页面、插入图表、检查导出渲染。当任务要求生成组会/开题/答辩/评审/基金汇报幻灯片，或改写已有 PPT、从论文图表还原图表、校验导出 PDF/PNG 版式时使用。
---

# 学术演示稿生成与编辑（Academic Slide Author）

> 本 Skill 被安装在 `/skills/weekly-skill`。执行时工作目录在 `/app/work`，最终产物写入 `/app/output`。
> 脚本绝对路径：`/skills/weekly-skill/scripts/*.py`。运行前先 `cd /skills/weekly-skill`。

## 0. 你要交付什么（/app/output/）

```
deck.pptx             # 可编辑演示稿：每页标题=主张，正文=要点，含讲稿备注
deck.pdf              # 渲染导出件（能渲染则必须）
previews/slide-01.png # 逐页预览（能渲染则必须）
page_plan.json        # 页级规划：claim/role/bullets/figure/source_refs/speaker_notes
evidence_map.json     # 页级证据映射：每页数字/图/表 → 源材料精确位置（页级金标准）
source.md             # 源材料事实索引（研究问题/方法/结果/限制/数字原文+位置）
verification_report.md# 六要素清单 + 渲染/数字校验结果
change_log.md         # 每轮改动与回退
run.log               # 各命令、退出码、耗时、产物路径
result.json           # case_id + status + sources + uncertainty + change_records + output_contract 全部字段
```

**优先级**：`deck.pptx` + `evidence_map.json` + `result.json` 是必须；渲染/预览若工具缺失则诚实降级为 `partial`。

## 1. 铁律（违反任何一条即失败）

1. **数字逐字**：页面每个数字/单位/统计量/结论强度必须逐字来自源材料原文。找不到就写 `NOT_FOUND`，**禁止**取整、凭印象补数、编造。
2. **一页一主张**：每页标题是该页主张（一句话），正文只放支撑要点（短句/短语 ≤5 条），**禁止**整段复制论文。
3. **保留模板**：沿用模板母版/版式/字体/配色/页脚；编辑只改目标页，不改母版与无关页。
4. **图表分级**：数值可读→按数据表重绘并注明"由 Table:N 重绘"；位图/无法取数→插原图并注明"原图 Figure:N"；**禁止**占位图或凭空画曲线。
5. **诚实状态**：缺图/位图不可取数/槽位不足/字体缺失/页数超限/导出失败，如实写进 `status`/`uncertainty`，不得伪造。

## 2. 第一步：读输入（/input/）

读 `/input/case.json`（与 `/input/task.md`），提取并记录：
`case_id`、任务类型（generate=新建 / edit=改既有稿）、`audience`、`time_minutes`/`target_slides`、`materials`（**真实文件路径**）、`template`、`starting_deck`、`output_contract`（第 6 步要逐字段回填）、`constraints`。
**必须真实读取材料文件**（PDF 用文本抽取/OCR），不得按文件名或领域标签脑补内容。

## 3. 第二步：抽取源材料 → source.md

对每个 PDF：`pdftotext -layout <pdf> <txt>`（乱码/扫描件改用 OCR）。
抽取出：研究问题、方法要点、关键结果（每个数字+单位+统计量）、限制、图清单（编号+图注）、表清单（编号+表题+关键值）、被引参考文献。**每条事实记精确位置**（`page:N / Figure:N / Table:N / section`），写入 `/app/work/source.md`。日后要写进页面的每个数字，都能在此找到逐字原文+位置。

## 4. 第三步：写 page_plan.json 与 evidence_map.json

`page_plan.json`（写到 /app/work/）：
```json
{"main_line":"问题→方法→结果→限制→结论","audience":"导师","time_minutes":15,"target_slides":12,
 "pages":[{"index":1,"claim":"一句话主张","role":"problem|method|result|limitation|conclusion",
   "bullets":["要点"],"figure":null,"table":null,
   "source_refs":[{"type":"page|figure|table|section","ref":"p.3"}],
   "speaker_notes":"本页讲什么、如何过渡、用时"}]}
```
页序=主线：问题→方法→关键结果（重要结果单独成页）→限制→结论。超页数时删次要结果/合并方法/结论前移。

`evidence_map.json`（每页）：
```json
{"page":1,"claim":"...","role":"...","source_refs":[{"type":"figure","ref":"Figure 3"}],
 "figures":["Figure 3"],"tables":[],
 "numbers":[{"value":"0.032","unit":"g/mL","source_location":"p.5 Fig.3 caption","verbatim":"0.032 g/mL"}]}
```
`value` 必须等于 `verbatim`（逐字）。每个 claim 至少一个 `source_refs`。

## 5. 第四步：跑脚本生成与渲染

**推荐：一条命令跑完（建稿→渲染→数字核对→run.log→change_log→result.json）**

```bash
cd /skills/weekly-skill
python scripts/run_all.py --case /input/case.json \
  --plan /app/work/page_plan.json --evidence /app/work/evidence_map.json \
  --source /app/work/source.md [--template <template>] \
  [--figure-map figmap.json --table-map tablemap.json] --out /app/output
# 编辑场景（有 starting_deck）加：--edit --deck <starting_deck>
```

分步执行（调试/兜底用）：

```bash
cd /skills/weekly-skill
# 若 python-pptx 缺失：pip install python-pptx（requirements.txt）
python scripts/build_deck.py --plan /app/work/page_plan.json \
  --template <template> --figure-map figmap.json --table-map tablemap.json \
  --out /app/output/deck.pptx --notes-dump /app/output/speaker_notes.md
# 编辑场景（有 starting_deck）：
python scripts/edit_deck.py --deck <starting_deck> --plan edit_plan.json \
  --out /app/output/deck.pptx --base /app/work/versions --diff-out /app/work/diff.md
# 渲染（office-renderer/soffice/libreoffice 自动降级尝试）：
python scripts/render_verify.py --deck /app/output/deck.pptx --out /app/output/ \
  --plan /app/work/page_plan.json
# 数字一致性核对：
python scripts/evidence_check.py --deck /app/output/deck.pptx \
  --evidence /app/work/evidence_map.json --out /app/output/verification_report.md
```
渲染失败就保留源文件、如实记录 `partial`，不要伪造预览。`run_all.py` 会自动写 `result.json`；若分步执行，则按第 6 步手工写 `result.json`。

## 6. 第五步：写 result.json

```json
{"case_id":"<与 case.json 一致>","status":"success|partial|failed",
 "sources":{"material":[],"template":null,"starting_deck":null},
 "uncertainty":["可定位的具体不确定点"],"change_records":[{"version":1,"what":"","why":"","diff":"","rollback":""}],
 "<output_contract 每个字段>":"<对应产出路径/对象>"}
```
**必须**把 case.json 里 `output_contract` 的字段名**原样**作为键，值填对应产物（`deck.pptx`、`deck.pdf`、`previews/`、`page_plan.json`、`evidence_map.json`、`verification_report.md` 等相对 `/app/output/` 的路径）。不得改名、不得遗漏。`uncertainty` 无不确定点就写"已逐项核对"并给范围。

## 7. 六要素清单（写进 verification_report.md，逐项 PASS/FAIL）

1. 论文主线：页序一句话讲清问题→方法→结果→限制→结论
2. 页结构：每页标题是主张、正文是要点、页序合理
3. 图表引用：编号/图注/单位与源材料一致、来源可定位
4. 讲解逻辑：每页 speaker notes 写清讲什么/过渡/用时
5. 模板约束：母版/版式/字体/配色/页脚未被破坏
6. 导出渲染：已导出 PDF+PNG，溢出/字体/裁切已检查并修复（或如实降级）

## 8. 异常与降级

| 异常 | 处置 |
|---|---|
| 论文缺图 / 图为位图 | 插原图注明原图编号；不重绘不占位 |
| 模板槽位不足 | 复制同风格占位符或减要点；不新造风格 |
| 字体缺失 | 同风格替换并记录；导出复查 |
| 页数超限/溢出 | 压缩要点、合并次要结果、结论前移 |
| 导出失败 | 保留源文件，降级尝试其它渲染器，记录 partial |
| 材料缺失/无法判断 | status/uncertainty 分别说明，不脑补 |

完整异常矩阵见 `references/exception_handling.md`。

## 9. 脚本与参考

- `scripts/build_deck.py` `scripts/edit_deck.py` `scripts/evidence_check.py` `scripts/render_verify.py`（可运行）
- `templates/page_plan.schema.json` `templates/evidence_map.schema.json`（结构）
- `references/workflow.md`（分步细节）`references/output_schema.md`（字段）`references/template_and_rendering.md`（渲染）`references/exception_handling.md`（异常）`references/method_and_gain.md`（方法对照）
- `examples/README.md`（最小调用示例，标注为示例）
