# 作业三工作簿题库 · 三十题

本目录包含 3 组各 10 题，共 9 道简单题、11 道中等题、10 道困难题。Ops10 考查运营模板补全，V5-R1 考查业务决策与放行，两组均为 3 易、4 中、3 难。MB10 v4 考查财务模型构建，含 3 易、3 中、4 难。

| 题组 | 机器可读题单 | 面向读者的题面 | 工作簿 |
| --- | --- | --- | --- |
| Ops10 | [ops10/tasks.jsonl](ops10/tasks.jsonl) | [题目与来源](ops10/题目与来源.md) | [ops10/inputs](ops10/inputs/) |
| V5-R1 | [v5-r1/tasks.jsonl](v5-r1/tasks.jsonl) | [完整题面](v5-r1/完整题面.md) | [v5-r1/books](v5-r1/books/) |
| MB10 v4 | [mb10-v4/tasks.jsonl](mb10-v4/tasks.jsonl) | [完整题面](mb10-v4/完整题面.md) | [mb10-v4/books](mb10-v4/books/) |

**运行 MB10 v4** 时使用 [A 批](mb10-v4/tasks-A.jsonl) 和 [B 批](mb10-v4/tasks-B.jsonl) 各一次。每批 5 题，两批互不重叠。总表用于统一检索，请勿再运行一次。详见[分批说明](mb10-v4/完整题面.md#分批运行)。

机器题单中的相对路径以各题单所在目录为准。所有随题 XLSX、CSV 和 Markdown 附件保留冻结字节。完整性清单见 [SHA256SUMS](SHA256SUMS)。来源和适用条件见 [PROVENANCE.md](PROVENANCE.md)。

运行入口及统一预算见 [工作簿评测规范](../../docs/workbook-harness.md)。
两个题单及其附件是模型可见输入。公开的 [score.py](score.py) 和 [scoring/](scoring/)
用于提交后的离线验收，运行时沙箱只读取题单声明的附件。

## 离线评分

本入口覆盖 Ops10 与 V5-R1 的二十题。从仓库根目录运行。评分使用运行计划中冻结的 LibreOffice 镜像，直接读取已封存答卷。

```bash
.venv/bin/python -B benchmarks/assignment3-workbooks/score.py --run <运行目录> --out <新评分目录>
.venv/bin/python -B harness.py report --run <运行目录> --scores <新评分目录>/scores.jsonl
```

评分入口校验题面、附件、模型、计划和封存答卷摘要。Ops10 检查模板及写入范围，然后在基准和变更输入上逐格核对公式结果。V5-R1 独立计算业务期望，检查原表保护、业务值和决策动作，再检查变更输入下的结果。每题全部必要条件都通过才计 1 分。逐场景计数用于解释整题判定。两套验收均为确定性脚本，无模型 API 调用。

输出文件包括 `scores.jsonl`、`grading-details.json`、`graded-summary.json` 和复算日志。上一版本的题面须使用对应版本评分器。参考册、历史答卷和原始轨迹继续随组内复评包保存。

## 发布修订

M03 明示风险从 0 起算和两项条件各加 1。修订后五组模型分别重跑。H03 保留公开题面和所有输入，在组内离线验收新增能区分保证金参数行的场景，并用参考解及错行引用的对照确认验收效果。
