# 印刷与打印说明

## 信封（DL / C4）

1. 打开 `out/envelope_dl_print.pdf` 或 `out/envelope_c4_print.pdf`，确认印刷软件识别到 `TrimBox`：
   DL 为 220 × 110 mm，C4 为 229 × 324 mm；页面本身分别 226 × 116 mm 与 235 × 330 mm。
2. **按 TrimBox 裁切，不要缩放页面**；若印厂要求自建刀线，按页面四角裁切标记绘制，标记间距即成品尺寸。
3. 出血区内已有底色与图形（金色竖条、封口线），裁切后不会出现白边。
4. 颜色为 CMYK 直写：深蓝 78/62/32/72、金色 18/33/68/8，纸张建议 120 g 米白胶版或同色系特种纸。
5. 正反面分别在第 1、2 页，双面印刷时以短边翻转，封口折线在背面。

## A4 信纸

`out/letterhead_a4_print.pdf` 为 2 页 A4（首页 / 续页），MediaBox 即成品尺寸，无出血。
打印时选择 A4、缩放 100%（不要「适合纸张」），双面打印时第 1 页为首页、第 2 页为续页。
若先印信纸再套打正文，正文首行基线与版心上边缘（距页顶 32 mm）对齐，页脚 22 mm 区域不要覆盖。

## 电子模板与可直接打印的 PDF

三个文件的用途不同，不要混用：

1. `out/letterhead_template.docx`：可编辑模板，可直接在 Word / WPS / LibreOffice 中改品牌与联系信息；
   纸张 A4、缩放 100%、页边距不要改动，新增页面自动套用续页页眉页脚；首次打开若页码显示旧值，`Ctrl+A` 后按 `F9` 刷新域。
2. `out/letterhead_electronic.pdf`：由上述模板经 LibreOffice 直接导出的 2 页 PDF，版式与模板逐页一致，
   拿到就能打印（A4、100%、双面时第 1 页首页、第 2 页续页）。
3. `out/letterhead_a4_print.pdf`：矢量绘制的印刷版，供专业印刷，页眉标志与线条为矢量，尺寸精确 210 × 297 mm。

## 复核命令

```bash
python scripts/verify.py
python scripts/check_deliverables.py
python -m pytest tests -q
```

`docs/checks/sizes.log` 记录四个 PDF（印刷信纸、电子信纸、两种信封）每页的 MediaBox 与 TrimBox 实测值，`docs/checks/render/` 是逐页截图，
可直接与本文的数值对照。