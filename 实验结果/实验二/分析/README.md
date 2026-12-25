# §5.2 同一模型换框架，失分发生在哪一步？

[回到正式成绩](../README.md) · [同题差异](相对Pi的全部异分题.csv) · [验收证据](正常交卷失分证据.csv) · [六组草稿检查](../辅助材料/六组未交卷草稿复评/README.md)

## 正文建议稿

**同一模型在不同框架上的交付表现。** 我们固定模型与题目，在 Pi、Claude Code、OpenCode 三个框架中比较 50 道工作簿任务的单次通过数。DeepSeek V4.1 Flash 1017 分别通过 27、25、23 题；Qwen4 Max 分别通过 40、40、25 题。Qwen4 Max 在 Pi 与 Claude Code 上总分相同，但只有 36 题共同通过，两者各自还有 4 题优于对方。因此，框架对不同题目的影响会相互抵消。

**正常交卷后仍有失分。** 将每套框架与同模型的 Pi 逐题配对。DeepSeek 上，Pi 通过而 Claude Code 未通过的 6 题里，4 题已经正常交卷；OpenCode 对应的 10 题里，6 题已正常交卷。十份答卷的最后回复均正常结束，其中九份在作答期间也没有删减历史消息。以维护题 M15 为例，Claude Code 在第 12 轮写入查找公式后交卷，违反了交接编号须为静态文本的约定。OpenCode 在第 10 轮交卷，跨表引用语法使公式重算报错。两次运行均有剩余轮次和时间。此类失分直接来自交付内容与任务要求不符，单凭轮次、上下文或时间耗尽无法解释。

**交付中断对不同模型的影响。** Qwen4 Max 的情况不同。在 Pi 通过而 OpenCode 未通过的 19 题里，18 题未能交卷。对其中可核验的 16 份封存草稿按原评分器复评，12 份已经满足全部验收条件。若同样认可三个框架留存且通过的草稿，Pi、Claude Code、OpenCode 分别通过 41、42、37 题，Pi 与 OpenCode 的差距从 15 题缩到 4 题。这个核对衡量终止时工作簿的质量。它无法确定延长作答时间后会提交哪份文件，也不能把剩下的 4 题全部归于框架的推理能力。正式排名始终按有效交卷统计。

---

## 一、把净分差还原成同题胜负

分析单位是同一模型在同一道题上的两次独立作答。表中“通过”都指整题验收通过。每行包含 50 道题。**净分差 = 仅 Pi 通过 − 仅对方通过**。这里把“仅 Pi 通过”再按对方的回执拆成两列，避免把所有落后都解释成同一个原因。

| 模型 | 对方 | 仅 Pi 通过 | 其中对方已交但错 | 其中对方未交 | 仅对方通过 | Pi 净领先 |
|---|---|---:|---:|---:|---:|---:|
| DeepSeek | Claude Code | 6 | 4 | 2 | 4 | 2 |
| DeepSeek | OpenCode | 10 | 6 | 4 | 6 | 4 |
| Qwen4 Max | Claude Code | 4 | 0 | 4 | 4 | 0 |
| Qwen4 Max | OpenCode | 19 | 1 | 18 | 4 | 15 |

以上 39 次 Pi 单侧通过中，11 次对方交卷后判错、28 次未交卷。反过来，另两套框架也有 18 次通过了 Pi 没通过的题。一道题可能同时出现在两组比较里。例如，DeepSeek 的 M15 在表中贡献了两份不同的失败答卷。所有异分组合共 57 条，见[逐题索引](相对Pi的全部异分题.csv)。

### 同题都交卷时，差距还剩多少？

只取同题双方均交卷的记录，比较各自在这批题中通过了多少。用两边在这一子集中的分差，再加上只有一方有效交卷时产生的分差，可精确还原正式总分差。

| 模型 | 对方 | 共同交卷 | 其中 Pi 通过 | 其中对方通过 | 共同交卷净差 | 只一方交卷净差 | 正式净差 |
|---|---|---:|---:|---:|---:|---:|---:|
| DeepSeek | Claude Code | 34 | 25 | 23 | +2 | 0 | +2 |
| DeepSeek | OpenCode | 34 | 23 | 23 | 0 | +4 | +4 |
| Qwen4 Max | Claude Code | 42 | 36 | 39 | −3 | +3 | 0 |
| Qwen4 Max | OpenCode | 27 | 22 | 24 | −2 | +17 | +15 |

- **DeepSeek × Claude Code**：两边都交卷时，Pi 独过 4 题，Claude Code 独过 2 题。只一方交卷时各赢 2 题，恰好抵消。因此，Pi 净多过的两题来自共同交卷部分。
- **DeepSeek × OpenCode**：两边都交卷时各有 6 题胜过对方，总数持平。OpenCode 的 6 份错误交卷能证明存在验收问题，但它们在净分差中被另外 6 次反向获胜抵消。净差 4 题来自单方交卷。
- **Qwen4 Max × Claude Code**：共同交卷部分 Claude Code 多过 3 题，Pi 在单方交卷部分多过 3 题。只看 40/50 的平局会漏掉这个差别。
- **Qwen4 Max × OpenCode**：共同交卷部分 OpenCode 多过 2 题，Pi 在单方交卷部分多过 17 题。OpenCode 总共只交卷 28 次，其中 25 份通过。用 25/28 和 Pi 的 40/49 比较，会把 OpenCode 未交的 22 道题排除，无法代表整套表现。

### 再收紧条件：双方都交卷，且都没有删除历史消息

在共同交卷的同题集合内，再剔除任意一方曾由控制器删除历史消息组的记录。此处依据每次调用的历史裁剪标记，同时核对回执中的累计删除组数。每行只保留两套框架都满足条件的题号。

| 模型 | 对照框架 | 符合条件 | Pi 通过 | 对方通过 |
|---|---|---:|---:|---:|
| DeepSeek | Claude Code | 31 | 23 | 22 |
| DeepSeek | OpenCode | 31 | 23 | 20 |
| Qwen4 Max | Claude Code | 24 | 23 | 24 |
| Qwen4 Max | OpenCode | 17 | 16 | 16 |

即使收紧到这一步，DeepSeek 在两套原生框架上都还有正常交卷的错误；Qwen4 Max 则没有表现出 Pi 对已交卷答卷的稳定优势。[共同交卷逐题核对](共同交卷逐题核对.csv)保留双方分数和历史删除标记，未观测到历史删除不等于没有信息遗漏。

共同交卷是由运行过程决定的筛选条件。不同框架能交卷的题并非随机样本，以上是逐题核算的差值，不能直接当作框架能力的因果效应。其余框架组合也可在[六组配对分差](配对分差.csv)中核对。

## 二、哪些错误可以排除「被硬上限直接截断」？

对 11 份 Pi 通过、另一框架已交但判错的答卷，同时检查最后一轮、运行回执和计划预算。**11 份全部以 `stop` 结束，末轮没有新的工具请求，随后交卷。** 它们最多用了 60% 的回复轮次和 13% 的整题时间。工具报错数均为 0，回复轮次、工具数、整题时间、最大请求字节、累计输入和累计输出都低于相应上限。10 份未触发历史消息删除。DeepSeek × Claude Code 的 SBD04 曾删去 3 组历史，因此保留上下文影响的可能。

这些证据可以排除该次运行被硬上限强制终止。模型仍可能受到提示、可见历史或主动节约预算的影响。下列链接指向正式答卷、调用、评分明细；[11 份证据表](正常交卷失分证据.csv)还保留对应的 Pi 答卷和冻结计划。

### M15：同一张表，两种不同的错误

题面要求在“交接”表填入静态编号，只有指定的计算列写公式。DeepSeek 在 Pi 上用 14 轮通过。Claude Code 和 OpenCode 都在容易题的 20 轮、480 秒以内结束。

| 框架 | 运行记录 | 工作簿与验收结果 |
|---|---|---|
| Pi | 14 轮，35 秒 | `交接!B2` 保存文本 `RQ0355`。`目录!G2` 用 `参数!$B$2` 引用阈值。 |
| Claude Code | 12 轮，40.6 秒 | `交接!B2` 写了 `VLOOKUP`。即便当前能查到编号，交接时要求把这次决定固定为文本，验收在交接值检查处失败。 |
| OpenCode | 10 轮，59.1 秒 | `目录!G2` 中跨表引用写成 `$参数.$B$2`，Calc 重算得到 `#NAME?`。原始数据仅通过 1/98 项检查。 |

两份失分答卷分别错在交接方式和公式语法。追查时，先看任务的“交付约定”，再打开 B2 的单元格类型和 G2 的公式。[DeepSeek 全题原件](../案例/deepseek-v4.1-flash-1017.md) · [维护题题单](../../../benchmarks/assignment3-workbooks/maintenance10/tasks.jsonl)

### ops-E01 和 ops-H03：模型执行了验证，但验证没有发现业务错误

- **ops-E01（DeepSeek × OpenCode）**。评分器要求 `CalcA!B4` 先汇总三项货值。Pi 与 Claude Code 写入 `SUM(RawA!B4:D4)`。OpenCode 在这个中间格又乘了一次查表得到的费率，结果为 369.746，预期为 14,221。它在第 12/20 轮、约 34/480 秒时宣布结果与独立的 Python 计算吻合。自检和答案使用相同的错误解释时，一致性检查也会放过错误。
- **ops-H03（DeepSeek × OpenCode）**。题面要求按批次取结算参数。Pi 与 Claude Code 按 B 组编号匹配政策行，OpenCode 在 `CalcB!C12` 固定引用 `Policy!$C$9`，实际得到 3.84，预期为 4.80。它只用了 13/120 轮、约 76/960 秒。基础场景已错，重算成功不能保证取对参数。

[模板题题单](../../../benchmarks/assignment3-workbooks/ops10/tasks.jsonl) · [两题失败单元格与轨迹](正常交卷失分证据.csv)

### ops-M03：业务数值之外还有模板要求

Qwen4 Max × OpenCode 在第 11/44 轮正常交卷，耗时约 89/720 秒。`Summary!B4` 的数字格式编号由 4 变为 164，原验收器在模板保留环节判 0。Pi 和 Claude Code 同题通过。这是 Qwen4 Max 的 19 个 Pi 单侧胜例中，唯一一份 OpenCode 正常交付后失分的文件。[Qwen4 Max 全题原件](../案例/qwen4-max.md)

### 还有哪些同题交卷错误？

| 模型与框架 | 题号 | 原验收器定位 |
|---|---|---|
| DeepSeek × Claude Code | AUD-PIDS-007 | 原件保护检查返回 `unsupported_workbook_extension`，未进入后续情景验收。 |
| DeepSeek × Claude Code | M17 | 结算表 E12 应为 160.6，实际为 0。 |
| DeepSeek × Claude Code | SBD04 | 整改复核第 2 行第 3 列应为 2,591,012，实际为 2,590,515。该轨迹有历史裁剪。 |
| DeepSeek × OpenCode | AUD-PIDS-008 | Credit Metrics!D9 的实际值约 18.1245，预期约 16.5909。 |
| DeepSeek × OpenCode | ops-E02 | CalcB!C4 应为 10.0964，实际为 9.979。 |
| DeepSeek × OpenCode | ops-M02 | CalcA!D4 应为 5,292，实际为 0。 |

表中每项给出首个可定位的验收差异。一份答卷可能有多个错误。所有 11 份工作簿涉及 10 个不同题号。这些例子表明框架下的工作流程会出现不同的错误，单次输出不足以把错误归于某个特定软件组件。

## 三、预算和交付在哪里起作用？

三套运行配置按易、中、难分别分配 20/44/120 次模型回复、48/70/180 次工具调用、480/720/960 秒和 55,000/55,000/57,344 字节的单次上下文窗口。执行时会清理部分历史记录，题内还设累计输入、输出等限额。模型调用的成本取决于工具说明、历史消息、工具返回和客户端行为。

| 模型 | 框架 | 交卷 | 交卷后未过 | 轮次 | 上下文 | 时间 | 输出 | 交付物无效 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| DeepSeek | Pi | 44 | 17 | 6 | 0 | 0 | 0 | 0 |
| DeepSeek | Claude Code | 39 | 14 | 9 | 1 | 0 | 0 | 1 |
| DeepSeek | OpenCode | 36 | 13 | 12 | 2 | 0 | 0 | 0 |
| Qwen4 Max | Pi | 49 | 9 | 1 | 0 | 0 | 0 | 0 |
| Qwen4 Max | Claude Code | 43 | 3 | 3 | 1 | 2 | 1 | 0 |
| Qwen4 Max | OpenCode | 28 | 3 | 12 | 8 | 2 | 0 | 0 |

轮次至交付物无效五列是未交卷的互斥终止状态。三种工作簿交付机制不同：Pi 有显式 `submit`，两个原生框架在客户端正常退出后封存指定工作簿。写出文件和结束运行之间还可能继续调用模型。

1. **已写对但没结束：MB4-E06。** Qwen4 Max × Claude Code 第 19 轮后已打印答卷路径和验证完成信息，第 20 轮又执行 `true`，描述为 `End of task`，耗尽模型回复数。Pi 第 9 轮通过。Claude Code 与 OpenCode 封存的两份草稿都通过了独立复评。[Claude Code 草稿](../辅助材料/六组未交卷草稿复评/逐题证据/Qwen_claude-code_MB4-E06.json) · [OpenCode 草稿](../辅助材料/六组未交卷草稿复评/逐题证据/Qwen_opencode_MB4-E06.json)
2. **检查输出太长：AUD-PIDS-001。** Qwen4 Max × OpenCode 第 7 轮前已写出文件。最后一次检查打印大量格式差异，工具输出约 38,095 字节；首轮请求已占 25,052 字节。两者合计超过该题 55,000 字节窗口。网关记录为 `context_limit`，停止时文件通过全部评分。在这 50 题里，Qwen4 Max × OpenCode 通过 3 道审计修复题，另外 6 份审计草稿均通过复评。[轨迹](../详细材料/fresh40-wave1-direct/opencode/qwen4-max/attempts/cad9030190acc476c124312b/1/trace.json) · [评分明细](../辅助材料/六组未交卷草稿复评/逐题证据/Qwen_opencode_AUD-PIDS-001.json)
3. **有文件但验收仍失败：ops-H02。** Qwen4 Max × OpenCode 在 120 轮耗尽时留有工作簿，原始场景中 882 项只通过 610 项。原始数据中 CalcA!C5 应为 3，实际为 0。仅把文件提前封存，仍然得 0 分。[逐项验收](../辅助材料/六组未交卷草稿复评/逐题证据/Qwen_opencode_ops-H02.json)
4. **时间耗尽：MB4-H10。** Qwen4 Max × OpenCode 在第 104 轮后发出的请求只剩约 2.7 秒，已用完 960 秒整题预算。这一题的草稿通过复评。把它按时间上限记 0，避免把所有末次请求超时都归为网络中断。[超时与补测规则](../修订记录/README.md) · [草稿明细](../辅助材料/六组未交卷草稿复评/逐题证据/Qwen_opencode_MB4-H10.json)

### 为什么同一套预算下，可用于检查和交卷的轮数会不同？

按每组 50 题统计首次请求中服务商报告的输入 token 中位数，并逐轮数工具调用。DeepSeek 的三个框架依次为 1,172、4,557、6,198，Qwen4 Max 依次约 1,120、4,475、6,147。Pi 两款模型合计 98/100 题出现过一条回复调用多个工具的情形，Claude Code 为 7/100，OpenCode 为 9/100。一次回复中列出多个工具不意味着并行执行。这些差异会影响框架在共同限额内能完成多少次读表和复查，不能单独换算成损失题数。[原始统计](六组交卷与预算.csv)

## 四、把正确草稿计入后，剩余差距怎么读？

以下为**停止时工作簿质量的辅助分析**。只将哈希核验且离线通过的草稿额外记 1 分。假设计分与正式成绩分开存放，无原件的题维持原分，分母仍为 50。

| 模型 | Pi | Claude Code | OpenCode | 三者最高与最低差 |
|---|---:|---:|---:|---:|
| DeepSeek 正式 | 27 | 25 | 23 | 4 题 |
| DeepSeek 计入通过草稿 | 27 | 26 | 23 | 4 题 |
| Qwen4 Max 正式 | 40 | 40 | 25 | 15 题 |
| Qwen4 Max 计入通过草稿 | 41 | 42 | 37 | 5 题 |

Qwen4 Max 的差异集中在 OpenCode。以 Pi 为参照，19 道 Pi 独过题中，OpenCode 有 18 道没有交卷（10 次轮次、7 次上下文、1 次时间），其中 12 份草稿可通过。反向的 4 道题里，Pi 也有一份可通过草稿（M19），所以假设差距为 **15 − 12 + 1 = 4 题**。当同样考虑 Claude Code 的两份正确草稿，它对 OpenCode 的优势从 15 题变为 5 题。在这组里，限额与交付条件对结果有明显影响。

DeepSeek 的 Claude Code 有一份正确草稿（M19），OpenCode 可核验的 3 份都没有通过。Pi 的 M12、M20、MB4-H05、MB4-M05 仅有摘要，原件缺失。如果这 4 份都能找回，Pi 按相同规则可能得到 27–31 题。这个范围不能涵盖从未封存的记录，也没有消除其他框架封存率差异。

[61 条清单](../辅助材料/六组未交卷草稿复评/全部未交卷清单.csv) · [逐题验收与对照](../辅助材料/六组未交卷草稿复评/README.md) · [旧 16 条的独立复查](../辅助材料/草稿离线复评/README.md)

## 五、该如何限定结论

本比较固定模型版本、表格题集与验收口径，每套框架只取一次有效运行。模型温度为 0.2，关闭思考。Claude Code 和 OpenCode 通过适配器访问模型，保留各自客户端产生的消息历史和工具定义。权限修复、重算容器、服务入口等变化见[修订记录](../修订记录/README.md)和[运行版本表](../辅助材料/运行版本.csv)。Pi 沿用既有基线，实验二中的 M11 和 M19 采用首次有效补测。

正式成绩评价预算内能否完成全部交付责任。草稿复评只检验已封存的文件，不改变代理实际看到的上下文、调用次数或剩余时间。正常结束且内容错误的案例能排除该次因耗尽上限被强制切断的解释。端到端总分差仍受交卷、预算、客户端、模型采样和作答质量共同影响。**没有运行放宽预算的实验，无法从这批材料推断移除上限后的框架排名。**

## 离线复查

本目录的六张 CSV 均由[复算脚本](复算.py)从正式表、原轨迹、回执、评分和诊断文件中抽取。在实验二目录运行 `python3 分析/复算.py` 核对。若上游材料经确认发生修订，可用 `--write` 仅重建派生 CSV。其余入口见[实验二目录](../README.md)。

### 从差异表直接打开工作簿

下表只列出 Pi 通过而原生框架正常交卷未通过的 11 份文件。每行给出同题 Pi 对照、错误答卷、最末一次模型调用所在轨迹以及评分记录。批量记录按题号和模型筛选，同一框架有多个历史版本时，以[正式表](../逐题结果.csv)列出的答卷哈希为准。

| 模型 | 框架 | 题号 | 直接证据 |
|---|---|---|---|
| DeepSeek | Claude Code | AUD-PIDS-007 | [Pi 答卷](../../../release-package/audit10/AUD-PIDS-007/repeat-1/output.xlsx) · [未过答卷](../../../实验结果/实验二/详细材料/final56-B28-direct/claude-code/deepseek-v4.1-flash-1017/attempts/17dee6e32a54dc3a86177a90/1/artifacts/output.xlsx) · [评分](../../../实验结果/实验二/详细材料/final56-B28-direct/claude-code/deepseek-v4.1-flash-1017/grading/AUD-PIDS-007.json) · [轨迹](../../../实验结果/实验二/详细材料/final56-B28-direct/claude-code/deepseek-v4.1-flash-1017/attempts/17dee6e32a54dc3a86177a90/1/trace.json) · [回执](../../../实验结果/实验二/详细材料/final56-B28-direct/claude-code/deepseek-v4.1-flash-1017/attempts/17dee6e32a54dc3a86177a90/1/outcome.json) · [预算](../../../实验结果/实验二/详细材料/final56-B28-direct/claude-code/deepseek-v4.1-flash-1017/plan.json) |
| DeepSeek | Claude Code | M15 | [Pi 答卷](../../../release-package/maintenance10/M15/repeat-1/output.xlsx) · [未过答卷](../../../实验结果/实验二/详细材料/final56-C28-keyB-direct/claude-code/deepseek-v4.1-flash-1017/attempts/b5e980a17e8de652dd96bdcb/1/artifacts/output.xlsx) · [评分](../../../实验结果/实验二/详细材料/final56-C28-keyB-direct/claude-code/deepseek-v4.1-flash-1017/grading/M15.json) · [轨迹](../../../实验结果/实验二/详细材料/final56-C28-keyB-direct/claude-code/deepseek-v4.1-flash-1017/attempts/b5e980a17e8de652dd96bdcb/1/trace.json) · [回执](../../../实验结果/实验二/详细材料/final56-C28-keyB-direct/claude-code/deepseek-v4.1-flash-1017/attempts/b5e980a17e8de652dd96bdcb/1/outcome.json) · [预算](../../../实验结果/实验二/详细材料/final56-C28-keyB-direct/claude-code/deepseek-v4.1-flash-1017/plan.json) |
| DeepSeek | Claude Code | M17 | [Pi 答卷](../../../release-package/maintenance10/M17/repeat-1/output.xlsx) · [未过答卷](../../../实验结果/实验二/详细材料/tmp-fix-wave20-dashscope/claude-code/deepseek-v4.1-flash-1017/attempts/b8b6ecb8bbe5dc9db03de079/1/artifacts/output.xlsx) · [评分](../../../实验结果/实验二/详细材料/tmp-fix-wave20-dashscope/claude-code/deepseek-v4.1-flash-1017/grading/M17.json) · [轨迹](../../../实验结果/实验二/详细材料/tmp-fix-wave20-dashscope/claude-code/deepseek-v4.1-flash-1017/attempts/b8b6ecb8bbe5dc9db03de079/1/trace.json) · [回执](../../../实验结果/实验二/详细材料/tmp-fix-wave20-dashscope/claude-code/deepseek-v4.1-flash-1017/attempts/b8b6ecb8bbe5dc9db03de079/1/outcome.json) · [预算](../../../实验结果/实验二/详细材料/tmp-fix-wave20-dashscope/claude-code/deepseek-v4.1-flash-1017/plan.json) |
| DeepSeek | Claude Code | SBD04 | [Pi 答卷](../../../release-package/v5-r1/SBD04/repeat-1/output.xlsx) · [未过答卷](../../../实验结果/实验二/详细材料/tmp-fix-wave20-next5-dashscope/claude-code/deepseek-v4.1-flash-1017/attempts/b012c8316f59fd2e15d91bbd/1/artifacts/output.xlsx) · [评分](../../../实验结果/实验二/详细材料/tmp-fix-wave20-next5-dashscope/claude-code/deepseek-v4.1-flash-1017/grading/SBD04.json) · [轨迹](../../../实验结果/实验二/详细材料/tmp-fix-wave20-next5-dashscope/claude-code/deepseek-v4.1-flash-1017/attempts/b012c8316f59fd2e15d91bbd/1/trace.json) · [回执](../../../实验结果/实验二/详细材料/tmp-fix-wave20-next5-dashscope/claude-code/deepseek-v4.1-flash-1017/attempts/b012c8316f59fd2e15d91bbd/1/outcome.json) · [预算](../../../实验结果/实验二/详细材料/tmp-fix-wave20-next5-dashscope/claude-code/deepseek-v4.1-flash-1017/plan.json) |
| DeepSeek | OpenCode | AUD-PIDS-008 | [Pi 答卷](../../../release-package/audit10/AUD-PIDS-008/repeat-1/output.xlsx) · [未过答卷](../../../实验结果/实验二/详细材料/repair-first-valid/opencode/deepseek-v4.1-flash-1017/AUD-PIDS-008/attempts/d32f8e043d2a461d9ad50e24/1/artifacts/output.xlsx) · [评分](../../../实验结果/实验二/详细材料/repair-first-valid/opencode/deepseek-v4.1-flash-1017/AUD-PIDS-008/grading/AUD-PIDS-008.json) · [轨迹](../../../实验结果/实验二/详细材料/repair-first-valid/opencode/deepseek-v4.1-flash-1017/AUD-PIDS-008/attempts/d32f8e043d2a461d9ad50e24/1/trace.json) · [回执](../../../实验结果/实验二/详细材料/repair-first-valid/opencode/deepseek-v4.1-flash-1017/AUD-PIDS-008/attempts/d32f8e043d2a461d9ad50e24/1/outcome.json) · [预算](../../../实验结果/实验二/详细材料/repair-first-valid/opencode/deepseek-v4.1-flash-1017/AUD-PIDS-008/plan.json) |
| DeepSeek | OpenCode | M15 | [Pi 答卷](../../../release-package/maintenance10/M15/repeat-1/output.xlsx) · [未过答卷](../../../实验结果/实验二/详细材料/pass-at-1/opencode/deepseek-v4.1-flash-1017/attempts/b5e980a17e8de652dd96bdcb/1/artifacts/output.xlsx) · [评分](../../../实验结果/实验二/详细材料/pass-at-1/opencode/deepseek-v4.1-flash-1017/grading/M15.json) · [轨迹](../../../实验结果/实验二/详细材料/pass-at-1/opencode/deepseek-v4.1-flash-1017/attempts/b5e980a17e8de652dd96bdcb/1/trace.json) · [回执](../../../实验结果/实验二/详细材料/pass-at-1/opencode/deepseek-v4.1-flash-1017/attempts/b5e980a17e8de652dd96bdcb/1/outcome.json) · [预算](../../../实验结果/实验二/详细材料/pass-at-1/opencode/deepseek-v4.1-flash-1017/plan.json) |
| DeepSeek | OpenCode | ops-E01 | [Pi 答卷](../../../release-package/ops10/ops-E01/repeat-1/filled.xlsx) · [未过答卷](../../../实验结果/实验二/详细材料/final56-B28-direct/opencode/deepseek-v4.1-flash-1017/attempts/12802f67c30255c0fca23242/1/artifacts/filled.xlsx) · [评分](../../../实验结果/实验二/详细材料/final56-B28-direct/opencode/deepseek-v4.1-flash-1017/grading/ops-E01.json) · [轨迹](../../../实验结果/实验二/详细材料/final56-B28-direct/opencode/deepseek-v4.1-flash-1017/attempts/12802f67c30255c0fca23242/1/trace.json) · [回执](../../../实验结果/实验二/详细材料/final56-B28-direct/opencode/deepseek-v4.1-flash-1017/attempts/12802f67c30255c0fca23242/1/outcome.json) · [预算](../../../实验结果/实验二/详细材料/final56-B28-direct/opencode/deepseek-v4.1-flash-1017/plan.json) |
| DeepSeek | OpenCode | ops-E02 | [Pi 答卷](../../../release-package/ops10/ops-E02/repeat-1/filled.xlsx) · [未过答卷](../../../实验结果/实验二/详细材料/repair-first-valid/opencode/deepseek-v4.1-flash-1017/ops-E02/attempts/986af8bc55a1d76ba6920e46/1/artifacts/filled.xlsx) · [评分](../../../实验结果/实验二/详细材料/repair-first-valid/opencode/deepseek-v4.1-flash-1017/ops-E02/grading/ops-E02.json) · [轨迹](../../../实验结果/实验二/详细材料/repair-first-valid/opencode/deepseek-v4.1-flash-1017/ops-E02/attempts/986af8bc55a1d76ba6920e46/1/trace.json) · [回执](../../../实验结果/实验二/详细材料/repair-first-valid/opencode/deepseek-v4.1-flash-1017/ops-E02/attempts/986af8bc55a1d76ba6920e46/1/outcome.json) · [预算](../../../实验结果/实验二/详细材料/repair-first-valid/opencode/deepseek-v4.1-flash-1017/ops-E02/plan.json) |
| DeepSeek | OpenCode | ops-H03 | [Pi 答卷](../../../release-package/ops10/ops-H03/repeat-1/filled.xlsx) · [未过答卷](../../../实验结果/实验二/详细材料/tmp-fix-wave20-dashscope/opencode/deepseek-v4.1-flash-1017/attempts/471127f88ca2ce8ebc93c6f2/1/artifacts/filled.xlsx) · [评分](../../../实验结果/实验二/详细材料/tmp-fix-wave20-dashscope/opencode/deepseek-v4.1-flash-1017/grading/ops-H03.json) · [轨迹](../../../实验结果/实验二/详细材料/tmp-fix-wave20-dashscope/opencode/deepseek-v4.1-flash-1017/attempts/471127f88ca2ce8ebc93c6f2/1/trace.json) · [回执](../../../实验结果/实验二/详细材料/tmp-fix-wave20-dashscope/opencode/deepseek-v4.1-flash-1017/attempts/471127f88ca2ce8ebc93c6f2/1/outcome.json) · [预算](../../../实验结果/实验二/详细材料/tmp-fix-wave20-dashscope/opencode/deepseek-v4.1-flash-1017/plan.json) |
| DeepSeek | OpenCode | ops-M02 | [Pi 答卷](../../../release-package/ops10/ops-M02/repeat-1/filled.xlsx) · [未过答卷](../../../实验结果/实验二/详细材料/repair-first-valid/opencode/deepseek-v4.1-flash-1017/ops-M02/attempts/3552d85e62ee1b636febd7fe/1/artifacts/filled.xlsx) · [评分](../../../实验结果/实验二/详细材料/repair-first-valid/opencode/deepseek-v4.1-flash-1017/ops-M02/grading/ops-M02.json) · [轨迹](../../../实验结果/实验二/详细材料/repair-first-valid/opencode/deepseek-v4.1-flash-1017/ops-M02/attempts/3552d85e62ee1b636febd7fe/1/trace.json) · [回执](../../../实验结果/实验二/详细材料/repair-first-valid/opencode/deepseek-v4.1-flash-1017/ops-M02/attempts/3552d85e62ee1b636febd7fe/1/outcome.json) · [预算](../../../实验结果/实验二/详细材料/repair-first-valid/opencode/deepseek-v4.1-flash-1017/ops-M02/plan.json) |
| Qwen4 | OpenCode | ops-M03 | [Pi 答卷](../../../实验结果/实验一/协作归档/qwen/ops-qwen/live-20261223T162419Z-359hclwl/attempts/48a5050c3bd035d6f9170333/1/artifacts/filled.xlsx) · [未过答卷](../../../实验结果/实验二/详细材料/tmp-fix-wave20-next5-dashscope/opencode/qwen4-max/attempts/48a5050c3bd035d6f9170333/1/artifacts/filled.xlsx) · [评分](../../../实验结果/实验二/详细材料/tmp-fix-wave20-next5-dashscope/opencode/qwen4-max/grading/ops-M03.json) · [轨迹](../../../实验结果/实验二/详细材料/tmp-fix-wave20-next5-dashscope/opencode/qwen4-max/attempts/48a5050c3bd035d6f9170333/1/trace.json) · [回执](../../../实验结果/实验二/详细材料/tmp-fix-wave20-next5-dashscope/opencode/qwen4-max/attempts/48a5050c3bd035d6f9170333/1/outcome.json) · [预算](../../../实验结果/实验二/详细材料/tmp-fix-wave20-next5-dashscope/opencode/qwen4-max/plan.json) |
