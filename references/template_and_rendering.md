# 模板约束与导出渲染方法

## 1. 母版/版式槽位填充（python-pptx）

读取模板并建立槽位映射：

```python
from pptx import Presentation
from pptx.util import Emu

prs = Presentation("template.pptx")
for i, layout in enumerate(prs.slide_layouts):
    for ph in layout.placeholders:
        print(i, layout.name, ph.placeholder_format.idx, ph.placeholder_format.type,
              ph.name, Emu(ph.left).inches, Emu(ph.top).inches,
              Emu(ph.width).inches, Emu(ph.height).inches)
```

槽位映射规则：

1. 标题/正文优先用 `TITLE`、`BODY`（`idx 0/1`）占位符；图/表优先用 `PICTURE`/`TABLE` 占位符；页脚用 `FOOTER`/`SLIDE_NUMBER`。
2. 用 `slide.shapes.clone_placeholder` 或复制既有占位符的几何与样式来增补槽位，不新造风格。
3. 填充文字用 `text_frame.text` 或逐段 `add_paragraph`，**不重置**占位符的默认字体/字号/颜色；只在 case 明确要求时才改字号，且只改本页。
4. 主题字体/配色：从 `prs.slide_masters[0].theme` 或布局继承，不硬编码一套全局配色覆盖模板。

## 2. 编辑既有稿的定位与局部修改

1. 定位目标页：优先按 `edit_plan.json` 给出的页码；页码不可靠时按标题文本模糊匹配（唯一匹配才用）。
2. 只改目标页的 shape：按 `shape.name` 或占位符 idx 找到目标文本框/图框，替换其文本或图片；不改 `slide_masters`、不改 `slide_layouts`、不改其他页。
3. 版本化：每次编辑写 `versions/vN/deck.pptx`；`change_log.md` 记录 diff（哪页、哪个 shape、旧值→新值）。

## 3. 导出渲染

渲染命令（按可用性降级尝试）：

```bash
# 首选 office-renderer 工具（题目环境提供）
office-renderer --in deck.pptx --out deck.pdf
# 或 LibreOffice headless
soffice --headless --convert-to pdf --outdir /app/output deck.pptx
# 或 libreoffice
libreoffice --headless --convert-to pdf --outdir /app/output deck.pptx
```

逐页 PNG：

```bash
pdftoppm -png -r 120 deck.pdf previews/slide
# 得到 previews/slide-01.png, slide-02.png, ...
```

## 4. 校验清单（脚本化，见 scripts/render_verify.py）

1. **页数/页序**：PDF 页数 == page_plan 页数；第一页标题与 page_plan[0].claim 一致。
2. **文字溢出**：对每页每个文本框，比较"文本渲染后高度估算 vs 文本框高度"（脚本用字符数×行高估算，并提示肉眼复核）；`auto_size`/`word_wrap` 设对。
3. **字体替换**：导出前后字体名比对（font-discovery 工具）；不一致即记录"字体 X 被替换为 Y"。
4. **图片裁切**：图片插入时 `width/height` 保持原图宽高比（等比缩放）；渲染 PNG 中图框边界无内容被截。
5. **页脚/母版**：页脚文案、页码、配色与模板一致。

## 5. 数字一致性核对（scripts/evidence_check.py）

把页面文本（从 PPTX 各 shape 提取 + PDF 抽取文本）中的数字，与 `evidence_map.json` 的 `numbers[].verbatim` 比对：

- 页面数字 ∈ evidence_map 且逐字一致 → PASS。
- 页面出现但不在 evidence_map 中 → WARN（可能漏映射，需补来源）。
- evidence_map 要求出现但页面缺失 → FAIL（漏填关键数字）。
- 数字值一致但格式被改写（如 0.032 → 0.03）→ FAIL（取整/编造）。

输出到 `verification_report.md` 的"数字一致性"段。
