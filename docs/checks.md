# 参考：数据模型、九个检查与扩展

这篇文档提供字段与规则，供查阅。设计动机见 [`architecture.md`](architecture.md)，报告页面说明见 [`report.md`](report.md)。

## 数据模型

### `audit.toml`

```toml
[paths]
vault = "vault"                          # 默认 vault
build = "build"                          # 默认 build
papers = ["build/paper_en.md", "build/paper_cn.md"]
locks = "vault/meta/locked_numbers.md"   # 以下五项可省略
ledger = "vault/meta/ledger.json"
sources = "vault/meta/sources.json"
declarations = "vault/meta/declarations.json"

[build]
script = "vault/build.py"                # 可省略；有它时 coldstart 会运行

[stability]
artifacts = ["build/paper_en.md", "build/paper_cn.md", "build/figures/fig1.png"]

[state]
stability = "state/stability.json"       # 默认 state/stability.json
freeze = "state/freeze.json"             # 默认 state/freeze.json
reports = "reports"                      # 默认 reports
```

相对路径都相对 `audit.toml` 所在目录解析。未列出的键（例如 `[project]`）不会被读取。

### 输入文件

| 文件 | 格式与用途 |
|---|---|
| `papers` | Markdown；所有文本检查的对象 |
| `locks` | Markdown；其中所有三位小数被当作已登记数字 |
| `ledger` | JSON：`{"locked": [...], "superseded": {"旧值": "新值"}}` |
| `sources` | JSON：`{"fig1": {"data": "vault/data/results.csv", "script": "vault/build.py"}}`，值为相对项目根的路径 |
| `declarations` | JSON：`{"checks": 9, "sections": 2}`，两个键都可省略 |

### 分节标记

`<!-- sec:NAME -->`（`NAME` 为字母、数字、`_`、`.`、`-`）把论文切成若干节。`parity`、`declarations`、`empties` 都以它为边界。标记之后的文本一直算到下一个标记，就是该节的正文（原样，不剔除标题行或表格行）。

### 状态文件

- `state/stability.json`：`{passes, identical, clean, hashes, seconds}`，由 `auditpipe stability` 写出；`hashes` 是产物相对路径 → sha256。
- `state/freeze.json`：`{note, files}`，由 `auditpipe freeze` 写出；`files` 是产物相对路径 → sha256。

## 九个检查

每条检查是 `Config -> list[Finding]` 的纯函数；只要有一条 `level="error"` 的 finding，该检查即 FAIL。

| 检查 | 读取 | 判定 |
|---|---|---|
| `links` | `vault/**/*.md` | vault 不存在即报错。`[[目标]]`（可带 `#锚点`、`|别名`）：目标等于 vault 内任一文件的文件名或去扩展名后的文件名，或相对当前文件存在；相对 Markdown 链接 `](target)`：`http(s)://` 与 `#` 开头的跳过，其余必须相对当前文件存在。锚点不校验 |
| `numbers` | papers、locks、ledger | 已登记集合 = locks 文本里的三位小数 ∪ ledger 的 `locked`。每个 paper（缺失即报错）里每个不同的三位小数都必须在集合中。正则：`(?<![\w.])(\d+\.\d{3})(?!\w)` |
| `stale` | papers、ledger | 没有 ledger 时通过。`ledger.superseded` 的每个旧值，若出现在某行，该行必须含 `旧` / `old` / `superseded` / `历史` / `earlier` 之一（区分大小写的子串） |
| `parity` | papers | 少于两篇、或有 paper 不存在时通过。逐篇按 `<!-- sec:NAME -->` 分节：节集合不同即报错；共有节内所有小数（任意位数，非三位小数的也算）排序后不一致即报错 |
| `numbering` | papers | 每个 paper 内：`^## N. 标题` 的 N 必须从 1 连续；`**Figure N**` / `**图 N**` 与 `**Table N**` / `**表 N**` 各成一列，从 1 连续。两类编号各自按 paper 统计 |
| `provenance` | sources、papers | 没有 sources 时通过。每个键的 `data`、`script`（字符串，相对项目根）必须存在；每个键都必须在 papers 文本里出现过 |
| `typography` | papers | 相邻两行都是 `---` 即报错；两个汉字之间有空白即报错；汉字紧邻 ASCII 的 `, ; : ! ?` 即报错。只匹配 ASCII 标点 |
| `declarations` | declarations、第一篇 paper | 没有 declarations 时通过。给了 `checks` 就必须等于 9；给了 `sections` 就必须等于第一篇 paper 的节数（按分节标记计数） |
| `empties` | papers | 每个分节标记后的正文 `strip()` 后少于 30 个字符即报错（标题行、表格行也不剔除） |

`numbers` 只认三位小数；`parity` 认任意位数的小数。

## 加一条检查

1. 在 `src/auditpipe/checks.py` 写一个函数：

   ```python
   def check_myrule(cfg: Config) -> list[Finding]:
       out = []
       for paper in cfg.papers:
           if not paper.exists():
               continue
           for i, line in enumerate(read(paper).splitlines(), 1):
               if "FORBIDDEN" in line:
                   out.append(Finding("myrule", "forbidden token", f"{paper.name}:{i}"))
       return out
   ```

2. 把它加进 `CHECKS` 列表（位置决定 `auditpipe check` 的输出顺序）；
3. 在 `src/auditpipe/drill.py` 的 `DRILLS` 里加一个破坏动作与期望的检查名（破坏动作按 `examples/mini_vault` 的布局写死路径）；同时把该示例的 `declarations.json` 中 `checks` 加 1；
4. 更新 `README.md`、`docs/report.md` 的检查表。

## 领域检查

需要逐样本重算的规则（例如「表 1 的每个格都从逐样本数据重算」）属于领域代码。核心不提供配置开关；把这些函数放在你自己的代码里，照上面的签名写，并用 `check_map()` 取核心检查或把自己的函数注册进 `CHECKS`：

```python
# 你的项目里，不是本仓库
from auditpipe.checks import Finding

def check_claim_chain(cfg):
    out = []
    for row in read_table(cfg.root / "data/table1.csv"):
        if abs(recompute(row) - row["value"]) > 1e-9:
            out.append(Finding("claim_chain", f"row {row['id']} does not recompute", "table1.csv"))
    return out
```

返回同样的 `Finding` 结构即可接入报告（`findings` 里会带 `check` / `message` / `where`）。

## 退出码

| 命令 | 0 | 1 |
|---|---|---|
| `check` | 九条全部 PASS | 任一检查 FAIL |
| `coldstart` | 构建成功且检查全过 | 构建失败或有检查 FAIL |
| `stability` | 三次哈希一致且每次干净 | 哈希不一致或有一次不干净 |
| `freshness` | 产物与稳定态记录一致 | 有产物变了，或没有记录 |
| `freeze` | 写入了冻结记录 | —（始终 0） |
| `freeze --verify` | 与冻结记录一致 | 有变化，或没有记录 |
| `report` | `verdict == pass` | `verdict == fail`（三份文件仍会写出） |
| `drill` | 9 / 9 都被抓到 | 有检查没响 |

命令行用法错误由 argparse 返回 2。`--version` 输出 `luban-master 0.1.0`。
