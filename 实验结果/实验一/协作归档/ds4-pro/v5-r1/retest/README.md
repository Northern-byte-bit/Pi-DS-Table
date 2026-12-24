# SBD10 单题补测

正式统计仅采用本目录中 DeepSeek V4 Pro 0813 的 [SBD10 运行](./live-20261224T165202Z-0i91iw6v/predictions.jsonl) 和[离线评分](graded/graded-summary.json)，状态为 `output_limit`，得分 0/1。本模型仍按 50 题计分。其余 49 条沿用原批次。

第 46 轮一次请求超时，重试返回 HTTP 200。第 48 轮回复因达到单轮 7,168 token 限制而截断（`finish=length`）。模型调用了 50 次工具，未调用 `submit`。评分器确认可计入分母、交付数为 0，整题计 0 分。没有封存答卷可参与工作簿复算，因此 scores.jsonl 与 grading-details.json 为空。详见[完整轨迹](./live-20261224T165202Z-0i91iw6v/attempts/1a60d1824d3e5751416559c2/1/trace.json)。

原批次的 [SBD10 轨迹](../live-20261224T073550Z-ady8dk71/attempts/1a60d1824d3e5751416559c2/1/trace.json) 显示模型完成 19 轮后，下一次请求和一次重试均超时。原批次文件保留在原路径，供复核故障。原批次 live 目录内的 summary.json 和原 graded/ 仅描述该次运行。正式十题汇总见[决策组](../summary.json)。额外的预算拦截未产生模型回复，不参与统计。

两次的题目、附件、工具协议、模型、温度和预算一致。补测从题目初始状态开始，单独冻结计划，使用百炼北京公共兼容接口。两次均为 Linux amd64，openpyxl 与 LibreOffice 版本一致。镜像摘要和以下脚本的哈希有差异，各自以原计划和 run.json 为准。

| 项目 | 原批次 | 补测 |
|---|---|---|
| plan_id | `8aa8ba38baaeaf8ea21932c6e278630f4a24435a003f55fe1cf64282a0ecd50a` | `44dc2ffadf19d7904b178ffe0d639388ec6a097491c8e7952d3d3c6815f68e99` |
| task_hash | `f4d1a43b033bbc6a66029557957a8029ea1026b6bf35ddd314e8186d0cf2cce6` | `f4d1a43b033bbc6a66029557957a8029ea1026b6bf35ddd314e8186d0cf2cce6` |
| 镜像 | `sha256:6b82e733eac164904fc91ed871fe5abe1b75a9bb94bae5bccfb7ae644d39c128` | `sha256:2d6f09a4471d296d1db565af8c06e9e4e1bdef79b760b4282628c3a751904e73` |
| protocol.py | `9402acc9727e` | `451ffcca7957` |
| workflow_harness.py | `678d12af2cd8` | `c1920dc5fba5` |
