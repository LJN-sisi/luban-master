# 怎么读 Audit Passport（luban-master）

`auditpipe report` 写出三份文件，默认在 `reports/`，可用 `--out DIR` 指定目录：

| 文件 | 给谁 | 内容 |
|---|---|---|
| `REPORT.html` | 人 | 单文件审计凭证：结论、11 条检查、产物指纹、冷启动记录、冻结备注、复核命令、限制 |
| `REPORT.md` | 终端 / GitHub | 同一内容的 Markdown 版 |
| `report.json` | 程序 / CI | `schema: audit-report/1`：`verdict`、`checks`、`artifacts`、`papers`、`stability`、`freeze`、`findings`、`report_sha256` |

示例：[`docs/sample/REPORT.html`](sample/REPORT.html)（由 `examples/mini_vault` 生成）。

## 页面结构

| 区块 | 内容 |
|---|---|
| **刊头与题签** | 工具名、版本、生成时间；右侧竖排「审计凭证」 |
| **结论** | 印章（通过为「校讫」，失败为「存疑」）、`AUDITED` 或 `FAILED`、一句话、四个计数（通过 / 产物 / 冷启动 / 冻结） |
| **印面** | 由报告指纹生成的图形 + `report sha256` 全长值 |
| **中文摘要** | 2 条要点（失败时 1 条） |
| **核查** | 11 张检查格：九条内容检查 + `freshness` + `freeze`。每格有名称、中文注、`✓ PASS` / `✗ FAIL`；失败的格子列出 `问题`、报错原文与 `↳ 位置` |
| **产物指纹** | 产物、sha256 前 16 位、冻结状态（一致 / 已变 / 未冻结 / 缺失） |
| **三次冷启动** | 每次的耗时（第 一/二/三次）；有冻结备注时显示一行「冻结备注」 |
| **自行复核** | 四条命令：check / coldstart / stability / freeze --verify |
| **问题清单** | 仅失败时出现；每条含检查名、消息、位置 |
| **此证不足** | 三条限制 |

## 细节

- **产物表**：产物路径相对项目根；sha256 只显示前 16 位。冻结状态取自 `state/freeze.json` 与当前磁盘的比对：`一致`（match）、`已变`（CHANGED）、`未冻结`、`缺失`。
- **`stability`**：来自 `state/stability.json` 的 `passes` / `identical` / `clean` / `seconds` / `hashes`。没有记录时冷启动一节显示「未记录」，并且 `freshness` 检查失败（所以 `verdict` 不会是 pass）。
- **`freeze`**：`state/freeze.json` 存在时才能通过；冻结备注是记录时写入的自由文本。
- **`report_sha256`**：对去掉 `generated` 与自身后的报告 JSON 做规范化哈希（`sort_keys=True`、无多余空白、UTF-8），同一项目状态重复生成得到相同值。完整值在 `report.json`；HTML 页脚只显示前 16 位。
- **失败时**：`report` 退出码为 1，`report.json` 的 `verdict` 为 `fail`、`findings` 非空；页面显示 `FAILED`、「存疑」印，未通过的检查格与产物行标红。
- **版式与主题**：亮色为宣纸、暗色为夜读，跟随系统 `prefers-color-scheme`；嵌入 DeepSeek Harness 侧边栏时由宿主注入 `:root` 变量，跟随宿主主题。
- **打印**：Ctrl+P 输出 A4；`@media print` 改为黑白，隐藏题签、角饰与纸纹，并避免卡片与表格行跨页。
- **离线**：无 CDN、无外链字体、无图片文件、无 JS（纸纹是 CSS 渐变，回纹与印章是内联 SVG）。唯一的普通超链接是限制说明里指向 `devil-babata` 的链接。

## 它不能证明什么

1. 它只检查文档与自身一致，**不检查数字是否真跑出来**——那是 [`devil-babata`](https://github.com/LJN-sisi/devil-babata) 的职责；
2. **tamper-evident，不是 tamper-proof**：能重写整个项目目录的人可以重算冻结与稳定态记录；
3. 它从不重新推导统计量，也不能替代预注册。
