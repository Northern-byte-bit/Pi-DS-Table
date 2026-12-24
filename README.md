# Pi-DS-Table

用同一套 Pi Agent 和分档预算评测 Excel 工作流。题单负责说明做什么，XLSX 及附件提供业务数据。Agent 在隔离工作区操作整本文件，提交后由独立脚本检查原始结果和输入变化后的联动。

[浏览 50 题](benchmarks/assignment3-workbooks/README.md) · [运行规范](docs/workbook-harness.md) · [团队配置](config/team-workbook.json) · [来源与改编](benchmarks/assignment3-workbooks/PROVENANCE.md)

**5 组 50 题**，含 14 道简单题、19 道中等题和 17 道困难题。每题提供一份工作簿。点击题型查看逐题操作、数据规模及验收依据。

## 1. 题库与历史预览

**[论文实验结果](实验结果/README.md) · [§5.1 七模型成绩](实验结果/实验一/README.md) · [逐题对照与轨迹](实验结果/实验一/同题对照.md)**

下表记录早期基线与先导实验。论文采用完整 50 题，环境故障保留在分母中并单列。

**整簿基线通过 16/30（53.3%）。** 前三组使用相同配置。审计修复另有 10 题先导实验。更新与维护已完成离线验证，暂不报告模型成绩。

| 题型                                                                                | 易/中/难题数 | 记录类型 | 有效交卷  | 简单通过 | 中等通过 | 困难通过 | 整题通过      |
| --------------------------------------------------------------------------------- | -------:| ---- | -----:| ----:| ----:| ----:| ---------:|
| [Ops10 · 运营模板补全](benchmarks/assignment3-workbooks/ops10/README.md)                | 3/4/3   | 整簿基线 | 8/10  | 3/3  | 3/4  | 1/3  | 7/10（70%） |
| [V5-R1 · 业务决策与放行](benchmarks/assignment3-workbooks/v5-r1/README.md)               | 3/4/3   | 整簿基线 | 7/10  | 3/3  | 0/4  | 0/3  | 3/10（30%） |
| [MB10 v4 · 财务模型构建](benchmarks/assignment3-workbooks/mb10-v4/README.md)            | 3/3/4   | 整簿基线 | 10/10 | 3/3  | 3/3  | 0/4  | 6/10（60%） |
| [Audit10 · 财务模型审计修复](benchmarks/assignment3-workbooks/audit10/README.md)          | 2/4/4   | 轻量先导 | 10/10 | 2/2  | 4/4  | 2/4  | 8/10（80%） |
| [Maintenance10 · 更新与维护](benchmarks/assignment3-workbooks/maintenance10/README.md) | 3/4/3   | 离线验证 | —     | —    | —    | —    | 待评测       |

- **统一配置的 30 题**于 2026-12-20 使用 Pi Agent Core 1.10.0 和 `deepseek-v4.1-flash-1017`，关闭深度思考，温度 0.2。有效交卷 25/30，简单通过 9/9，中等 6/11，困难 1/10。九份有效答卷未通过业务验收，五题用尽轮次。
- **历史记录覆盖 40 题**。计入 Audit10 先导实验后，共交卷 35/40、通过 24/40（60%），简单 11/11、中等 10/15、困难 3/14。先导实验每题最多尝试三次，工具和轮次限制也不同。这个合计仅供查阅历史，不能作为统一配置的准确率。
- **维护组的 10 题**尚无可纳入的正式成绩。“—”表示未计分。新记录在每本工作簿末尾的“增量”页，详见[维护组验证记录](benchmarks/assignment3-workbooks/maintenance10/README.md#验证记录)。

**计分口径**　通过提交检查说明文件满足公开交付要求。结构、原始结果和规定的输入变更场景均通过，整题才得 1 分。预算内未交卷计 0 分。基础设施故障需单独排查，不作答错处理。

**四个模型评分结果**

| 模型                                                   | Ops10 | V5-R1 | Maint10 | Audit10 | MB10  | 通过    | 交卷  | 故障  | 准确率   |
| ---------------------------------------------------- | ----- | ----- | ------- | ------- | ----- | ----- | --- | --- | ----- |
| deepseek-v4.1-flash-1214 | 10/10 | 4/10  | 3/10    | 7/10    | 5/10  | 29/50 | 44  | 0   | 58.0% |
| deepseek-v4-pro-0813                                 | 9/10  | 4/10  | 8/10    | 9/10    | 10/10 | 40/50 | 44  | 1   | 80.0% |
| qwen4-35b-a3b                                        | 9/10  | 2/10  | 5/10    | 8/10    | 7/10  | 31/50 | 44  | 0   | 62.0% |
| qwen4-max                                            | 9/10  | 5/10  | 9/10    | 9/10    | 8/10  | 40/50 | 49  | 0   | 80.0% |

### 离线运行检查

2026-12-22 核验 [5edec0e](https://github.com/Northern-byte-bit/Pi-DS-Table/tree/5edec0efacf15932ada3a3a727c4e7aac84b7c98)。50 个唯一题号、50 本 XLSX 和 3 份随题附件均已核对。六份计划完成冻结与预检，50/50 题完成模拟交卷，Maintenance10 重复模拟也完成了 10/10。模拟使用预设工具调用，检查读表、写入、复算和封存，不计算模型得分。

| 题组            | 评分检查                              | 复现所需材料                                                                             |
| ------------- | --------------------------------- | ---------------------------------------------------------------------------------- |
| Ops10、V5-R1   | 复评 15 份历史有效答卷，逐题得分与原记录一致          | 通用评分器与对应运行目录                                                                       |
| MB10 v4       | 10 份参考解通过组内验收器自检                  | [MB10 评分器与 A/B 汇总](benchmarks/assignment3-workbooks/mb10-v4/README.md#离线评分)及对应运行目录 |
| Audit10       | 按公开规则构造的 10 份修复样例均通过复算            | 题组独立评分器                                                                            |
| Maintenance10 | 10 份只匹配原始结果的反例均被拒绝，M11 联动样例通过三个场景 | 通用评分器                                                                              |

本次用 Linux/amd64、chroot 与 seccomp 隔离，运行器和复算入口适配服务器环境，保留业务判定规则。未调用模型，也未验证下方标准 Docker 部署在不同宿主机上的稳定性。

<details>
<summary>2026-12-20 整簿基线的版本、运行开销与历史对照</summary>

- [题目和运行代码基线](https://github.com/Northern-byte-bit/Pi-DS-Table/tree/93df281d75b3f21e6dc36b5cb41ba9e95ca34441)及[公开验收器](https://github.com/Northern-byte-bit/Pi-DS-Table/tree/7632d072a4bd908a80f5a6cc4458130fb1b3807c/benchmarks/assignment3-workbooks)。两版之间题单、附件与运行逻辑相同。该轮 MB10 v4 使用组内验收器，现已公开对应的[评分代码](benchmarks/assignment3-workbooks/mb10-v4/score.py)。
- 服务器无法使用嵌套 Docker，本轮用 Linux/amd64 的 chroot 与 seccomp 隔离运行，固定 openpyxl 3.1.5、LibreOffice 26.8.1.1。复算改用同一隔离环境，业务判定规则保持原样。标准安装使用 Docker，环境指纹不同。此次 `protocol_id` 为 `e6715dc74911e797cf9914ee923b2653e85510dacbaa483731d376dfe740e968`。
- 中途按要求暂停，恢复时保留 11 条完整记录及原始交卷，运行余下 19 题。未写完的中断任务重新开始，原有超限失败保留。下表只计最终纳入的记录，无法代替服务账单。

| 批次     | 计划摘要前 12 位   | HTTP | 报告 token   | 工具调用  |
| ------ | ------------ | ----:| ----------:| -----:|
| Ops10  | e41e2f9109c9 | 352  | 5,393,088  | 414   |
| V5-R1  | 9ad4224092d9 | 443  | 8,110,619  | 476   |
| MB10 A | a437dae337e4 | 82   | 687,348    | 103   |
| MB10 B | ef7bf142dc40 | 83   | 698,438    | 97    |
| 全部     | 四批           | 960  | 14,889,493 | 1,090 |

[历史五模型对照](docs/assignment3-workbook-evaluation.md)仅覆盖 Ops10 和 V5-R1 的 20 题，使用独立运行记录。请勿把其中的 11/20 与本轮成绩拼接。

</details>

## 2. Harness 如何运行

`harness.py` 是统一入口。`plan` 冻结题面、附件、提示、模型、代码、预算与运行环境。每题从独立工作区开始，`/input` 只读，`/work` 可写。能力与难度标签用于统计和调度。整簿任务使用五种工具。

| 工具                              | 用途                                    |
| ------------------------------- | ------------------------------------- |
| `inspect_workbook`、`read_range` | 探查工作表、读取局部数据或复算稿                      |
| `bash`                          | 在沙箱内用 Python、openpyxl 等构建和修改工作簿       |
| `recalculate`                   | 以 LibreOffice 复算副本，供 `book=review` 核查 |
| `submit`                        | 检查必要区域、原表保护等公开条件，封存通过检查的工作簿           |

| 难度  | 回复上限 | 工具上限 | 秒   | 上下文字节  | 单次 / 累计输出 token |
| --- | ----:| ----:| ---:| ------:| ---------------:|
| 简单  | 20   | 48   | 480 | 55,000 | 4,096 / 28,672  |
| 中等  | 44   | 70   | 720 | 55,000 | 6,144 / 49,152  |
| 困难  | 120  | 180  | 960 | 57,344 | 7,168 / 81,920  |

同题各模型使用相同工具和上限，工具串行。上下文紧张时按完整交互组移除旧记录。团队配置每题 1 次独立尝试，HTTP 429 最多重发 1 次。每批最多 640 次请求，已报告 token 达 1,600 万时触发保护。细节以 [team-workbook.json](config/team-workbook.json) 为准。

## 3. 安装和离线检查

使用 Python 3.10+、Node 22.19+、npm 和 Docker。已有检出先确认本地改动和旧运行已保存，再用 `git pull --ff-only` 更新。首次使用在仓库根目录执行以下命令。按[镜像说明](docs/workbook-harness.md#安装)准备团队镜像，默认标签为 `spreadsheetbench-v2:pinned`。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-xlsx.txt
npm ci --ignore-scripts --no-audit --no-fund
docker info
git rev-parse HEAD
```

在同一终端按批操作，每批单独冻结、检查和模拟。MB10 v4 已提供两份题单，Audit10 可按[审计组分批说明](benchmarks/assignment3-workbooks/audit10/README.md#分批运行)生成两份题单。分批后请勿再运行十题总表。

| 题组            | `batch`                             | 含 429 重发的请求上界 |
| ------------- | ----------------------------------- | -------------:|
| Ops10         | `ops10/tasks`                       | 606           |
| V5-R1         | `v5-r1/tasks`                       | 606           |
| MB10 v4       | `mb10-v4/tasks-A`、`mb10-v4/tasks-B` | 329、353       |
| Audit10       | `audit10/tasks-A`、`audit10/tasks-B` | 353、353       |
| Maintenance10 | `maintenance10/tasks`               | 606           |

以下以 Ops10 为例，均为离线操作。Audit10 使用十题总表 `audit10/tasks` 也可模拟，但整组正式运行的请求上界为 706，可能提前触发每批 640 次的保护线。

```bash
py=.venv/bin/python
bank=benchmarks/assignment3-workbooks
batch=ops10/tasks
mkdir -p outputs
plan="outputs/$(echo "$batch" | tr / -).json"
"$py" -B harness.py plan --team --input "$bank/$batch.jsonl" \
  --config config/team-workbook.json --out "$plan"
"$py" -B harness.py check --plan "$plan"
"$py" -B harness.py simulate --plan "$plan" --out outputs
```

## 4. 运行真实评测

确认账户可用额度及调用费用。按提示输入自己的百炼北京工作空间 Base URL 和 Key，或在进程环境提供 `BAILIAN_BASE_URL` 与 `DASHSCOPE_API_KEY`。不要把密钥或私有日志提交到仓库。

```bash
"$py" -B harness.py run --plan "$plan" --trace --out outputs
```

**离线评分**　将下方 `run` 替换为刚才打印的实际 `live-...` 目录。五组都可用通用入口 `score.py` 的以下命令判分（MB10 由适配器转发到本组验收规则）；MB10 若要走 `combine.py` 成对汇总，仍需用 `"$bank/mb10-v4/score.py"` 出含 `details.json` 的批次结果，见 [A/B 两批评分并汇总](benchmarks/assignment3-workbooks/mb10-v4/README.md#离线评分)。五组正式评分均无需组内答案文件。

```bash
run=outputs/live-REPLACE_ME
grade="$run-grade"
"$py" -B "$bank/score.py" --run "$run" --out "$grade"
"$py" -B harness.py report --run "$run" --scores "$grade/scores.jsonl"
```

按批保存 `plan.json`、`run.json`、`predictions.jsonl`、封存答卷、轨迹与评分明细。出现拦截或运行错误时先看[异常排查](docs/blocks.md)，改题后重新冻结。

## 5. 组员协作与其他接口

- **新增题组**　按[题库目录约定](benchmarks/assignment3-workbooks/README.md#增加一组题)提交任务、附件、来源、验收方式和组内说明。各组可自行更新目录内的 README。当前题库覆盖模板补全、业务决策与放行、模型构建、审计修复及更新与维护。
- **命题与兼容接口**　[命题方法](docs/authoring.md)、[区域级 XLSX 与 JSONL](docs/xlsx.md)、[通用协议与预算依据](docs/protocol.md)供旧题及轻量接口使用。当前 50 题使用[整簿协议](docs/workbook-harness.md)，请勿混用配置。

<details>
<summary>轻量 JSON 演示与开发者自检</summary>

下面的演示行与 [命题示例](docs/authoring.md) 对应，不计入题库成绩。

```json
{"id":"demo-fill-01","capability":"模板补全","difficulty":"easy","prompt":"读取报价表。第 1 行为表头，A 至 D 列依次为编号、数量、单价、金额，单位为元。只补 D2 和 D3，金额等于数量乘单价，输出数值。提交 JSON 对象，edits 是数组，每项含 sheet、cell、value。每格只出现一次，顺序不限，不得改动其余单元格。","resources":{"报价表":[["编号","数量","单价","金额"],["X",3,12,null],["Y",2,17,null]]},"deliverable":{"type":"json","name":"edits.json","required_keys":["edits"]}}
```

```bash
.venv/bin/python -B -m unittest discover -s tests -p 'test_*.py'
.venv/bin/python -B -m unittest discover -s benchmarks/assignment3-workbooks/audit10 -p 'test_score.py'
PIDS_PYTHON="$PWD/.venv/bin/python" node --test tests/*.mjs
```

</details>
