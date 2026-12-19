# 规则与扩展：九个检查、怎么加一个检查

> 这份文档是 **reference**（查规则用），不是教程。设计动机见 [`architecture.md`](architecture.md)。

## 一、九个检查的精确规则

每个检查返回 `Finding(check, message, where, level)` 列表；`level="error"` 使检查判为 FAIL。

| 名称 | 输入 | 规则 | 常见误报与处理 |
|---|---|---|---|
| `links` | `vault/**/*.md` | `[[目标]]` 在 vault 内能按文件名（去扩展名）解析，或相对当前文件存在；相对 Markdown 链接的目标文件存在。`http(s)://` 跳过 | Obsidian 里 [[note#标题]] 的锚点不校验；外部链接不查 |
| `numbers` | 两个 paper | 文中每个**恰好 3 位小数**的数（正则 `(?<![\w.])(\d+\.\d{3})(?!\w)`）必须出现在 `locked_numbers.md` 或 `ledger.json` 的 `locked` 里 | 出现 4 位小数（截断）、科学计数法时不匹配；如需要请加规则 |
| `stale` | paper + `ledger.json` | `ledger.superseded` 里每个旧值，若在 paper 中出现，**该行必须**含 `旧`/`old`/`superseded`/`历史`/`earlier` 之一 | 建议只在方法节的历史说明里提旧值 |
| `parity` | 两个 paper | 按 `<!-- sec:名字 -->` 切段；段集合一致；每段内**所有小数**（正则 `\d+\.\d+`）排序后逐一相等 | 表格里的整数不参与；多语言版本若有语言特有数字（如百分号差异），需统一写法 |
| `numbering` | paper | `## N. ` 的 N 从 1 连续；`**Figure N**`/`**图 N**`、`**Table N**`/`**表 N**` 各自从 1 连续且不重复 | 附录用字母编号时不被检查；图表编号若跨文件，需把它们放进同一篇 paper |
| `provenance` | `sources.json` + paper | 每个 key 的 `data`/`script` 文件存在（相对项目根）；且 key 在 paper 里至少出现一次 | 一个来源对应多张图时用列表；建议 id 出现在 caption 里 |
| `typography` | paper | 连续两行 `---` 报错；两汉字之间夹空白报错；汉字紧邻 ASCII 逗号/分号/冒号/叹号/问号报错 | 中文标点本身（，；：！？）不报；英文句号紧跟中文数字不报（建议写 `为 0.042`） |
| `declarations` | `declarations.json` + paper | `checks` 必须等于当前注册的检查数；`sections` 必须等于第一版 paper 的节数 | 新增检查后要同步这个数 |
| `empties` | paper | 每节（`<!-- sec: -->` 段）去掉标题行、表格行、引用行后，剩余字符 ≥ 30 | 纯图节会被判空——把图注写进正文 |

## 二、在一个新项目上落地（步骤）

1. 把分节源放进 `vault/sections/en|cn/`，每节在标题下放 `<!-- sec:名字 -->`；
2. 写 `vault/build.py`：读分节源 → 拼成 `build/paper_en.md`、`build/paper_cn.md`、生成图；
3. 建 `vault/meta/`：
   - `locked_numbers.md`：每个可上正文的 3 位小数（值 / 含义 / 数据文件）；
   - `ledger.json`：`locked` 列表 + `superseded` 映射；
   - `sources.json`：图表 id → `data` 与 `script`；
   - `declarations.json`：`checks`、`sections` 两个数；
4. 写 `audit.toml`（照 `examples/mini_vault/audit.toml`）；
5. 依次跑 `coldstart → check → stability → freshness → freeze → report → drill`。

## 三、怎么加一个检查

三步：

1. 在 `src/auditpipe/checks.py` 里加一个函数：

   ```python
   def check_myrule(cfg: Config) -> list[Finding]:
       out = []
       for paper in cfg.papers:
           for i, line in enumerate(read(paper).splitlines(), 1):
               if "FORBIDDEN" in line:
                   out.append(Finding("myrule", "forbidden token", f"{paper.name}:{i}"))
       return out
   ```

2. 把它加进 `CHECKS` 列表（放在想运行的顺序位置）；
3. 在 `src/auditpipe/drill.py` 加一个对应的破坏动作并把期望的检查名写进 `DRILLS`；同时把 `declarations.json` 的 `checks` 改大 1。

> 如果不做第 3 步，至少要在 PR 描述里说明"该检查靠什么触发"——没有反例的检查不值得信任。

## 四、一个"领域检查"的配方（不进核心）

"每个数字都从逐样本重算"这类检查需要领域代码，核心只提供插槽。做法：

```python
# checks/claim_chain.py（你自己的项目里，不是本仓库）
import pandas as pd

def check_claim_chain(cfg):
    out = []
    table = pd.read_csv(cfg.root / "data/table1.csv")
    for _, row in table.iterrows():
        recomputed = compute_from_per_item(row)
        if abs(recomputed - row["value"]) > 1e-9:
            out.append(Finding("claim_chain", f"table1[{row.name}] != per-item", "table1.csv"))
    return out
```

在 `audit.toml` 的 `[checks] enabled` 里可以把核心检查关掉一部分，也可以按需注册自己的函数（见 `checks.check_map()`）。

## 五、退出码

| 命令 | 0 | 非 0 |
|---|---|---|
| `check` | 全部检查 PASS | 有 FAIL |
| `coldstart` | 构建成功且检查全过 | 构建失败或有 FAIL |
| `stability` | 三次哈希一致且每次全过 | 不一致或缺构建 |
| `freshness` | 产物与稳定态记录一致 | 有产物变了或没有记录 |
| `freeze --verify` | 与冻结记录 0 处不一致 | 有变化 |
| `drill` | 全部 9 个演练都被抓到 | 有检查没响 |

---

## 六、Layer 1：源头真实性（五条检查）

> 这一层回答的是「这个数是不是一次真跑出来的」，与 Layer 2 的自洽性正交。

### 6.1 数据模型

```
runs/
  index.jsonl                # 追加型哈希链，每条：{seq, run, manifest_sha256, prev}
  HEAD                       # 最后一条记录的哈希（外部锚就锚它）
  <run_id>/
    manifest.json            # 见下
    out.json                 # 输出（示例里是拟合结果）
vault/meta/claims.json       # 数字 → 运行 的绑定
```

`manifest.json` 字段：

| 字段 | 含义 |
|---|---|
| `run_id` | 运行标识 |
| `ts` | UTC 时间 |
| `argv` | 实际命令行 |
| `spec` / `spec_hash` | **测量定义**（判官、锚点、种子、题集…）及其指纹 |
| `inputs` | 输入文件 + sha256 |
| `outputs` | 输出文件 + sha256 |
| `counts` | `{total, used, excluded: {原因: 数量}}` |
| `status` / `exit_code` | 是否成功 |

`claims.json` 每条：

```json
{"id":"slope","value":"0.042","kind":"derived","run":"r_auc",
 "output":"runs/r_auc/out.json","json_path":"slope","spec_hash":"…"}
```

### 6.2 五条规则

| 名称 | 规则 | 抓什么 |
|---|---|---|
| `evidence` | 索引链完整（`prev` 相接、`HEAD` 对得上、manifest 未被改）；每个 claim 的 run 存在且 `status=success`；其 output 文件存在且哈希 == manifest 里记的 | 没有 run 的数、跑完又改的输出 |
| `recompute` | claim 的值 == 从 output 里按 `json_path` 抽出的值（容差 5e-4） | 跑完之后数字被改 |
| `spec` | claim 的 `spec_hash` == 它指向的 run 的 `spec_hash` | 同名不同尺（换了判官/锚点/种子） |
| `conservation` | 每个 run：`total == used + Σ(excluded)` | 静默丢失败样本、选择性报告 |
| `kinds` | kind ∈ {measured, derived, assumed}；`assumed` 的值不得出现在论文里 | 没跑就填、幻觉补数 |

### 6.3 怎么记录一次运行

```python
from auditpipe.evidence import record_run, spec_hash

# ... 你的分析写出 runs/r_auc/out.json ...
record_run(".", "r_auc", spec={"judge": "rule-v1", "seed": 0},
           inputs=["vault/data/results.csv"],
           outputs=["runs/r_auc/out.json"],
           counts={"total": 40, "used": 36, "excluded": {"truncated": 4}})
```

`record_run` 是唯一写入者：**算哈希、写 manifest、追加索引、移动 HEAD**。
如果你不用它、自己拼 manifest 也行（示例 `analyze.py` 就是这么写的），但必须保证
`manifest_sha256` 是对**规范化 JSON**（`sort_keys=True, separators=(",",":")`）求的哈希。

### 6.4 边界

这一层是 **tamper-evident**（改了看得出来），不是 **tamper-proof**（改不了）。
能重写整个目录的人也能把链重算一遍。要更强：把 `runs/HEAD` 提交到远端，
或用时间戳服务，或把 `runs/` 目录进版本库并推远端。
