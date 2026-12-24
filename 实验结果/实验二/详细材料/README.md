# 详细材料 · 正式运行原件

[实验二](../README.md) · [DeepSeek 逐题](../案例/deepseek-v4.1-flash-1017.md) · [Qwen 逐题](../案例/qwen4-max.md)

目录顺序为批次、框架、模型。先在 predictions.jsonl 中按题号定位正式记录，沿 attempt_dir 进入 1/。plan.json 保存任务、预算和协议，run.json 保存客户端版本、适配器摘要及运行环境。trace.json 的 calls 按轮次保存网关请求、工具上下文、响应和 HTTP 状态。client_output 与 client_stderr 记录客户端输出，outcome.json 是该尝试的回执。交卷文件位于 artifacts/。

grading/ 下按题号保存交卷评分明细，score 来自同批 scores.jsonl，其他字段来自 grading-details.json。多次离线评分快照中模型、题号、计划、交卷 SHA-256 和明细一致的记录合并为一份。无有效交卷时，终止原因和零分依据见回执。

Pi 的 DeepSeek 记录沿用 release-package 各题 repeat-1 的原始轨迹和 result.json。Qwen4 Max 的分批评分按模型、题号和答卷 SHA-256 匹配。两者均可从案例入口直接跳转。按工作簿复查时，先对照起始文件与交付约定，再搜索评分明细中的失败场景，最后定位轨迹中的相关工具调用。
