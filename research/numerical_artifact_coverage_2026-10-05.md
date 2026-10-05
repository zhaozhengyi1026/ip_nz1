# 新增稿件证据覆盖：2026-10-05

对照原plan.md、Oct4全面审计和当前论文v9；补充Oct3覆盖清单，不覆盖旧冻结凭证，也不宣称全文已认证。原计划允许假设被否定，但原近重复隔离反证和历史未记录成本仍是未满足的要求，不由负面结论自动消除。

| 当前段落 | 权威证据 | 已检与未检边界 |
|---|---|---|
| 5.14缓存成本与强组件 | matched_resource_results_2026-10-04.md、artifacts/matched_component_increment_posthoc_2026-10-04.json | 54cell/270名单及22052项历史独立核对；两主要指标/留出区间已披露。不是从零成本优势或组合稳定增量。 |
| 5.15外部开发/从零成本 | artifacts/genai_development_pilot_results_2026-10-05.json、genai_cost_pilot_measurements_2026-10-05.json、genai_selector_definition_diagnostic_2026-10-05.json | 真实CPU链重放五文件字节一致；check_manuscript_genai_numbers.py关联11处指定正文表述。不是独立保留确认，保留评分未解析。 |
| 5.15外部偏差新增段落 | artifacts/genai_score_transport_diagnostic_2026-10-05.json | 384固定信号/开发参考实际计算，独立初步循环总体点估计一致；64prompt bootstrap已执行。19:05补六处指定正文关联，检查低估/高估、均值/bias、CI/MAE、全池与available相关及六生成器偏差均负；不隔离偏差的因果来源，也非独立bootstrap复算。 |
| 5.16均匀随机 | uniform_random_supplement_results_2026-10-03.md及其两套聚合 | 入稿时六个新百分数逐项关联；各900名单/100seed元字段检查。种子SD不是总体CI；原分层随机不可追溯替换。 |
| 5.17提取语义 | extraction_semantic_policy_review_2026-10-04.md及生产记录 | 两策略16prompt/32结构成功、真实负面文本审查和时间/token记录；非独立人工语义认证，不证明所有提取策略都失败。 |
| 5.18新48图 | artifacts/fresh_human_panel_aggregate_v2_2026-10-05.json、fresh_uncertain_sensitivity_2026-10-05.json；私有原CSV/summary/paired | 实际336回答、331明确比较；独立CSV关联核对总数，分类表勘误为binding2/spatial1。8处指定正文关联现可自动检查，3回归通过。32未知情景正式脚本重算一致。共同差异3、judge不一致6虽曾独立核对，未包含在这8处自动关联内。 |
| v9阅读排版 | Temp/runs/20261005/manuscript-v9-1851/ | 实际25页、5图、31MathML；布局范围检查及19—22页目视。不是投稿模板或所有视觉语义认证。 |

新关联检查命令：

```powershell
& Temp/analysis-cpu-venv-20261003/Scripts/python.exe scripts/check_manuscript_fresh_numbers.py
& Temp/analysis-cpu-venv-20261003/Scripts/python.exe -m unittest discover -s tests -p test_manuscript_fresh_numbers.py -q
```

运行前设置项目内TEMP/TMP。它只从公开聚合关联指定表述，并用原有字面位置定位5.18；不是通用语义解析器、全文数字枚举或从原始人工数据独立复算。测试覆盖错误区间、未知预测变化时拒绝通过。完整suite508项的时点仍为17:46，不将本轮3项加到它并称已全量重跑。

19:05偏差段落关联已补：`check_manuscript_genai_numbers.py`现在分别报告原11项pilot和新6项transport关联，四项专项测试通过（其中新增一项包含当前关联、bias符号误写拒绝、available相关符号误写拒绝）。不为不可追溯修复的原隔离或历史成本另起GPU研究。现有外部负面开发与从零成本触发既定不扩大规则，未执行的保留确认必须继续如实标记，不能改称确认失败。公开/私有重放入口和未自动覆盖的正文主张仍须保留实际覆盖边界。
