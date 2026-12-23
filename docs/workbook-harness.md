# 统一工作簿评测协议

整簿任务使用统一的 Pi Agent Core、工作簿工具、预算与答卷封存机制。公开输入在 [五十题题库](../benchmarks/assignment3-workbooks/README.md)，按题型分别冻结。每题的新沙箱仅挂载该题的工作簿和公开附件。

## 安装

在 Linux、macOS 或 WSL 使用 Node 22.19+、Python 3.10+、npm 和 Docker。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-xlsx.txt
npm ci --ignore-scripts --no-audit --no-fund
docker info
```

整簿路径默认使用本机 Docker 标签 `spreadsheetbench-v2:pinned`，期望镜像内有 Python、openpyxl 和 LibreOffice。当前实验用 Linux/amd64、openpyxl 3.1.5、LibreOffice 26.8.1.1。可从 SpreadsheetBench 2 的 [该冻结 Docker 构建配方](https://github.com/RUCKBReasoning/SpreadsheetBench-2/blob/3f71185636520f659f1edf303bd1b4d5451bb46b/SWE-agent/spreadsheet.Dockerfile) 构建。团队已有同一镜像归档时，直接用 Docker 加载归档。Runner 在计划中记录镜像实际 ID 和操作系统架构。在需要对照已有结果时应核对它们，标签相同不足以验证镜像一致。用 `PIDS_WORKBOOK_IMAGE` 指定团队预备的本地镜像。

本分支在每题隔离的 `/work` 内让复算临时目录沿用工作区权限，并让宿主机能够读取复算副本，避免容器用户与本机用户不同导致读取或清理失败。该调整只涉及工作区内的临时文件，工具接口和预算保持不变。

## 端到端流程

```mermaid
flowchart LR
  P[公开题单与输入] --> F[冻结题面、附件摘要、模型及预算]
  F --> W[每题创建无网络 Docker 工作区]
  W --> A[Pi 与指定模型对话]
  A --> T[inspect_workbook / read_range / bash / recalculate]
  T --> A
  A --> S[submit 校验公开条件并封存]
  S --> G[独立验收器复算副本]
  G --> R[按计划、模型与题号汇总]
```

- `plan` 冻结任务、附件、系统提示、模型设置、预算、代码和镜像。计划摘要变化后重新冻结。计划里只包含公开输入。
- `check` 检查依赖、初始提示负荷和 Docker 镜像。 `simulate` 用固定工具调用验证流程，完全离线，产物不上正式成绩。
- `run` 每题建立一处工作区。 `/input` 是只读原件，`/work` 是可写目录。模型可以查看工作表和区域，或用 Bash、Python、openpyxl 在工作区写出 `/work/output.xlsx`。
- `recalculate` 用固定镜像复算独立副本。 `read_range` 的 `book=review` 读取对应编辑稿的复算数值。正式配置保留交付进度反馈和有界兜底，工具范围不因模型变化。
- `submit` 校验公开的原表保留要求、必填项、可写范围和必填公式错误，随后以摘要锁定提交的工作簿。模型不会收到独立验收的隐藏扰动或期望值。
- 离线验收器对封存原件的副本施加各场景输入并复算，按题包规则检查结构、受保护区域及业务输出。 `report` 按题号、模型、计划和答卷摘要关联结果与外部 `scores.jsonl`。预算内未交付计为端到端失败，基础设施故障使该对照未完成。

## 冻结及执行示例

```bash
.venv/bin/python -B harness.py plan --team \
  --input benchmarks/assignment3-workbooks/ops10/tasks.jsonl \
  --config config/team-workbook.json --out ops10-ds.json
.venv/bin/python -B harness.py check --plan ops10-ds.json
.venv/bin/python -B harness.py simulate --plan ops10-ds.json --out outputs
.venv/bin/python -B harness.py run --plan ops10-ds.json --trace --out outputs
```

改用 `benchmarks/assignment3-workbooks/v5-r1/tasks.jsonl` 可冻结业务决策组。审计修复组和更新与维护组的题单分别为同级的 `audit10/tasks.jsonl`、`maintenance10/tasks.jsonl`。财务模型构建组按 [MB10 v4 分批说明](../benchmarks/assignment3-workbooks/mb10-v4/完整题面.md#分批运行) 使用两份题单，分别冻结和运行。一次正式计划建议只运行一个模型和一个批次。DeepSeek V4.1 Flash 1017 使用本人百炼北京工作空间，在本机交互输入凭据，或用 `BAILIAN_BASE_URL` 和 `DASHSCOPE_API_KEY` 传入。

补充对照省略 `--team`，用 `--models` 指定 `gpt-5.6-luna`、`gpt-5.6-sol`、`gpt-6.1-sol` 或 `gpt-6.2-sol` 中的一个已授权模型。GPT 对照使用本机 Codex ChatGPT 登录及 low 推理档。各模型实际服务及可用性随账号决定。

| 档位 | 秒 | 模型回复上限 | 工具调用上限 |
| --- | ---: | ---: | ---: |
| easy | 480 | 20 | 48 |
| medium | 720 | 44 | 70 |
| hard | 960 | 120 | 180 |

单轮与累计生成预算、上下文、服务重发及批次总量见 [team-workbook.json](../config/team-workbook.json)。正常交付的评分结果用 `.venv/bin/python -B harness.py report --run <运行目录> --scores <scores.jsonl>` 汇总。保留 `plan.json`、`run.json`、`predictions.jsonl` 和所需封存文件供核对。

五组 50 题均可用[公开的离线评分入口](../benchmarks/assignment3-workbooks/README.md#离线评分)生成 `scores.jsonl`。Ops10、V5-R1 和 Maintenance10 使用同一入口和冻结的复算引擎，各自执行对应的业务验收。Audit10 使用 [audit10/score.py](../benchmarks/assignment3-workbooks/audit10/score.py)，MB10 v4 使用 [mb10-v4/score.py](../benchmarks/assignment3-workbooks/mb10-v4/score.py) 和 [A/B 汇总](../benchmarks/assignment3-workbooks/mb10-v4/README.md#离线评分)。生成沙箱只加载公开题单和其声明的附件。[建模参考公式（含解答，仅供报告）](MB10-formulas.md)独立存放，评分时不读取。盲测不能把整个仓库交给作答的 Agent。参考答案工作簿与历史运行产物随课内评测包共享。
