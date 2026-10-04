# 本地文件导航

## 最常用入口

- [总说明](../README.md)、[项目计划](../plan.md)、[任务日志](../research/task_log.md)。日志顶部是最新工作节点。
- [工作论文](../research/manuscript_v0.md)、[原研究总结](../research/research_handoff_2026-10-03.md)、[全范围完成审计](../research/project_completion_audit_2026-10-03.md)。总结是日期快照，不代替实时日志。
- [最新同成本结果](../research/matched_resource_results_2026-10-04.md)、[对应冻结方案](../research/matched_resource_followup_protocol_2026-10-04.md)。历史主研究与新探索分开保存。
- [本地文件创建规则](local_file_rules.md)、[供agent执行的规则](../AGENTS.md)。

## 按用途找研究文件

| 用途 | 入口或目录 |
|---|---|
| 查新与相邻方法 | research/literature_update_*、direct_neighbor_methods_*、phase1_direct_neighbors.md |
| 原实验协议与结果 | research/protocol_freeze_v1.md、formal_test_*、development_calibration_protocol_v1.md |
| 固定管线后续实验 | research/fixed_pipeline_followup_protocol_v1.md、followup_* |
| 探索分析与随机对照 | research/exploratory_*、uniform_random_*、prompt_similarity_* |
| 新模型与新图片 | research/recent_*、expanded_*、fresh_t2i_*、ming_image_*、sensenova_* |
| 问题生成与语义检查 | research/question_generation_*、extraction_*、fresh_generation_* |
| 算力/成本控制 | research/resource_control_*、matched_*、pilot_resource_estimate.md |
| 论文、图表与复现审计 | research/manuscript_*、figure_*、*_reproducibility_*、*_checkout_audit_* |
| 公开实验证据 | research/artifacts/；从对应报告链接和SHA追溯，不按名称猜“最终版” |
| 论文正式图片 | research/figures/ |
| 正式代码、测试、集群作业 | scripts/、tests/、superpod/ |
| 提案PPT及讲稿 | human_on_demand_defense_codexppt_final/ |
| 历史PPT修补脚本 | scripts/legacy/slides/；没有执行这些脚本 |

## 私有输入与历史临时文件

- 本次用户提交的原人工审查CSV：`data/human_reviews/incoming/failure_review_annotations_hidden_labels.csv`。内容未变，不加入Git。
- Fresh48盲审页面仍在`Temp/fresh-t2i-blind-assets-20261004/review/index.html`。未移动页面、图片或身份映射，原链接与浏览器存档保持兼容。
- 现用CPU虚拟环境仍在`Temp/analysis-cpu-venv-20261003/`；rsync仍在`.tools/cwrsync/`。没有移动环境或工具可执行文件。
- Git传输备份已集中到`Temp/archives/git-bundles/`，原.tools来源用`tools_`前缀避免同名覆盖。
- 旧实验回收目录、浏览器profile、历史数据与外部代码保留路径。它们不是可随意删除的缓存；不要清空整个Temp。

## 本次完整盘点

2026-10-04盘点覆盖31519个文件，逻辑体积约10.664GiB，未读文件内容，未跟随链接，扫描错误0。它是整理时的快照，不是实时数字，也不是实际磁盘块占用。

| 主要目录 | 文件数 | 逻辑大小（GiB，四舍五入） |
|---|---:|---:|
| data | 5613 | 6.892 |
| Temp | 21102 | 3.399 |
| research | 289 | 0.103 |
| human_on_demand_defense | 222 | 0.096 |
| .git | 2964 | 0.095 |
| .tools | 35 | 0.034 |

完整逐文件分类在`Temp/admin/organization-20261004-2110/files.csv`，各目录/类别汇总在同目录`summary.json`；清单可能含私有文件名，保持本地。移动映射及每个原/新路径的SHA在`Temp/admin/organization-20261004-moves.json`。共43个文件移动并逐个核SHA：42份bundle和1份审查CSV；另3个tracked旧PPT脚本已归档并加用途注释。没有删除文件，不宣称节省了磁盘空间。
