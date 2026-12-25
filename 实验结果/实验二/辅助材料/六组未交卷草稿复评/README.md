# 实验二｜六组未交卷工作簿复评（独立分析）

**30 份可核验草稿中 16 份通过。** 在每组 50 题的固定分母下，只把通过的草稿额外记为 1 分，300 题次的通过数由 183 变为 199。正式结果维持原值。

[分组结果](分组结果.csv) · [逐题复评](逐题复评.csv) · [全部 61 次未交卷](全部未交卷清单.csv) · [框架差距](框架差距.csv) · [缺件定位](待补草稿.csv)

## 1. 六组对比

| 模型 | 框架 | 正式得分 | 未交卷 | 已核验草稿 | 离线通过 | 复评未通过 | 有摘要缺文件 | 假设计入后 | 假设通过率 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DeepSeek V4.1 Flash 1017 | Pi | 27 | 6 | 0 | 0 | 0 | 4 | 27 | 54% |
| DeepSeek V4.1 Flash 1017 | Claude Code | 25 | 11 | 7 | 1 | 6 | 0 | 26 | 52% |
| DeepSeek V4.1 Flash 1017 | OpenCode | 23 | 14 | 3 | 0 | 3 | 0 | 23 | 46% |
| Qwen4 Max | Pi | 40 | 1 | 1 | 1 | 0 | 0 | 41 | 82% |
| Qwen4 Max | Claude Code | 40 | 7 | 3 | 2 | 1 | 0 | 42 | 84% |
| Qwen4 Max | OpenCode | 25 | 22 | 16 | 12 | 4 | 0 | 37 | 74% |

表中正式与假设均为每组 50 题的通过数。未交卷按正式表 submitted=0 筛出。61 条中有 34 条封存标记，30 份文件可核对，另有 4 份只留摘要。5 次封存报 FileExistsError，22 次没有草稿标记，均未用其他轮次或重建文件替代。未复评的记录暂留原分。

## 2. 如果认可通过验收的草稿

- DeepSeek：Pi 27、Claude Code 26、OpenCode 23。三者最大差距从 3 题变为 4 题。Pi 的 M12、M20、MB4-H05、MB4-M05 缺封存原件。若四份都能找回，Pi 结果在 27–31 题之间，领先 Claude Code 1–5 题、OpenCode 4–8 题。
- Qwen4 Max：Pi 41、Claude Code 42、OpenCode 37。Pi 对 OpenCode 的差距从 15 题缩至 4 题。Claude Code 比 Pi 多 1 题。
- 两模型等权合计：Pi 68/100、Claude Code 68/100、OpenCode 60/100。未找到的四份只影响 DeepSeek 的 Pi 组。若补齐，Pi 合计为 68–72/100。

## 3. 草稿逐题结果

以下题号链接至交付检查、评分器原始明细和封存摘要。同一题号在不同模型和框架下独立计分。

### DeepSeek V4.1 Flash 1017 · Pi（通过 0 / 0 份）

这组未取得可核验的草稿，不能估计草稿正确率。

### DeepSeek V4.1 Flash 1017 · Claude Code（通过 1 / 7 份）

- 未通过 [M14](逐题证据/DS_claude-code_M14.json)，轮次耗尽。原始情景 航段!L80 应为 0，实际为 #NAME?。
- **通过** [M19](逐题证据/DS_claude-code_M19.json)，轮次耗尽。
- 未通过 [MB4-H07](逐题证据/DS_claude-code_MB4-H07.json)，交付物无效。交付检查失败：required_cell_empty_Model!C4。
- 未通过 [MB4-H10](逐题证据/DS_claude-code_MB4-H10.json)，轮次耗尽。原始数据 216 项检查未通过 180 项；全部场景通过 0/16。
- 未通过 [SBD06](逐题证据/DS_claude-code_SBD06.json)，轮次耗尽。分部发稿复核 第2行第6列应为 -0.2，实际为 0.2。
- 未通过 [SBD07](逐题证据/DS_claude-code_SBD07.json)，轮次耗尽。付款复核 第2行第2列应为 2，实际为 None。
- 未通过 [ops-E03](逐题证据/DS_claude-code_ops-E03.json)，轮次耗尽。原始情景 CalcA!B4 应为 1，实际为 #VALUE!。

### DeepSeek V4.1 Flash 1017 · OpenCode（通过 0 / 3 份）

- 未通过 [M12](逐题证据/DS_opencode_M12.json)，轮次耗尽。原始情景 年报!B2 应为 96744，实际为 0。
- 未通过 [M16](逐题证据/DS_opencode_M16.json)，轮次耗尽。原始情景 总览!B3 应为 7904446，实际为 #VALUE!。
- 未通过 [M19](逐题证据/DS_opencode_M19.json)，轮次耗尽。原始情景 账单01!B2 应为 5080，实际为 6280。

### Qwen4 Max · Pi（通过 1 / 1 份）

- **通过** [M19](逐题证据/Qwen_Pi_M19.json)，轮次耗尽。

### Qwen4 Max · Claude Code（通过 2 / 3 份）

- **通过** [AUD-PIDS-004](逐题证据/Qwen_claude-code_AUD-PIDS-004.json)，轮次耗尽。
- **通过** [MB4-E06](逐题证据/Qwen_claude-code_MB4-E06.json)，轮次耗尽。
- 未通过 [MB4-H09](逐题证据/Qwen_claude-code_MB4-H09.json)，整题超时。原始数据 144 项检查未通过 45 项；全部场景通过 0/17。

### Qwen4 Max · OpenCode（通过 12 / 16 份）

- **通过** [AUD-PIDS-001](逐题证据/Qwen_opencode_AUD-PIDS-001.json)，上下文超限。
- **通过** [AUD-PIDS-002](逐题证据/Qwen_opencode_AUD-PIDS-002.json)，上下文超限。
- **通过** [AUD-PIDS-004](逐题证据/Qwen_opencode_AUD-PIDS-004.json)，上下文超限。
- **通过** [AUD-PIDS-005](逐题证据/Qwen_opencode_AUD-PIDS-005.json)，上下文超限。
- **通过** [AUD-PIDS-007](逐题证据/Qwen_opencode_AUD-PIDS-007.json)，轮次耗尽。
- **通过** [AUD-PIDS-008](逐题证据/Qwen_opencode_AUD-PIDS-008.json)，上下文超限。
- **通过** [M17](逐题证据/Qwen_opencode_M17.json)，轮次耗尽。
- **通过** [M20](逐题证据/Qwen_opencode_M20.json)，轮次耗尽。
- **通过** [MB4-E06](逐题证据/Qwen_opencode_MB4-E06.json)，轮次耗尽。
- **通过** [MB4-H10](逐题证据/Qwen_opencode_MB4-H10.json)，整题超时。
- 未通过 [MB4-M05](逐题证据/Qwen_opencode_MB4-M05.json)，轮次耗尽。原始数据 48 项检查未通过 21 项；全部场景通过 0/16。
- **通过** [SBD02](逐题证据/Qwen_opencode_SBD02.json)，轮次耗尽。
- 未通过 [SBD05](逐题证据/Qwen_opencode_SBD05.json)，轮次耗尽。修改保护区域：routput!A321。
- **通过** [ops-E01](逐题证据/Qwen_opencode_ops-E01.json)，轮次耗尽。
- 未通过 [ops-H02](逐题证据/Qwen_opencode_ops-H02.json)，轮次耗尽。原始情景 CalcA!C5 应为 3，实际为 0。
- 未通过 [ops-H03](逐题证据/Qwen_opencode_ops-H03.json)，上下文超限。原始情景 CalcA!B4 应为 0，实际为 #N/A。

## 4. 评分方法与证据边界

使用实验二修订后的正式表，包含 Pi 的环境修复批次。对每份草稿比对轨迹哈希和封存记录中的 SHA-256 与字节数，核对 23 份计划中的题目、输入附件和交付条件。仅在独立副本上运行公开交付检查和冻结评分器。29 份通过交付检查；DeepSeek × Claude Code 的 MB4-H07 缺少 Model!C4，交付和评分均未通过。验收未通过的草稿保留明细。

使用前一轮离线复评的同一镜像、原评分器和验收场景，未调用模型。Qwen4 Max × Pi 的 M19 历史计划镜像摘要与本次镜像不同，原运行记录中的 openpyxl 和 LibreOffice 版本与本次一致。该题按统一的实验二评分镜像重算，原题、验收协议与工作簿已核对。DeepSeek × Pi 缺失的四份文件仅能凭原摘要补回；哈希不匹配的文件不可替代。

另选所有 25 个涉及的题号各一份有哈希的正式通过答卷作为对照，25 份均复现原分。此前 16 份 Qwen4 Max × OpenCode 草稿的逐项验收明细也与这次完全一致。结果只回答停止时工作簿能否通过，不能推断继续运行后会交付哪一版。

[同题正式对照](正式交卷对照.json) · [镜像、评分器和正式表哈希](核验依据.json) · [实验二正式表](../../逐题结果.csv)

按 Pi 同题胜负和交卷状态拆分，请见[同题分差拆解](../../分析/README.md)。
