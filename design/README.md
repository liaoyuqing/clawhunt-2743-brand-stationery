# 设计源文件

六个 SVG 与印刷文件一一对应，1 用户单位 = 1 mm，`width` / `height` 带 `mm` 后缀，`viewBox` 为成品尺寸。

| 文件 | 画布 | 对应产物 |
| --- | --- | --- |
| `letterhead-first.svg` | 210 × 297 mm | 信纸首页（`letterhead_a4_print.pdf` 第 1 页、模板首页） |
| `letterhead-continuation.svg` | 210 × 297 mm | 信纸续页（PDF 第 2 页、模板续页） |
| `envelope-dl-front.svg` | 220 × 110 mm | DL 正面（印刷 PDF 第 1 页，裁切后） |
| `envelope-dl-back.svg` | 220 × 110 mm | DL 背面（第 2 页） |
| `envelope-c4-front.svg` | 229 × 324 mm | C4 正面 |
| `envelope-c4-back.svg` | 229 × 324 mm | C4 背面 |

## 在 Figma 中使用

1. 新建文件，拖入 SVG，或在 `File → Place image` 中选择 SVG；导入后是一个 Frame，内含可编辑的矢量图层与文本。
2. Frame 尺寸即成品尺寸；若需要出血，在 Figma 中用 `Export` 前把 Frame 外扩 3 mm，或直接使用印刷 PDF。
3. 字体为「微软雅黑 / PingFang SC / Noto Sans SC」与「宋体 / Songti SC / Noto Serif SC」，
   本机缺字体时 Figma 会提示替换，选择同族字体即可；版面尺寸与位置不受影响。
4. 颜色为 HEX 值（见 `brand/brand-tokens.json`）；印刷请以 PDF 中的 CMYK 为准。

## 说明

六个 SVG 是可直接导入 Figma 编辑的矢量源文件：1 用户单位 = 1 mm，导入后 Frame 即成品尺寸，
文字保持文本节点，图层与印刷文件同构。逐项导入与检查步骤见 `design/figma-import.md`；
`scripts/verify.py` 的 `design.*` 判据会校验六张文件的画布尺寸、纯矢量（不含 `<image>`）与品牌文字。