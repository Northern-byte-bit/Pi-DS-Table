# 实验二 · 交卷和验收分别解释了多少分差？

[正式成绩](../README.md) · [配对明细](配对分差.csv) · [各题型](分题型.csv) · [六组预算](六组交卷与预算.csv) · [可复算脚本](复算.py)

每道题在同一模型内配对。若两套框架都交卷，分差取决于验收。若仅一方交卷，只有该答卷通过才贡献分差。双方都未交卷时均为零。表中正数表示 Pi 领先，负数表示另一方领先。

|模型|对比框架|Pi 独过|对方独过|共同交卷|共同交卷净差|仅一方交卷净差|正式分差|
|---|---|---:|---:|---:|---:|---:|---:|
|DeepSeek V4.1 Flash 1017|Claude Code|7|4|35|2|1|3|
|DeepSeek V4.1 Flash 1017|OpenCode|9|5|35|2|2|4|
|Qwen4 Max|Claude Code|4|4|44|-3|3|0|
|Qwen4 Max|OpenCode|9|4|37|-1|6|5|

## 交卷和业务验收

- **DeepSeek V4.1 Flash 1017 · Pi 与 Claude Code**。双方共同交卷 35 题，各通过 24 题和 22 题。仅一方交卷时，Pi 通过 3 题，Claude Code 通过 2 题。
- **DeepSeek V4.1 Flash 1017 · Pi 与 OpenCode**。双方共同交卷 35 题，各通过 24 题和 22 题。仅一方交卷时，Pi 通过 3 题，OpenCode 通过 1 题。
- **Qwen4 Max · Pi 与 Claude Code**。双方共同交卷 44 题，各通过 37 题和 40 题。仅一方交卷时，Pi 通过 3 题，Claude Code 通过 0 题。
- **Qwen4 Max · Pi 与 OpenCode**。双方共同交卷 37 题，各通过 33 题和 34 题。仅一方交卷时，Pi 通过 7 题，OpenCode 通过 1 题。

Qwen4 Max 在 Pi 与 OpenCode 上的净差为 5 题，其中共同交卷的贡献为 -1 题，只有一方交卷的贡献为 6 题。能否顺利结束会话并交卷是这组差距的主要来源。DeepSeek 在两组共同交卷子集上均有 2 题净差，验收错误同样影响得分。共同交卷的题目由运行过程选出，不能外推取消预算后的表现。

## 正常交卷后的错误

- **AUD-PIDS-007 · Claude Code**。7/120 轮，工具报错 0 次，删除历史 0 组。首次未通过的检查为 preservation unsupported_workbook_extension。[评分](../../../实验结果/实验二/详细材料/final56-B28-direct/claude-code/deepseek-v4.1-flash-1017/grading/AUD-PIDS-007.json) · [轨迹](../../../实验结果/实验二/详细材料/final56-B28-direct/claude-code/deepseek-v4.1-flash-1017/attempts/17dee6e32a54dc3a86177a90/1/trace.json)
- **M15 · Claude Code**。12/20 轮，工具报错 0 次，删除历史 0 组。首次未通过的检查为 template_or_values 交接!B2 交接或补录值不符。[评分](../../../实验结果/实验二/详细材料/final56-C28-keyB-direct/claude-code/deepseek-v4.1-flash-1017/grading/M15.json) · [轨迹](../../../实验结果/实验二/详细材料/final56-C28-keyB-direct/claude-code/deepseek-v4.1-flash-1017/attempts/b5e980a17e8de652dd96bdcb/1/trace.json)
- **M17 · Claude Code**。13/44 轮，工具报错 0 次，删除历史 0 组。首次未通过的检查为 结算!E12：期望 160.6，实际 0。[评分](../../../实验结果/实验二/详细材料/tmp-fix-wave20-dashscope/claude-code/deepseek-v4.1-flash-1017/grading/M17.json) · [轨迹](../../../实验结果/实验二/详细材料/tmp-fix-wave20-dashscope/claude-code/deepseek-v4.1-flash-1017/attempts/b8b6ecb8bbe5dc9db03de079/1/trace.json)
- **M15 · OpenCode**。10/20 轮，工具报错 0 次，删除历史 0 组。首次未通过的检查为 目录!G2：期望 1，实际 #NAME?。[评分](../../../实验结果/实验二/详细材料/pass-at-1/opencode/deepseek-v4.1-flash-1017/grading/M15.json) · [轨迹](../../../实验结果/实验二/详细材料/pass-at-1/opencode/deepseek-v4.1-flash-1017/attempts/b5e980a17e8de652dd96bdcb/1/trace.json)

[逐项证据](正常交卷失分证据.csv)覆盖 Pi 通过、另一方交卷但未通过的全部同题记录。交卷前仍有剩余预算的案例表明，预算耗尽只能解释部分失分。模型读取的历史、工具反馈、保存方式和验收前检查都可能影响交付。单次比较无法将分差精确归因到某项设置。

## 未交卷工作簿的离线核对

- DeepSeek V4.1 Flash 1017 的 Pi 与 OpenCode 正式分差为 4 题。只作假设，双方都将独立复评通过的封存文件计入时，分差为 4 题。两组分母均为 50。
- Qwen4 Max 的 Pi 与 OpenCode 正式分差为 5 题。只作假设，双方都将独立复评通过的封存文件计入时，分差为 0 题。两组分母均为 50。

[未交卷的草稿复评](../辅助材料/六组未交卷草稿复评/README.md)核验停机时已有的工作簿。继续作答时可能修改文件，草稿复评分不能当作加长预算后的实测结果。[共同交卷逐题核对](共同交卷逐题核对.csv) · [相对 Pi 的全部异分题](相对Pi的全部异分题.csv)。
