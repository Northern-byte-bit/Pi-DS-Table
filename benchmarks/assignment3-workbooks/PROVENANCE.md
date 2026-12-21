# 工作簿来源与改编

本题库面向教学和评测研究。审批阈值、排期、发稿工单和运营政策由出题人构造。底稿数据与自拟交付要求的边界见下表。

| 题组或题号 | 数据或底稿来源 | 改编 |
| --- | --- | --- |
| Ops10 | UCI Wholesale Customers、Energy Efficiency、Wine Quality。原数据归属、引用和 CC BY 4.0 说明见 [Ops10 题目与来源](ops10/题目与来源.md) | 按行抽取并翻译所需字段，增加固定模板、模拟政策和核算交付要求 |
| SBD01 | [UCI Online Retail](https://doi.org/10.24432/C5BW33)，CC BY 4.0 | 筛选英国市场批次，增加逐票核对和放行条件 |
| SBD02 | [美国劳工统计局 CPI 公布稿](https://www.bls.gov/news.release/archives/cpi_01152025.htm) | 据 Table A 制作带双层表头的核定任务 |
| SBD03、SBD07 | 芝加哥开放数据门户的 [Contracts](https://data.cityofchicago.org/Administration-Finance/Contracts/rsxa-ify5/about_data)、[Payments](https://data.cityofchicago.org/Administration-Finance/Payments/s4vu-giwb) | 固定部门、期间、待审批次和付款放行规则 |
| SBD04 | 芝加哥开放数据门户的 [Food Inspections](https://data.cityofchicago.org/Health-Human-Services/Food-Inspections/4ijn-s7e5) 和 [Business Licenses](https://data.cityofchicago.org/Community-Economic-Development/Business-Licenses/r5kz-chrr) | 固定复查批次、适用执照时间窗和整改动作 |
| SBD05 | [费城联储实际产出历史档案 ROUTPUT](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/routput) | 保留档案表，另设季度工单。来源的 [在线使用条款](https://www.philadelphiafed.org/about-us/privacy-notice) 提列教育和研究用途 |
| SBD06 | [可口可乐投资者财报](https://investors.coca-colacompany.com/financial-information/quarterly-earnings) 2023Q3、2023Q4 与 2024Q1–Q4 公告 | 提取数值、分部表与抵销脚注，增加候发确认证据 |
| SBD08、SBD10 | [SpreadsheetBench 2 数据发行页](https://huggingface.co/datasets/KAKA22/SpreadsheetBench-v2)，发行页标注 MIT。公开底稿分别为 Financial_Model_18_01 和 Financial_Model_07_05 | SBD08 新增道路项目审批与延收政策。SBD10 保存核对过的月度页源值快照，新增滚动分红审批 |
| SBD09 | [纽约联储市场操作公开 API](https://markets.newyorkfed.org/static/docs/markets-api.html) 的 Repo、Reverse Repo 与 SOFR | 提取适用期间的记录与在途余额，增加日报及月度交接决策 |
| MB10 v4 | [财务模型构建](mb10-v4/完整题面.md) 的 10 份工作簿均为课程自拟的合成业务数据 | 在原有建模候选场景基础上重新设计业务规则和台账，增加多笔明细、跨期余额及输入联动要求。未使用真实客户或企业记录 |
| Audit10 | [财务模型审计修复](audit10/README.md) 的 10 份工作簿使用课程合成数据 | 在应收、融资、集团抵销等公式中设置错误，保留正确的下游引用 |
| Maintenance10 · M11–M20 | [各题数据出处、原始文件链接与取样范围](maintenance10/完整题面.md)，包含 Vega、UCI、Gapminder、nycflights13、R datasets 和 ggplot2 的数据 | 按年度、月份或业务对象组织原始记录，构造待补录行、更正单、审批版本和规则变化。每题的新增材料放入原工作簿末页，交接与业务规则为教学设计 |

第三方资料保留原来源归属。本目录的任务规则和基于这些输入新增的决策问题用于课程评测。
