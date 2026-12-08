# 验收矩阵

每条 AC 对应一组可复跑判据。所有命令在仓库根目录执行；日志位于 `docs/checks/`。

## AC1 · DOCX 首页与续页页眉不同

判据命令：

```bash
python scripts/verify.py | grep ac1
python scripts/check_deliverables.py   # 写入 docs/checks/ac1-docx-headers.log
```

边界值与实测：

| 判据 | 期望 | 实测 |
| --- | --- | --- |
| `ac1.titlePg` | `w:titlePg` 存在 | True |
| `ac1.first_distinct` | 两个 header part 不同 | `word/header1.xml` / `word/header2.xml` |
| `ac1.first_logo_60mm` | 60.0 ± 0.3 mm | 60.0 mm |
| `ac1.default_logo_9mm` | 9.0 ± 0.3 mm | 9.0 mm |
| `ac1.default_page_fields` | 含 PAGE 与 NUMPAGES | `['PAGE', 'NUMPAGES']` |
| `ac1.first_no_page_field` | 首页页眉无页码域 | `[]` |
| `ac1.logo_dpi_300` | ≥ 300 dpi | 801.5 dpi |
| `ac1.first_footer_contacts` | 首页页脚含联系信息 | 命中 |
| `ac1.continuation_footer_empty` | 续页页脚无联系信息 | 空 |
| `ac1.screenshots` | 两张截图存在且不同 | 251781 / 104578 字节 |

失败长相：缺 `w:titlePg` 时 `ac1.titlePg  w:titlePg present=False`；首页标志改成 40 mm 时
`ac1.first_logo_60mm  first logo width=40.0 mm (expect 60.0 +-0.3)`。负向用例见
`tests/test_deliverables.py::test_ac1_negative_*`。

## AC2 · 信封页面 = 成品 + 3 mm 出血

```bash
python scripts/verify.py | grep ac2
```

| 判据 | 期望 | 实测 |
| --- | --- | --- |
| `ac2.dl.page_size` | 226 × 116 mm | 226.00 × 116.00 mm ×2 页 |
| `ac2.dl.trimbox` | `(3, 3, 223, 113)` | `(3.0, 3.0, 223.0, 113.0)` |
| `ac2.c4.page_size` | 235 × 330 mm | 235.00 × 330.00 mm ×2 页 |
| `ac2.c4.trimbox` | `(3, 3, 232, 327)` | `(3.0, 3.0, 232.0, 327.0)` |
| `ac2.*.crop_marks` | 出血区内 ≥ 8 段线 | DL 8/9，C4 8/8 |

失败长相：页面等于成品尺寸时 `ac2.dl.page_size  media boxes=[(220.0, 110.0)] mm`（期望 226 × 116）；
有出血但没写 TrimBox 时 `ac2.dl.trimbox  TrimBox=[(0.0, 0.0, 226.0, 116.0)]`。

## AC3 · 示范信件超过一页时自动套用续页版式

```bash
python scripts/verify.py | grep ac3
```

| 判据 | 期望 | 实测 |
| --- | --- | --- |
| `ac3.titlePg` | 单 section + `titlePg` | True / True |
| `ac3.page_count` | ≥ 2 | 2 |
| `ac3.page2_header` | 含「第 2 页 / 共 2 页」 | 命中 |
| `ac3.page1_full_logo` | 首页标志 60 mm | 60.01 mm |
| `ac3.page2_small_logo` | 续页标志 9 mm | 9.0 mm |
| `ac3.page2_no_contacts` | 续页无联系信息条 | True |
| `ac3.screenshots` | 两页截图不同 | 304345 / 125547 字节 |

失败长相：续页没换页眉时第 2 页页眉仍为 60 mm 标志且无页码，`ac3.page2_header` 与
`ac3.page2_small_logo` 同时失败。

## AC4 · 收件方与落款均为虚构

```bash
python scripts/verify.py | grep ac4
```

| 判据 | 期望 | 实测 |
| --- | --- | --- |
| `ac4.recipient` | 含「示例科技有限公司」 | True |
| `ac4.signature` | 含「张三（虚构）」 | True |
| `ac4.signature_marked` | 每处「张三」都带（虚构） | `[]` |
| `ac4.no_real_entities` | 无真实品牌词 | `[]`（扫 5 份文本） |
| `ac4.sample_domains` | 只出现 example.com | `example.com` |
| `ac4.sample_phone` | 000-0000 0000 | 命中 |

失败长相：把收件方换成真实品牌时 `ac4.no_real_entities  real entity hits=['sample_letter.docx:腾讯']`；
落款只写「张三」时 `ac4.signature_marked  occurrences ... ['sample_letter.docx@128']`。

## AC5 · 电子信纸导出为可直接打印的 PDF

```bash
python scripts/verify.py | grep ac5
```

| 判据 | 期望 | 实测 |
| --- | --- | --- |
| `ac5.electronic_pdf_pages` | 2 页、`%PDF-` 开头、`%%EOF` 结尾 | pages=2，header=True，trailer=True |
| `ac5.electronic_pdf_a4` | 每页 210 × 297 mm | `(210.01, 297.0)` × 2 |
| `ac5.electronic_headers_differ` | 首页有联系信息条、续页无且带页码，文本层含品牌名与（虚构） | 全部 True |

失败长相：把 `out/letterhead_electronic.pdf` 换成单页 PDF 时
`ac5.electronic_pdf_pages  pages=1 (expect 2)`；若导出成 Letter 页面，`ac5.electronic_pdf_a4` 报
`page sizes=[(215.9, 279.4)] mm`。负向用例 `test_ac5_negative_single_page_electronic_pdf`。

三个文件的分工：`letterhead_template.docx` 是可编辑模板；`letterhead_electronic.pdf` 是该模板的直接打印版；
`letterhead_a4_print.pdf` 是矢量绘制的印刷版（不经 DOCX 导出）。
## 附加判据

| 组 | 覆盖 |
| --- | --- |
| `letterhead.*` | A4 210 × 297 精确、首页联系信息、续页页码、全矢量无位图（4 条） |
| `design.*` | 六张 SVG 的 mm 尺寸、纯矢量无 `<image>`、含品牌字（6 条） |
| `hygiene.*` | 令牌 / 口令 / 本机绝对路径 / 回环地址 / 未完成标记 / 40 位哈希 / 依赖目录（6 条） |

合计 49 条，全绿时 `verify.py` 与 `check_deliverables.py` 退出码为 0。
