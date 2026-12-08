# 把 SVG 导入 Figma（步骤与检查清单）

`design/` 下六个文件是可直接导入 Figma 的矢量源文件，1 用户单位 = 1 mm，`viewBox` 等于成品尺寸。

## 导入步骤

1. 打开 Figma，新建 Design 文件。
2. 把 `letterhead-first.svg`、`letterhead-continuation.svg`、`envelope-dl-front.svg`、`envelope-dl-back.svg`、
   `envelope-c4-front.svg`、`envelope-c4-back.svg` 依次拖入画布（或 `File → Place image`）。
3. 每个文件导入后是一个 Frame，内含矢量图层与文本节点；不要 `Flatten`，否则文字会变成轮廓。
4. 若提示缺字体，按「微软雅黑 → PingFang SC → Noto Sans SC」「宋体 → Songti SC → Noto Serif SC」
   的顺序替换；替换后版面尺寸不变。
5. 需要出血时，把 Frame 外扩 3 mm 再导出；印刷请直接用 `out/envelope_*_print.pdf`（已含 3 mm 出血与 TrimBox）。

## 检查清单

| 文件 | 导入后 Frame 尺寸 | 应保留的内容 |
| --- | --- | --- |
| `letterhead-first.svg` | 210 × 297 mm | 顶部横版标志、金色分隔线、页脚联系信息条、`MEMBER SPACE PLATFORM` |
| `letterhead-continuation.svg` | 210 × 297 mm | 9 mm 小号标志、「第 2 页 / 共 2 页」 |
| `envelope-dl-front.svg` | 220 × 110 mm | 标志、金色竖条、回寄信息、`MEMBER SPACE PLATFORM` |
| `envelope-dl-back.svg` | 220 × 110 mm | V 形封口线、圆形封口印、底部小标志 |
| `envelope-c4-front.svg` | 229 × 324 mm | 同 DL 正面，按 C4 比例放大 |
| `envelope-c4-back.svg` | 229 × 324 mm | 同 DL 背面，按 C4 比例放大 |

检查方法：选中 Frame，右侧面板的 `W` / `H` 应为上表数值（1 mm 对应 1 单位）；用文本工具双击文字，
应能直接编辑而非常规图层；`design/*.svg` 内不含 `<image>` 节点，导入后不会出现位图。

## 与印刷文件的关系

SVG 是设计源文件（Figma 可编辑）；`out/letterhead_a4_print.pdf` 与 `out/envelope_*_print.pdf` 是最终印刷文件，
尺寸、裁切标记与 CMYK 以 PDF 为准。两者由同一份 `brand/brand-tokens.json` 驱动，改品牌只需改令牌后重跑生成脚本。