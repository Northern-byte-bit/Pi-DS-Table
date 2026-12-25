# 未交卷工作簿独立复评

在 46 条未交卷记录中，21 份草稿能核验，其中 8 份通过。假设列把这些工作簿额外记为通过，每组分母固定为 50。正式得分保持原值。

[全部未交卷](全部未交卷清单.csv) · [逐项检查](逐题复评.csv) · [配对](框架差距.csv) · [缺件](待补草稿.csv) · [版本与哈希](核验依据.json) · [同题对照](正式交卷对照.json)

| 模型 | 框架 | 正式通过 | 未交 | 已核验 | 草稿通过 | 草稿未通过 | 缺原件 | 假设通过 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
|DeepSeek V4.1 Flash 1017|Pi|27|6|0|0|0|4|27|
|DeepSeek V4.1 Flash 1017|Claude Code|24|9|4|0|4|0|24|
|DeepSeek V4.1 Flash 1017|OpenCode|23|12|3|0|3|0|23|
|Qwen4 Max|Pi|40|1|1|1|0|0|41|
|Qwen4 Max|Claude Code|40|6|3|1|2|0|41|
|Qwen4 Max|OpenCode|35|12|10|6|4|0|41|

逐条按正式轨迹内的封存标记定位，核对文件尺寸与 SHA-256。历史记录只复用轨迹及工作簿摘要都相同、评分环境一致的逐项明细。新增文件在只读原件的独立副本上做公开交付检查和离线重算。同题对照优先取实验二的通过答卷；若无则依次用实验一同题通过件、实验二同题已交卷负例或注明无对照。核对范围与逐项结果列于正式交卷对照。仅有摘要的四题均属 DeepSeek × Pi。未封存、封存失败或原件缺失无法推断内容，均保留原值。

停止时的草稿通过，只说明该版本符合验收条件。不能据此推断继续运行将交付的最终版本。点击题号查看验收细节。

## DeepSeek V4.1 Flash 1017 · Pi

没有可核验文件。

## DeepSeek V4.1 Flash 1017 · Claude Code

- 未通过 [M19](逐题证据/DS_claude-code_M19.json)　轮次耗尽，原始情景 !总览!B2 预期 146720.0，实际 0
- 未通过 [MB4-H07](逐题证据/DS_claude-code_MB4-H07.json)　交付物无效，交付检查失败：required_cell_empty_Model!C4
- 未通过 [SBD09](逐题证据/DS_claude-code_SBD09.json)　整题超时，原始情景 每日审批!R233C4 预期 0，实际 1
- 未通过 [ops-E03](逐题证据/DS_claude-code_ops-E03.json)　轮次耗尽，原始情景 CalcA!B4 预期 1，实际 #VALUE!

## DeepSeek V4.1 Flash 1017 · OpenCode

- 未通过 [M16](逐题证据/DS_opencode_M16.json)　轮次耗尽，原始情景 !Ideal!I20 预期 3143.36，实际 #VALUE!
- 未通过 [MB4-H10](逐题证据/DS_opencode_MB4-H10.json)　轮次耗尽，至少一项检查未通过，详见验收明细
- 未通过 [SBD04](逐题证据/DS_opencode_SBD04.json)　轮次耗尽，原始情景 整改复核!R2C3 预期 2591012，实际 None

## Qwen4 Max · Pi

- 通过 [M19](逐题证据/Qwen_Pi_M19.json)　轮次耗尽，原评分器全部通过

## Qwen4 Max · Claude Code

- 未通过 [M19](逐题证据/Qwen_claude-code_M19.json)　轮次耗尽，原始情景 !总览!B2 预期 146720.0，实际 0
- 通过 [MB4-E06](逐题证据/Qwen_claude-code_MB4-E06.json)　轮次耗尽，原评分器全部通过
- 未通过 [SBD10](逐题证据/Qwen_claude-code_SBD10.json)　输出超限，原始情景 季度交接!R2C1 预期 20251201，实际 20251231

## Qwen4 Max · OpenCode

- 通过 [AUD-PIDS-001](逐题证据/Qwen_opencode_AUD-PIDS-001.json)　轮次耗尽，原评分器全部通过
- 通过 [AUD-PIDS-002](逐题证据/Qwen_opencode_AUD-PIDS-002.json)　轮次耗尽，原评分器全部通过
- 通过 [AUD-PIDS-004](逐题证据/Qwen_opencode_AUD-PIDS-004.json)　轮次耗尽，原评分器全部通过
- 通过 [MB4-E06](逐题证据/Qwen_opencode_MB4-E06.json)　轮次耗尽，原评分器全部通过
- 未通过 [MB4-H10](逐题证据/Qwen_opencode_MB4-H10.json)　轮次耗尽，至少一项检查未通过，详见验收明细
- 通过 [SBD02](逐题证据/Qwen_opencode_SBD02.json)　轮次耗尽，原评分器全部通过
- 通过 [SBD04](逐题证据/Qwen_opencode_SBD04.json)　轮次耗尽，原评分器全部通过
- 未通过 [SBD06](逐题证据/Qwen_opencode_SBD06.json)　轮次耗尽，原始情景 披露对勾!R2C1 预期 0，实际 340
- 未通过 [SBD08](逐题证据/Qwen_opencode_SBD08.json)　轮次耗尽，原始情景 逐年放行!R2C11 预期 1，实际 67.0735199718652
- 未通过 [SBD10](逐题证据/Qwen_opencode_SBD10.json)　轮次耗尽，原始情景 分红月度审批!R2C9 预期 15.045，实际 67.87
