# 协作归档

[实验一总表](../README.md) · [同题对照](../同题对照.md) · [其他批次](../其他批次.csv)

各模型保留协作者提交 fb15d91 的批次名、运行文件和错误分析。每个模型按完整 50 题报告，含所有故障题。各题单 summary.json 的 tasks 是逐题汇总，graded 下保留独立评分记录，live 目录保存实际尝试。

| 模型 | 通过 | 环境故障 | 接口故障 | 案例分析 |
|---|---:|---:|---:|---|
| [DeepSeek Flash 1214](ds4/README.md) | 29/50 | 0 | 0 | [逐题错误](ds4/逐题错误分析.md) |
| [Qwen4 Max](qwen/README.md) | 40/50 | 0 | 0 | [逐题错误](qwen/逐题错误分析.md) |
| [Qwen4 35B A3B](qwen4-35b/README.md) | 31/50 | 0 | 0 | [逐题错误](qwen4-35b/逐题错误分析.md) |

附加模型 [DeepSeek Pro](ds4-pro/README.md) 的 SBD10 接口故障按 0 分计入 40/50。原题单保留 evaluable 作为非故障记录数，pass_rate 使用 planned 作分母。

Qwen4 Max 的建模原件同时含部分运行和两组 A 批。详见[逐题入口](../案例/qwen4-max.md)。MB4-H05 在早期运行遇到环境故障，正式评分选用的答卷可由 grading-details.json 中的 artifact_sha256 定位。
