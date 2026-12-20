# 报告怎么读：Audit Passport（luban-master）

`auditpipe report` 生成三份文件（默认写到 `reports/`，可用 `--out DIR` 改）：

| 文件 | 给谁 | 内容 |
|---|---|---|
| `REPORT.html` | **读者** | 单文件审计凭证：浏览器打开即可读，可打印成 A4 |
| `REPORT.md` | 终端 / GitHub | 同一内容的纯文本版 |
| `report.json` | 机器 / CI | `schema: audit-report/1`，含 `verdict`、`checks`、`artifacts`、`stability`、`freeze`、`findings`、`report_sha256` |

示例：`docs/sample/REPORT.html`（由 `examples/mini_vault` 生成）。

## 一、从上往下读

| 区块 | 看什么 | 意味着什么 |
|---|---|---|
| **Masthead** | 工具名、版本、仓库；右侧竖排题签「审计凭证」 | `auditpipe · 论文自洽` / `luban-master`（宣纸朱印版式） |
| **Hero** | 大字 `AUDITED` / `FAILED`，一行结论，四个计数 | 11 条检查全过才是 `AUDITED`（9 条内容检查 + freshness + freeze） |
| **指纹** | 右上角「印面」+ `report sha256` | 图形由报告指纹确定；同一状态 → 同一指纹 |
| **中文摘要** | 2 条要点 | 给中文读者的速览 |
| **Checks** | 11 张检查卡片：中文注 + ✓/✗ | 规则见 `docs/checks.md`；**不通过时卡片里直接列出问题与出处**（红线框 + `问题` 条目） |
| **Artifacts → digests** | 产物、sha256、冻结状态（一致 / 已变 / 未冻结） | 交付物指纹表 |
| **Three cold starts** | 3 次冷启动耗时 + `byte-identical` 徽章 | 可复现性的证据 |
| **Freeze** | 冻结状态与 note | 交付物是否还是当时那份 |
| **Verify it yourself** | 四条命令 | 复制即可自行复核 |
| **Findings** | 只在失败时出现 | 检查名、消息、位置 |
| **What this does not establish** | 三条限制 | 这份凭证**不能**证明什么 |

## 二、几处细节

- **产物表**：`build/` 下的三个产物（英/中全文、图）各给 16 位 sha256 前缀；冻结状态取自 `state/freeze.json` 与当前磁盘的比对。
- **`stability`**：来自 `state/stability.json`（`passes` / `identical` / `clean` / `seconds`）。没跑过 stability 时报告会明确写 `not recorded`，不会假装通过。
- **`report_sha256`**：对象是去掉 `generated` 与自身后的**规范化 JSON**；同样状态连跑两次指纹相同。
- **打印**：Ctrl+P → A4；`@media print` 已去掉纸纹/题签/角饰、强制黑白，避免块跨页。
- **深浅色**：宣纸/夜读两套；跟随 `prefers-color-scheme`；嵌入 DSH 侧边栏时宿主注入 `:root` 变量，随 DSH 主题切换。
- **无外部资源**：没有 CDN、外链字体、图片文件、外部 JS（纸纹是 CSS 渐变）。唯一的外链是局限说明里指向 `devil-babata` 的普通超链接。
- **失败时**：`report` 退出码为 1，`verdict=fail`，`findings` 非空，HTML 显示红色 `FAILED` 与失败卡片。

## 三、它不能证明什么

1. **它不检查数字是不是真跑出来的**——那是 `devil-babata`（执行证据审计）的职责；
2. **tamper-evident，不是 tamper-proof**；
3. 它从不重新推导统计量；
4. 不能替代预注册。
