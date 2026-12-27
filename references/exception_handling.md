# 异常处理矩阵

> 原则：**识别 → 降级 → 记录 → 如实标记 status**。任何异常都不得用编造内容掩盖。

| # | 异常 | 识别方法 | 处置 | 结果状态 |
|---|---|---|---|---|
| 1 | 论文缺图 / 无图表 | 源材料无 Figure/Table；或图表文件路径缺失 | 不造图；页面只放结论与要点；在 evidence_map 标注"无图"；uncertainty 说明 | success（若 case 不要求图）或 partial |
| 2 | 图为位图无法取数 | 图片无内嵌数据、OCR 无法稳定读值 | 按原图引用，图注沿用原文编号，注明"原图 Figure:N"；不重绘 | partial（uncertainty 说明无法取数） |
| 3 | 数据表可重绘 | 表有结构化数值 | 用脚本重绘，图注注明"由 Table:N 数据重绘"并留数据来源 | success |
| 4 | 模板槽位不足 | 需要的占位符类型不存在 | 复制同风格占位符；仍不足则减少要点/合并页；不新造风格 | success 或 partial |
| 5 | 字体缺失 | font-discovery 报缺失 | 用同风格替换字体并记录；导出后复查是否因替换溢出 | partial（uncertainty 说明字体替换） |
| 6 | 页数超限 | page_plan 页数 > target_slides | 删次要结果 → 合并方法 → 结论前移；附录页不计正篇则注明 | success |
| 7 | 文字溢出边界 | 渲染 PNG 文字超出文本框/页面 | 缩短要点为短语、调大文本框或减字号（仅本页）、拆页 | 回改后 success |
| 8 | 导出/渲染失败 | PDF 未生成或 0 页 | 降级尝试 office-renderer→soffice→libreoffice；仍失败保留源文件并如实记录 | partial 或 failed |
| 9 | 材料缺失/无法判断 | 输入路径不存在或内容无法解析 | 在 status/uncertainty 分别说明"缺失"与"无法判断"，不脑补 | partial 或 failed |
| 10 | PDF 为扫描件/乱码 | pdftotext 输出乱码或空 | 改用 OCR 工具；OCR 仍不可靠则只抽取图与可读部分，uncertainty 说明 | partial |
| 11 | 起始稿页定位失败 | 标题/页码都匹配不到目标页 | 不硬改；在 change_log 记录"未定位到页 X"，保留起始稿 | partial |
| 12 | 受众/语言切换 | case 要求换受众或语言 | 术语与符号沿用源材料原文，只改讲解侧重与措辞；不改变数字 | success |

## 处置通用步骤

1. 记录异常到 `work/99_exceptions.md`（异常类型、触发位置、处置、最终状态）。
2. 实施降级处置。
3. 在 `result.json.uncertainty` 写入可定位说明；若关键产出缺失，`status` 降为 `failed`。
4. 在 `change_log.md` 记录本轮"为什么这样降级"。

## 不适用/边界（明确声明）

本 Skill **不负责**：论文精读与文献综述本身、科研绘图的数据可视化算法研发、学术写作的文字润色、PPT 软件的二次开发。它负责的是"已有研究材料的演示稿化组织与编辑"。当任务超出此边界（例如要求新跑实验、新推导公式、重写论文）时，在 `result.json.uncertainty` 中声明不在范围并给出最小可行处置。
