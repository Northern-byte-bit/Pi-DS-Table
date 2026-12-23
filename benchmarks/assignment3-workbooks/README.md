# 作业三工作簿题库 · 五十题

[回到运行指南与总成绩](../../README.md) · [整簿协议](../../docs/workbook-harness.md) · [数据来源](PROVENANCE.md)

本目录共 5 组 50 题，含 14 道简单题、19 道中等题、17 道困难题。Ops10、V5-R1 和 Maintenance10 各有 3 易、4 中、3 难，MB10 v4 为 3 易、3 中、4 难，Audit10 为 2 易、4 中、4 难。

每题提供一个 XLSX。V5-R1 中 SBD05、SBD08、SBD10 各另附一份材料。Maintenance10 的 M11–M20 把新增数据放在每本工作簿末尾的「增量」页，无需单独的 CSV。

| 题组与说明 | 机器可读题单 | 面向读者的题面 | 工作簿 |
| --- | --- | --- | --- |
| [Ops10 · 运营模板补全](ops10/README.md) | [ops10/tasks.jsonl](ops10/tasks.jsonl) | [题目与来源](ops10/题目与来源.md) | [ops10/inputs](ops10/inputs/) |
| [V5-R1 · 业务决策与放行](v5-r1/README.md) | [v5-r1/tasks.jsonl](v5-r1/tasks.jsonl) | [完整题面](v5-r1/完整题面.md) | [v5-r1/books](v5-r1/books/) |
| [MB10 v4 · 财务模型构建](mb10-v4/README.md) | [mb10-v4/tasks.jsonl](mb10-v4/tasks.jsonl) | [完整题面](mb10-v4/完整题面.md) | [mb10-v4/books](mb10-v4/books/) |
| [Audit10 · 财务模型审计修复](audit10/README.md) | [audit10/tasks.jsonl](audit10/tasks.jsonl) | [完整题面](audit10/完整题面.md) | [audit10/books](audit10/books/) |
| [Maintenance10 · 更新与维护](maintenance10/README.md) | [maintenance10/tasks.jsonl](maintenance10/tasks.jsonl) | [白话说明、完整题面与来源](maintenance10/完整题面.md) | [maintenance10/books](maintenance10/books/) |

**运行 MB10 v4** 时使用 [A 批](mb10-v4/tasks-A.jsonl) 和 [B 批](mb10-v4/tasks-B.jsonl) 各一次。每批 5 题，两批互不重叠。总表用于统一检索，请勿再运行一次。详见[分批说明](mb10-v4/完整题面.md#分批运行)。

机器题单中的相对路径以各题单所在目录为准。所有随题 XLSX、CSV 和 Markdown 附件保留冻结字节。完整性清单见 [SHA256SUMS](SHA256SUMS)。来源和适用条件见 [PROVENANCE.md](PROVENANCE.md)。

运行入口及统一预算见 [工作簿评测规范](../../docs/workbook-harness.md)。
五组题单均只向模型提供公开任务和声明的附件。公开的 [score.py](score.py) 和 [scoring/](scoring/)
用于提交后的离线验收，运行时沙箱只读取题单声明的附件。

## 离线评分

[通用入口](score.py)覆盖 Ops10、V5-R1 和 Maintenance10 共 30 题。Audit10 使用[独立评分入口](audit10/score.py)。MB10 v4 使用[建模评分器](mb10-v4/score.py)，按[两批评分说明](mb10-v4/README.md#离线评分)合并结果。评分使用运行计划中冻结的 LibreOffice 环境，直接读取封存答卷。请从仓库根目录执行[运行与评分命令](../../README.md#4-运行真实评测)，每批使用独立的输出目录。

评分入口校验题面、附件、模型、计划和封存答卷摘要。Ops10 检查模板及写入范围，然后在基准和变更输入上逐格核对公式结果。V5-R1 独立计算业务期望，检查原表保护、业务值和决策动作，再检查变更输入下的结果。Maintenance10 逐格核对补录、交接和受保护记录，再复算本期及两组变更输入。每题全部必要条件都通过才计 1 分。逐场景计数用于解释整题判定。公开验收均为确定性脚本，无模型 API 调用。

MB10 v4 逐批输出 `scores.jsonl`、`details.json` 和 `graded-summary.json`。通用入口的输出文件包括 `scores.jsonl`、`grading-details.json`、`graded-summary.json` 和复算日志。上一版本的题面须使用对应版本评分器。参考册、历史答卷和原始轨迹继续随组内复评包保存。

## 增加一组题

1. 在本目录新建题型子目录。提交 `README.md`、`tasks.jsonl`、输入工作簿和必要的附带材料。题号全局唯一，同一题在全量和分批题单中保持一致。
2. 在组内 README 记录命题动机、能力边界、难度、数据来源、每题操作和规模、评分依据与实测。标明哪些是预期，哪些有实际证据。可参照 [Ops10](ops10/README.md)。
3. 先检查题单相对路径和 [Git 忽略规则](../../.gitignore)，为公开附件设置精确例外。更新来源表及 `SHA256SUMS`，从干净检出验证能冻结、检查和模拟。不要把 Key、原始轨迹或组内私有答案放入提交。
4. 提供匹配版本的验收脚本及运行说明，验证正确解、结构合格但业务错误的反例和变更输入。通用入口不会自动识别新增题组。新增验收逻辑或独立评分后再将结果接入 `harness.py report`。

## 发布修订

M03 明示风险从 0 起算和两项条件各加 1。修订后五组模型分别重跑。H03 保留公开题面和所有输入，在离线验收新增能区分保证金参数行的场景，并用参考解及错行引用的对照确认验收效果。
