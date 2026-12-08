"""Build the electronic letterhead template and the fictional sample letter (.docx)."""
from __future__ import annotations

import zipfile
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt, RGBColor
from lxml import etree

from brandkit import ROOT, TOKENS

OUT = ROOT / "out"
ASSETS = OUT / "assets"

WORDMARK_PNG = ASSETS / "wordmark-600dpi.png"
MARK_PNG = ASSETS / "mark-600dpi.png"

FONT_TABLE_FALLBACKS = {
    "Microsoft YaHei": "PingFang SC",
    "SimSun": "Songti SC",
    "Arial": "Helvetica",
    "Times New Roman": "Liberation Serif",
}

INK = TOKENS["colors"]["ink"].lstrip("#")
INK_SOFT = TOKENS["colors"]["ink_soft"].lstrip("#")
GOLD = TOKENS["colors"]["gold"].lstrip("#")
RULE = TOKENS["colors"]["rule"].lstrip("#")

# Successor list so w:pBdr is inserted at its schema position inside w:pPr.
_PPR_AFTER_BDR = (
    "w:shd", "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap",
    "w:overflowPunct", "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN",
    "w:bidi", "w:adjustRightInd", "w:snapToGrid", "w:spacing", "w:ind",
    "w:contextualSpacing", "w:mirrorIndents", "w:suppressOverlap", "w:jc",
    "w:textDirection", "w:textAlignment", "w:textboxTightWrap", "w:outlineLvl",
    "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange",
)


def _set_rfonts(rpr, cjk: str, latin: str) -> None:
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), latin)
    rfonts.set(qn("w:hAnsi"), latin)
    rfonts.set(qn("w:eastAsia"), cjk)
    rfonts.set(qn("w:cs"), latin)


def _style_fonts(style, cjk: str, latin: str, size_pt: float | None = None, bold: bool | None = None, color_hex: str | None = None) -> None:
    style.font.name = latin
    if size_pt is not None:
        style.font.size = Pt(size_pt)
    if bold is not None:
        style.font.bold = bold
    if color_hex:
        style.font.color.rgb = RGBColor.from_string(color_hex)
    _set_rfonts(style.element.get_or_add_rPr(), cjk, latin)


def _run_fonts(run, cjk: str, latin: str, size_pt: float, bold: bool = False, color_hex: str | None = None) -> None:
    run.font.name = latin
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    if color_hex:
        run.font.color.rgb = RGBColor.from_string(color_hex)
    _set_rfonts(run._element.get_or_add_rPr(), cjk, latin)


def _paragraph_border(paragraph, edge: str = "bottom", color_hex: str = RULE, size_eighths: int = 4, space_pt: int = 4) -> None:
    ppr = paragraph._p.get_or_add_pPr()
    border = OxmlElement("w:pBdr")
    line = OxmlElement("w:" + edge)
    line.set(qn("w:val"), "single")
    line.set(qn("w:sz"), str(size_eighths))
    line.set(qn("w:space"), str(space_pt))
    line.set(qn("w:color"), color_hex)
    border.append(line)
    ppr.insert_element_before(border, *_PPR_AFTER_BDR)


def _add_field(paragraph, instruction: str, cached_text: str, cjk: str, latin: str, size_pt: float, color_hex: str) -> None:
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " " + instruction + " "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = cached_text
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for element in (begin, instr, separate, text, end):
        run._element.append(element)
    _run_fonts(run, cjk, latin, size_pt, color_hex=color_hex)


def _new_document() -> Document:
    document = Document()
    section = document.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.top_margin = Mm(32)
    section.bottom_margin = Mm(22)
    section.left_margin = Mm(20)
    section.right_margin = Mm(20)
    section.header_distance = Mm(12)
    section.footer_distance = Mm(13)
    section.different_first_page_header_footer = True

    normal = document.styles["Normal"]
    _style_fonts(normal, "SimSun", "Times New Roman", 12.0)

    body = document.styles.add_style("正文", WD_STYLE_TYPE.PARAGRAPH)
    body.base_style = normal
    _style_fonts(body, "SimSun", "Times New Roman", 12.0)
    body.paragraph_format.line_spacing = 1.5
    body.paragraph_format.space_after = Pt(6)
    body.paragraph_format.first_line_indent = Pt(24)
    body.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    heading = document.styles.add_style("标题", WD_STYLE_TYPE.PARAGRAPH)
    heading.base_style = normal
    _style_fonts(heading, "Microsoft YaHei", "Arial", 16.0, bold=True, color_hex=INK)
    heading.paragraph_format.space_before = Pt(0)
    heading.paragraph_format.space_after = Pt(12)
    heading.paragraph_format.line_spacing = 1.2
    heading.paragraph_format.keep_with_next = True

    subheading = document.styles.add_style("小标题", WD_STYLE_TYPE.PARAGRAPH)
    subheading.base_style = normal
    _style_fonts(subheading, "Microsoft YaHei", "Arial", 13.0, bold=True, color_hex=INK)
    subheading.paragraph_format.space_before = Pt(10)
    subheading.paragraph_format.space_after = Pt(6)
    subheading.paragraph_format.keep_with_next = True

    signature = document.styles.add_style("落款", WD_STYLE_TYPE.PARAGRAPH)
    signature.base_style = normal
    _style_fonts(signature, "SimSun", "Times New Roman", 12.0)
    signature.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    signature.paragraph_format.space_before = Pt(18)
    signature.paragraph_format.space_after = Pt(0)
    signature.paragraph_format.line_spacing = 1.5

    _build_first_header(section)
    _build_continuation_header(section)
    _build_first_footer(section)
    _build_continuation_footer(section)
    return document


def _header_base(paragraph) -> None:
    paragraph.style = "Normal"
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.0


def _build_first_header(section) -> None:
    header = section.first_page_header
    header.is_linked_to_previous = False
    paragraph = header.paragraphs[0]
    _header_base(paragraph)
    run = paragraph.add_run()
    run.add_picture(str(WORDMARK_PNG), width=Cm(6.0))
    _paragraph_border(paragraph, "bottom", color_hex=RULE, size_eighths=4, space_pt=6)


def _build_continuation_header(section) -> None:
    header = section.header
    header.is_linked_to_previous = False
    paragraph = header.paragraphs[0]
    _header_base(paragraph)
    paragraph.paragraph_format.tab_stops.add_tab_stop(Mm(170), WD_TAB_ALIGNMENT.RIGHT)
    run = paragraph.add_run()
    run.add_picture(str(MARK_PNG), width=Cm(0.9))
    run = paragraph.add_run("\t第 ")
    _run_fonts(run, "Microsoft YaHei", "Arial", 8.5, color_hex=INK_SOFT)
    _add_field(paragraph, "PAGE", "2", "Microsoft YaHei", "Arial", 8.5, INK_SOFT)
    run = paragraph.add_run(" 页 / 共 ")
    _run_fonts(run, "Microsoft YaHei", "Arial", 8.5, color_hex=INK_SOFT)
    _add_field(paragraph, "NUMPAGES", "2", "Microsoft YaHei", "Arial", 8.5, INK_SOFT)
    run = paragraph.add_run(" 页")
    _run_fonts(run, "Microsoft YaHei", "Arial", 8.5, color_hex=INK_SOFT)
    _paragraph_border(paragraph, "bottom", color_hex=RULE, size_eighths=4, space_pt=6)


def _build_first_footer(section) -> None:
    footer = section.first_page_footer
    footer.is_linked_to_previous = False
    contacts = TOKENS["contacts"]
    line = (
        contacts["address"]
        + "  ·  电话 "
        + contacts["phone"]
        + "  ·  "
        + contacts["email"]
        + "  ·  "
        + contacts["site"]
    )
    first = footer.paragraphs[0]
    _header_base(first)
    run = first.add_run(line)
    _run_fonts(run, "SimSun", "Times New Roman", 8.0, color_hex=INK_SOFT)
    _paragraph_border(first, "top", color_hex=RULE, size_eighths=4, space_pt=4)
    second = footer.add_paragraph()
    _header_base(second)
    second.paragraph_format.space_before = Pt(2)
    run = second.add_run("M E M B E R   S P A C E   P L A T F O R M")
    _run_fonts(run, "Microsoft YaHei", "Arial", 5.8, color_hex=GOLD)


def _build_continuation_footer(section) -> None:
    footer = section.footer
    footer.is_linked_to_previous = False
    paragraph = footer.paragraphs[0]
    _header_base(paragraph)
    _paragraph_border(paragraph, "top", color_hex=RULE, size_eighths=4, space_pt=4)


def _add(document, style: str, text: str, *, indent: bool = True, space_after: float | None = None):
    paragraph = document.add_paragraph(style=style)
    paragraph.add_run(text)
    if not indent and style == "正文":
        paragraph.paragraph_format.first_line_indent = Pt(0)
    if space_after is not None:
        paragraph.paragraph_format.space_after = Pt(space_after)
    return paragraph


def _template_content(document) -> None:
    _add(document, "标题", "A4 信纸模板 · 样式与使用说明")
    _add(document, "小标题", "首页与续页")
    _add(
        document,
        "正文",
        "本模板已开启「首页不同」页眉页脚设置：第 1 页使用首页页眉，页眉为横版标志，页脚为联系信息条；"
        "第 2 页起自动切换为续页版式，页眉只保留小号标志与页码，页脚仅保留细分隔线。新增页面时无需手工调整，"
        "插入或删除正文后版式自动跟随。",
    )
    _add(
        document,
        "正文",
        "页边距与版式网格一致：A4 210 × 297 毫米，上边距 32 毫米（含 12 毫米页眉区），下边距 22 毫米，"
        "左右各 20 毫米，版心 170 × 243 毫米；12 栏网格，栏间距 3 毫米、栏宽 11.42 毫米；基线网格 4.5 毫米。",
    )
    _add(document, "小标题", "样式清单")
    _add(
        document,
        "正文",
        "「正文」为宋体小四（12 磅），1.5 倍行距，首行缩进两字符，段后 6 磅，两端对齐；本段与上一段均为正文样式的实际效果。",
    )
    _add(
        document,
        "正文",
        "「标题」为微软雅黑三号（16 磅）加粗，段后 12 磅，与下段同页；「小标题」为微软雅黑 13 磅加粗，"
        "段前 10 磅、段后 6 磅。标题颜色取品牌深蓝，正文与落款为黑色。",
    )
    _add(
        document,
        "正文",
        "「落款」右对齐，段前 18 磅，用于署名、职务与日期；示例见本页末尾。若需要中英对照落款，"
        "可在同一落款段落内换行，不建议新建样式。",
    )
    _add(document, "小标题", "字体与回退")
    _add(
        document,
        "正文",
        "标题主字体为微软雅黑，回退 PingFang SC 与 Noto Sans SC；正文主字体为宋体，回退 Songti SC 与 Noto Serif SC；"
        "西文主字体为 Times New Roman，回退 Liberation Serif。字体表已写入替代字体名称，缺少主字体的机器按替代字体排版。",
    )
    _add(
        document,
        "正文",
        "本页第 2 页即续页示例：页眉标志宽度由 60 毫米缩小到 9 毫米，页码出现在页眉右侧，页脚只剩分隔线。"
        "打印前请确认文档字体与本机一致；若需归档，建议同时使用随附的 A4 信纸 PDF。",
    )
    _add(document, "小标题", "打印与归档")
    _add(
        document,
        "正文",
        "打印可使用随附的 A4 信纸 PDF（首页与续页各 1 页，A4 精确尺寸），也可直接打印本模板：纸张选 A4，缩放选 100%，"
        "不要勾选「按纸张缩放」。若先印信纸再套打正文，请保留 32 毫米上边距与 22 毫米下边距，页脚区域不要被正文覆盖。",
    )
    _add(
        document,
        "正文",
        "归档时建议同时保留 .docx 与 PDF：.docx 便于修改联系信息与正文，PDF 用于固定版式。模板中的品牌名称、地址与电话"
        "均为示例，替换时只需改动页脚联系信息条与页眉标志素材，样式与页眉页脚结构无需调整。",
    )
    _add(document, "落款", "张三（虚构） · 品牌办公室")
    _add(document, "落款", "MERIDIAN 会员空间 · 2026 年 12 月 8 日")


def _letter_content(document) -> None:
    _add(document, "标题", "关于统一会员空间品牌信纸与信封物料的沟通函")
    _add(document, "正文", "示例科技有限公司", indent=False, space_after=0)
    _add(document, "正文", "品牌与会员运营部", indent=False, space_after=12)
    _add(document, "正文", "尊敬的示例科技有限公司品牌团队：", indent=False, space_after=6)
    paragraphs = [
        "感谢贵司在 2026 年度品牌物料评审中提出的版式意见。根据双方在 11 月产品沟通会上确认的范围，"
        "我方已完成 A4 信纸、DL 与 C4 信封的版式定稿，并同步交付可编辑的电子信纸模板。"
        "现将使用方式、印刷参数与验收要点说明如下，便于贵司品牌团队在后续会员函件中统一使用。",
        "信纸沿用 12 栏纵向网格：A4 页面 210 × 297 毫米，左右页边距各 20 毫米，上边距 32 毫米，下边距 22 毫米，"
        "版心 170 × 243 毫米，栏宽 11.42 毫米、栏间距 3 毫米，基线网格 4.5 毫米。首页页眉为横版标志，"
        "页脚为联系信息条；续页只保留 9 毫米小号标志与页码，避免多页函件重复出现联系信息。",
        "电子信纸模板为 .docx 格式，已开启「首页不同」页眉页脚设置。第 1 页使用首页页眉与页脚，"
        "第 2 页起自动切换为续页版式；新增或删减正文时版式自动跟随，不需要手工分节。模板内置「正文」「标题」"
        "「小标题」「落款」四种段落样式：正文为宋体小四、1.5 倍行距、首行缩进两字符；标题为微软雅黑三号加粗；落款右对齐。",
        "字体规范同时给出回退字体：标题主字体为微软雅黑，回退 PingFang SC 与 Noto Sans SC；正文主字体为宋体，"
        "回退 Songti SC 与 Noto Serif SC；西文主字体为 Times New Roman，回退 Liberation Serif。"
        "模板字体表中已写入替代字体名称，缺少主字体的机器会按替代字体排版，行距与断行不会明显变化。",
        "信封印刷文件为 PDF，DL 成品 220 × 110 毫米、C4 成品 229 × 324 毫米，两种文件均在成品尺寸基础上四边各加 3 毫米出血，"
        "页面尺寸分别为 226 × 116 毫米与 235 × 330 毫米，四角带裁切标记并写入 TrimBox。请印刷方按 TrimBox 裁切，不要缩放页面；"
        "金色块与标志已延伸至出血区，裁切后不会出现白边。",
        "示范信件即本文件，用于验证多页场景下的续页版式。请重点检查第 2 页页眉：标志宽度由首页的 60 毫米缩小到 9 毫米，"
        "页码出现在页眉右侧；页脚不再重复联系信息。所有联系信息均为虚构示例，收件方「示例科技有限公司」与落款「张三（虚构）」"
        "仅用于版式演示，不对应任何真实企业或个人。",
        "若贵司需要调整联系信息、增加地区分部版本，或补充英文版信纸，只需替换模板中的联系信息条与字体表，"
        "无需改动页眉页脚结构。随信附上交付仓库地址与复跑命令，全部文件可由脚本重新生成，便于后续版本维护。",
    ]
    for text in paragraphs:
        _add(document, "正文", text)
    _add(document, "正文", "顺颂商祺", indent=False, space_after=6)
    _add(document, "落款", "张三（虚构）")
    _add(document, "落款", "品牌与市场部 · 品牌经理")
    _add(document, "落款", "MERIDIAN 会员空间")
    _add(document, "落款", "2026 年 12 月 8 日")


def _patch_font_table(path: Path) -> None:
    """Add w:altName entries so Word substitutes the documented fallback faces."""
    with zipfile.ZipFile(path) as archive:
        items = [(info, archive.read(info.filename)) for info in archive.infolist()]
    namespace = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    tag = "{" + namespace + "}"
    patched = []
    for info, blob in items:
        if info.filename == "word/fontTable.xml":
            root = etree.fromstring(blob)
            for font_name, fallback in FONT_TABLE_FALLBACKS.items():
                element = None
                for candidate in root.findall(tag + "font"):
                    if candidate.get(tag + "name") == font_name:
                        element = candidate
                        break
                if element is None:
                    element = etree.SubElement(root, tag + "font")
                    element.set(tag + "name", font_name)
                alt = element.find(tag + "altName")
                if alt is None:
                    alt = etree.Element(tag + "altName")
                    element.insert(0, alt)
                alt.set(tag + "val", fallback)
            blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
        patched.append((info, blob))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for info, blob in patched:
            archive.writestr(info, blob)


def _save(document, path: Path, title: str, subject: str) -> Path:
    props = document.core_properties
    props.title = title
    props.subject = subject
    props.author = "MERIDIAN Brand Office"
    props.last_modified_by = "MERIDIAN Brand Office"
    props.comments = "虚构示例数据；品牌与联系信息均为演示用途。"
    path.parent.mkdir(parents=True, exist_ok=True)
    document.save(str(path))
    _patch_font_table(path)
    return path


def build_template() -> Path:
    document = _new_document()
    _template_content(document)
    return _save(
        document,
        OUT / "letterhead_template.docx",
        "MERIDIAN A4 电子信纸模板",
        "首页与续页不同页眉页脚的 A4 信纸模板",
    )


def build_sample_letter() -> Path:
    document = _new_document()
    _letter_content(document)
    return _save(
        document,
        OUT / "sample_letter.docx",
        "示范信件 · 虚构内容",
        "使用电子信纸模板排版的多页示范信件",
    )


if __name__ == "__main__":
    print(build_template())
    print(build_sample_letter())
