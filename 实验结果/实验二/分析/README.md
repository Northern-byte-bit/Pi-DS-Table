# 实验二 · 交卷和验收分别解释了多少分差？

[正式成绩](../README.md) · [配对明细](配对分差.csv) · [各题型](分题型.csv) · [六组预算](六组交卷与预算.csv) · [可复算脚本](复算.py)

每道题在同一模型内配对。若两套框架都交卷，分差取决于验收。若仅一方交卷，只有该答卷通过才贡献分差。双方都未交卷时均为零。表中正数表示 Pi 领先，负数表示另一方领先。

|模型|对比方|Pi 独过|对方独过|共同交卷|共同交卷净差|仅一方交卷净差|总分差|
|---|---|---:|---:|---:|---:|---:|---:|
|DeepSeek V4.1 Flash 1017|Claude Code|7|4|35|2|1|3|
|DeepSeek V4.1 Flash 1017|OpenCode|9|5|35|2|2|4|
|Qwen4 Max|Claude Code|4|4|44|-3|3|0|
|Qwen4 Max|OpenCode|12|4|34|-1|9|8|

## 同题上发生了什么

- **DeepSeek V4.1 Flash 1017 · Pi 与 Claude Code**。共同交卷的 35 题中，Pi 和 Claude Code 各通过 24 和 22 题。仅一方交卷时，双方各得 3 和 2 分。
- **DeepSeek V4.1 Flash 1017 · Pi 与 OpenCode**。共同交卷的 35 题中，Pi 和 OpenCode 各通过 24 和 22 题。仅一方交卷时，双方各得 3 和 1 分。
- **Qwen4 Max · Pi 与 Claude Code**。共同交卷的 44 题中，Pi 和 Claude Code 各通过 37 和 40 题。仅一方交卷时，双方各得 3 和 0 分。
- **Qwen4 Max · Pi 与 OpenCode**。共同交卷的 34 题中，Pi 和 OpenCode 各通过 30 和 31 题。仅一方交卷时，双方各得 10 和 1 分。

Qwen4 Max 在 OpenCode 上的失分集中于交卷。两者共同交卷时 OpenCode 通过 31 题，Pi 通过 30 题。共同交卷子集由模型作答过程决定，不能据此估计取消限制后的完整题集成绩。DeepSeek 的两组对比中，共同交卷之后的验收失分也贡献了差距。

## 正常交卷后的错误

- **AUD-PIDS-007 · Claude Code**。7/120 轮，工具报错 0 次，删除历史 0 组。首次未通过的检查为 preservation unsupported_workbook_extension。[评分](../../../实验结果/实验二/详细材料/final56-B28-direct/claude-code/deepseek-v4.1-flash-1017/grading/AUD-PIDS-007.json) · [轨迹](../../../实验结果/实验二/详细材料/final56-B28-direct/claude-code/deepseek-v4.1-flash-1017/attempts/17dee6e32a54dc3a86177a90/1/trace.json)
- **M15 · Claude Code**。12/20 轮，工具报错 0 次，删除历史 0 组。首次未通过的检查为 template_or_values 交接!B2 交接或补录值不符。[评分](../../../实验结果/实验二/详细材料/final56-C28-keyB-direct/claude-code/deepseek-v4.1-flash-1017/grading/M15.json) · [轨迹](../../../实验结果/实验二/详细材料/final56-C28-keyB-direct/claude-code/deepseek-v4.1-flash-1017/attempts/b5e980a17e8de652dd96bdcb/1/trace.json)
- **M17 · Claude Code**。13/44 轮，工具报错 0 次，删除历史 0 组。首次未通过的检查为 结算!E12：期望 160.6，实际 0。[评分](../../../实验结果/实验二/详细材料/tmp-fix-wave20-dashscope/claude-code/deepseek-v4.1-flash-1017/grading/M17.json) · [轨迹](../../../实验结果/实验二/详细材料/tmp-fix-wave20-dashscope/claude-code/deepseek-v4.1-flash-1017/attempts/b8b6ecb8bbe5dc9db03de079/1/trace.json)
- **M15 · OpenCode**。10/20 轮，工具报错 0 次，删除历史 0 组。首次未通过的检查为 目录!G2：期望 1，实际 #NAME?。[评分](../../../实验结果/实验二/详细材料/pass-at-1/opencode/deepseek-v4.1-flash-1017/grading/M15.json) · [轨迹](../../../实验结果/实验二/详细材料/pass-at-1/opencode/deepseek-v4.1-flash-1017/attempts/b5e980a17e8de652dd96bdcb/1/trace.json)

[逐项证据](正常交卷失分证据.csv)覆盖 Pi 通过、另一方交卷但未通过的全部同题记录。交卷前仍有剩余预算的案例表明，预算耗尽只能解释部分失分。模型读取的历史、工具反馈、保存方式和验收前检查都可能影响交付。单次比较无法将分差精确归因到某项设置。

## 未交卷工作簿的离线核对

- DeepSeek V4.1 Flash 1017 的 Pi 与 OpenCode 正式分差为 4 题。若双方都额外计入核验通过的草稿，分差为 4 题，分母各 50。
- Qwen4 Max 的 Pi 与 OpenCode 正式分差为 8 题。若双方都额外计入核验通过的草稿，分差为 2 题，分母各 50。

草稿复评沿用停止时已有的文件。继续作答可能修改草稿或选择另一套操作，因此该假设与实际放宽预算的实验有不同含义。详见[未交卷清单及证据](../辅助材料/六组未交卷草稿复评/README.md)、[Pi 同题异分](相对Pi的全部异分题.csv)和[共同交卷核对](共同交卷逐题核对.csv)。
