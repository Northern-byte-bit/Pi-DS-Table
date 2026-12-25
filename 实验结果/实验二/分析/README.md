# Claude Code 和 OpenCode 的同题差异

[正文入口](../README.md) · [逐题对照](../正式结果/同题对照.csv) · [异分题单](两框架逐题异分.csv) · [框架配对](配对分差.csv) · [离线复算](复算.py)

## 同题通过情况

每款模型配对 50 题，Claude Code 和 OpenCode 按模型与题号对齐。工作簿须满足交卷条件并通过全部检查。仅交卷、评分未通过时记零分。

| 模型 | 双方通过 | 仅 Claude Code 通过 | 仅 OpenCode 通过 | 双方均未通过 |
|---|---:|---:|---:|---:|
| DeepSeek V4.1 Flash 1017 | 15 | 9 | 8 | 18 |
| Qwen4 Max | 33 | 7 | 2 | 8 |

配对固定模型与题目。Claude Code 与 OpenCode 在命令、历史管理和会话结束行为上仍有各自的实现。每题各取一次有效作答，结果反映这些配置在本批题目上的表现。

## 交卷与验收各贡献多少分差

先把题目按双方均交卷、只一方交卷、双方均未交卷分组。分差按 Claude Code 通过数减 OpenCode 通过数计算。双方均未交卷的题目净差为零。

| 模型 | Claude Code 交卷 | OpenCode 交卷 | 双方共同交卷 | 双方交卷的通过数（Claude Code / OpenCode） | 仅一方交卷的通过数（Claude Code / OpenCode） | 总分差 |
|---|---:|---:|---:|---:|---:|---:|
| DeepSeek V4.1 Flash 1017 | 41 | 38 | 35 | 22 / 21 | 2 / 2 | 1 |
| Qwen4 Max | 44 | 38 | 36 | 34 / 33 | 6 / 2 | 5 |

**DeepSeek** 的净差为 1 题。只有一方交卷时，两者各自通过 2 题。双方都交卷的 35 题中，Claude Code 通过 22 题，OpenCode 通过 21 题。逐题有 9 题只在 Claude Code 下通过，8 题只在 OpenCode 下通过。

**Qwen4 Max** 的 5 题净差由两部分组成。双方同时交卷的子集贡献 1 题，只有一方交卷的子集贡献 4 题。共同交卷集合取决于作答过程，不能据此推断预算扩大后会得到相同结果。

## 逐题轨迹

- **DeepSeek · M19**。OpenCode 在第 23 轮交卷并通过。Claude Code 第 22 至 44 轮连续执行相同的工作簿核查命令，用完了轮次。[Claude Code 轨迹](../../../实验结果/实验二/详细材料/native-window-v1/claude-code/deepseek-v4.1-flash-1017/M19/attempts/bd6d793369d6f3118fa9288c/1/trace.json) · [OpenCode 轨迹](../../../实验结果/实验二/详细材料/native-window-v1/opencode/deepseek-v4.1-flash-1017/M19/attempts/bd6d793369d6f3118fa9288c/1/trace.json)
- **Qwen4 Max · AUD-PIDS-001**。Claude Code 在第 14 轮交卷并通过。OpenCode 第 14 至 20 轮重复同一条检查命令，达到轮次上限。停机时保存的工作簿通过了草稿复评，正式表仍按未交卷计零分。[Claude Code 轨迹](../../../实验结果/实验二/详细材料/fresh40-wave1-direct/claude-code/qwen4-max/attempts/cad9030190acc476c124312b/1/trace.json) · [OpenCode 轨迹](../../../实验结果/实验二/详细材料/native-window-v1/opencode/qwen4-max/AUD-PIDS-001/attempts/cad9030190acc476c124312b/1/trace.json)

## 离线核对

按组核对时，先计算正式逐题表中得分之和，再按同题汇合两套框架；每批的分母都为 50。导出的 26 条成绩不同的配对见[逐题异分](两框架逐题异分.csv)。初始文件、题目和评分约束按任务摘要匹配。

从未交卷的文件中复核可以找出已形成可评分工作簿的运行。若双方都额外计入独立复评通过的草稿，Qwen4 Max 的两组均为 41/50。正式表仍按原交卷要求评分。该假设不能当作放宽轮数后的实测成绩。参见[草稿核验](../辅助材料/六组未交卷草稿复评/README.md)。

## 交付机制观察

Pi 有工作簿操作和显式交卷工具，原生客户端则遵循各自的工具与交付路径。固定轮次内，主动提交与接收校验反馈有助于及时完成任务。该设计只用于说明交付机制。

[Qwen4 Max 在 MB4-E06 的轨迹](../../../实验结果/实验一/协作归档/qwen/Mb10-b-qwen/live-20261223T175928Z-vm3surqt/attempts/bf6eec9e7394d59b77556cbd/1/trace.json)中，模型在第 7 轮提交后收到交付检查的反馈，在第 8 轮核对工作表，在第 9 轮完成提交。这条记录可用于观察工作簿工具如何支持交付。

## 补充核验资料

[计算明细](配对分差.csv)和[同题核对](共同交卷逐题核对.csv)保留全部归档分组。历史横向诊断见[对照记录](相对Pi的全部异分题.csv)和[评分失分证据](正常交卷失分证据.csv)。这些材料供追溯个案，正文按本页前两张表解释两套框架的异同。
