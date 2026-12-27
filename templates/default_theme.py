# 内置学术风主题常量（无模板时的回退样式）。
# 供 scripts/build_deck.py 引用；不覆盖用户提供的模板。
"""Default academic theme constants for the slide-author skill.

Used only when no template PPTX is provided. Colors are muted, fonts are
cross-platform safe (fall back to a generic sans/serif family name).
"""

TITLE_FONT = "Arial"            # 无衬线标题
BODY_FONT = "Arial"             # 正文
NOTE_FONT = "Arial"             # 讲稿备注
FOOTER_FONT = "Arial"

# 配色：深蓝标题 / 深灰正文 / 浅灰背景 / 克制强调色
COLOR_TITLE = "1F3864"          # RGB 31,56,100
COLOR_BODY = "333333"
COLOR_BACKGROUND = "FFFFFF"
COLOR_ACCENT = "2E74B5"         # 强调（图/表编号、要点引导符）
COLOR_FOOTER = "808080"
COLOR_MUTED = "595959"

# 字号（pt）
TITLE_SIZE = 28
BODY_SIZE = 18
BULLET_SIZE = 18
CAPTION_SIZE = 12
FOOTER_SIZE = 10
NOTE_SIZE = 12

# 版式比例（相对页面宽高），用于新建文本框时的几何
GEOMETRY = {
    "title_box": (0.5, 0.3, 9.0, 0.9),    # left, top, width, height (inches)
    "body_box": (0.5, 1.4, 9.0, 5.0),
    "figure_box": (4.0, 2.2, 5.5, 4.0),
    "caption_box": (0.5, 6.3, 9.0, 0.5),
    "footer_box": (0.5, 7.1, 9.0, 0.3),
}

SLIDE_WIDTH_IN = 10.0
SLIDE_HEIGHT_IN = 7.5
