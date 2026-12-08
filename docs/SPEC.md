# 版式规格

本文件记录套件的可核对参数。所有数值与 `brand/brand-tokens.json`、生成脚本中的常量一致；
判据脚本直接读取产物，不读取本文件的文字。

## 1. A4 信纸网格

| 项目 | 数值 |
| --- | --- |
| 页面 | 210 × 297 mm（A4 纵向） |
| 上 / 下边距 | 32 mm / 22 mm |
| 左右边距 | 20 mm / 20 mm |
| 版心 | 170 × 243 mm |
| 栏数 / 栏宽 / 栏距 | 12 栏 / 11.4167 mm / 3 mm |
| 基线网格 | 4.5 mm |
| 页眉区 | y 12–30 mm（距页顶），header distance 12 mm |
| 页脚区 | 距页底 10–22 mm，footer distance 13 mm |

首页页眉：横版标志高 7.5 mm，起于 x = 20 mm；标志下方 1 px 细线（0.23 mm）横贯版心；
首页页脚：联系信息两行（8 pt）与金色字距 descriptor（5.8 pt），顶部一条细分隔线。
续页页眉：方形标志 9 mm + 右对齐「第 2 页 / 共 2 页」（8.5 pt）；续页页脚只有分隔线。

## 2. 排版

| 用途 | 字体 | 回退 | 字号 / 行距 |
| --- | --- | --- | --- |
| 标题 | Microsoft YaHei（西文 Arial） | PingFang SC / Noto Sans SC / Helvetica | 16 pt 加粗，1.2 倍，段后 12 pt |
| 小标题 | Microsoft YaHei（西文 Arial） | PingFang SC / Noto Sans SC | 13 pt 加粗，段前 10 pt、段后 6 pt |
| 正文 | SimSun（西文 Times New Roman） | Songti SC / Noto Serif SC / Liberation Serif | 12 pt，1.5 倍，首行缩进 24 pt，段后 6 pt |
| 落款 | SimSun（西文 Times New Roman） | Songti SC / Noto Serif SC | 12 pt，右对齐，段前 18 pt |

DOCX 的 `word/fontTable.xml` 为四个主字体写入 `w:altName`（PingFang SC、Songti SC、Helvetica、
Liberation Serif），缺少主字体的机器按替代字体排版。

## 3. 颜色

| 令牌 | HEX | CMYK（印刷） | 用途 |
| --- | --- | --- | --- |
| ink | #12213A | 78 / 62 / 32 / 72 | 标志、标题、信封竖条 |
| ink_soft | #4A5768 | 63 / 46 / 30 / 36 | 联系信息、页码 |
| gold | #B08A4F | 18 / 33 / 68 / 8 | 细线、封口、descriptor |
| gold_soft | #D9C7A7 | — | 封口折线 |
| paper | #FBFAF7 | 1 / 1 / 2 / 0 | 信封底色 |
| rule | #C9CDD4 | — | 分隔线 |

信封印刷 PDF 直接写入 CMYK 颜色，不做 RGB 转换；细线、竖条、标志与封口图形均延伸过裁切线。

## 4. 信封

| | DL | C4 |
| --- | --- | --- |
| 成品（TrimBox） | 220 × 110 mm | 229 × 324 mm |
| 出血 | 每边 3 mm | 每边 3 mm |
| 页面（MediaBox） | 226 × 116 mm | 235 × 330 mm |
| 标志高度 / 左边距 / 上边距 | 8 mm / 14 mm / 16 mm | 9.5 mm / 20 mm / 22 mm |
| 金色竖条宽度 | 7 mm（通出血） | 9 mm（通出血） |
| 封口折线间距（页顶到折点） | 52 mm | 68 mm |
| 封口圆印直径 | 7.5 mm | 9 mm |
| 回寄信息块距底 | 12 mm | 20 mm |

正面：左侧金色竖条通出血、左上方横版标志、左下方四行回寄信息（品牌名 / 地址 / 电话与邮箱 / 网址）、
右下方金色字距 descriptor。背面：金色 V 形封口折线、圆形封口印、底部居中横版标志。
两种 PDF 每页四角各画裁切标记，标记只落在出血区内（距成品边 0.8–2.2 mm）。

## 5. 页面盒

两种信封的每一页都写 `TrimBox` 与 `BleedBox`（= MediaBox），裁切以 TrimBox 为准：
DL `(3, 3, 223, 113)` mm，C4 `(3, 3, 232, 327)` mm。A4 信纸 PDF 不需要出血，
MediaBox 即成品尺寸，不写 TrimBox。

## 6. DOCX 结构

单 section，`w:titlePg` 开启首页不同；`sectPr` 中 `headerReference type="first"` / `"default"` 与
`footerReference type="first"` / `"default"` 分别指向四个独立 part。首页页眉含 60 mm 横版标志位图
（600 dpi 渲染，有效 801 dpi）与细线；续页页眉含 9 mm 方标、`PAGE` / `NUMPAGES` 域与右对齐制表位
（170 mm）。段落样式名固定为「正文」「标题」「小标题」「落款」，便于二次编辑时按名套用。

## 7. 三类信纸文件

| 文件 | 来源 | 用途 |
| --- | --- | --- |
| `out/letterhead_template.docx` | `make_docx.py` 生成 | 可编辑模板，改品牌与正文 |
| `out/letterhead_electronic.pdf` | 上述 DOCX 经 LibreOffice 导出（`docx_export.py`） | 到手即打印，版式与模板逐页一致 |
| `out/letterhead_a4_print.pdf` | `make_letterhead_pdf.py` 矢量绘制 | 专业印刷，标志与线条均为矢量 |

电子信纸 PDF 的判据为 `ac5.electronic_pdf_pages`、`ac5.electronic_pdf_a4`、
`ac5.electronic_headers_differ`：2 页、210 × 297 mm、首页有联系信息条且续页只有页码与 9 mm 标志。

## 8. 容差

`scripts/verify.py` 的长度判据容差为 ±0.3 mm（PDF 盒换算 72 dpi 点值得出的舍入误差远小于该值）；
标志位图有效分辨率要求 ≥ 300 dpi（实测 801 dpi）。
