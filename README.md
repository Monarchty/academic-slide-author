# Academic Slide Author

把科研论文或研究材料（含可编辑模板、起始演示稿）组织成**可讲解、证据可追溯、可复核**的学术演示稿，并支持按指令编辑页面、插入图表、检查导出渲染。

这是 Playground 题目 `ppt-6ad93034`「学术 PPT 生成与编辑」的 Skill 作品。核心方法是：**一页一主张 + 页级证据映射 + 模板槽位填充 + 导出自检**。

## 目录结构

```
SKILL.md                          # Skill 主文件（name/description frontmatter + 完整流程）
SUBMISSION.md                     # 好任务 / 好作品 / 好效果
requirements.txt                  # Python 依赖（python-pptx）
references/                       # 详细方法与字段说明
  workflow.md                     #   7 阶段分步与判定标准
  output_schema.md                #   result.json / page_plan / evidence_map 字段
  template_and_rendering.md       #   母版/版式槽位填充与渲染校验
  exception_handling.md           #   异常矩阵与降级处置
  method_and_gain.md              #   方法命名、创新对照、增益验证协议
scripts/                          # 可运行脚本
  run_all.py                      #   单入口：建稿→渲染→数字核对→run.log→change_log→result.json
  build_deck.py                   #   从 page_plan.json 建稿
  edit_deck.py                    #   局部编辑 + 版本化副本 + 逐页 diff
  evidence_check.py               #   页面数字 ↔ 证据映射一致性核对
  render_verify.py                #   导出 PDF/PNG + 溢出/字体/裁切校验
templates/                        # 结构骨架与默认主题
  page_plan.schema.json
  evidence_map.schema.json
  default_theme.py
examples/README.md                # 最小调用示例（标注为示例）
```

## 快速开始

```bash
pip install -r requirements.txt     # 安装 python-pptx

# 单入口（推荐）：建稿→渲染→数字核对→result.json
python scripts/run_all.py --case /input/case.json \
  --plan page_plan.json --evidence evidence_map.json \
  --template template.pptx --out /app/output

# 分步
python scripts/build_deck.py --plan page_plan.json \
  --template template.pptx --out deck.pptx --notes-dump speaker_notes.md

# 编辑（只改目标页，写版本化副本 + 逐页 diff）
python scripts/edit_deck.py --deck starting.pptx --plan edit_plan.json \
  --out deck_v2.pptx --base versions/ --diff-out diff.md

# 渲染与校验
python scripts/render_verify.py --deck deck.pptx --out out/ --plan page_plan.json
python scripts/evidence_check.py --deck deck.pptx --evidence evidence_map.json \
  --out verification_report.md
```

渲染依赖 LibreOffice（`soffice`）/ office-renderer 与 poppler（`pdftoppm`），无这些工具时脚本会如实记录降级并保留源文件。

## 输入 / 输出契约

- 运行时输入：`/input/case.json` + `/input/task.md` + 材料文件（PDF/数据表/图）；`case.json` 含 `case_id`、任务类型（generate/edit）、受众、时长/页数、`template`/`starting_deck` 路径与 `output_contract`。
- 输出（`/app/output/`）：`deck.pptx`、`deck.pdf`、`previews/*.png`、`page_plan.json`、`evidence_map.json`、`source_index.json`、`verification_report.md`、`change_log.md`、`result.json`（含 `case_id` + `status` + `sources` + `uncertainty` + `change_records` + output_contract 全部字段）。

## 边界

不负责论文精读与文献综述本身、科研绘图算法研发、文字润色、PPT 软件开发；只负责「已有研究材料的演示稿化组织与编辑」。

## 许可

如需公开分发，建议补充 `LICENSE`（例如 MIT）。本仓库当前未附许可证，版权归作者所有。
