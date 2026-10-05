# 交付验收记录

验收时间：2026-10-05 20:47（北京时间）。按Oct5全面审计完成本轮五项交付，随后按用户要求停止。入口为[交付说明](review_delivery_2026-10-05.md)。这不是原科研计划全部强约束已满足的声明。

## 五项交付

| 要求 | 已完成成果 |
|---|---|
| 1 集中整理正文 | [导师主稿](manuscript_review_2026-10-05.md)，7页；完整v12保留为技术补充，历史工程细节不占新正文 |
| 2 核心证据总表 | [证据表](core_evidence_2026-10-05.md)，区分数据池、规则版本、双指标区间、成本和局限 |
| 3 当前交付入口 | current_status精简、历史存档及六份结果说明纠正过期下一步；统一入口17项，并列明私有重放前提 |
| 4 选定源码一次验收 | 干净目录公开检查通过、完整测试成功；阅读PDF渲染和逐页目视检查完成，停止重复测试 |
| 5 导师审阅材料 | 主稿、技术补充及[中文简明说明](supervisor_summary_2026-10-05.md)；没有追加投稿格式、演示稿或新实验 |

## 源码与干净目录

- 选定并实际验收的源码commit：`87090c5bcc6f784dd00eb2a3b97e8731f0ecf652`。
- 干净Git worktree：`Temp/runs/20261005/review-acceptance-2048/checkout/`。未复制私有标签、图片、身份映射或logits。
- 解释器：原项目`Temp/analysis-cpu-venv-20261003/Scripts/python.exe`，Python3.12及`requirements-analysis.txt`依赖。TEMP/TMP、绘图缓存均在D盘项目内。
- 运行命令：`scripts/verify_public_package.py --output Temp/runs/20261005/acceptance/public-receipt.json`及`-m unittest discover -s tests -q`，均从干净worktree调用上述解释器。
- 17个公开检查全部通过；520项测试，517通过、3项私有输入跳过，20.948秒，退出0。测试中的模拟首项失败属于既有fail-fast回归场景，不是实际验收失败。
- 公开receipt位于上述checkout下`Temp/runs/20261005/acceptance/public-receipt.json`；SHA256：`1a359d3cdcb3931d8bd66551e836b59c1e282a21f00ba45833a114eeedd3e99f`。
- 验收后只补本记录、当前状态和任务日志；主稿、证据表、代码与测试保持选定commit内容，不再重复整套验收。

## 阅读PDF

- PDF：`Temp/runs/20261005/review-manuscript-2046/browser/reading.pdf`，7页、1图；HTML、浏览器profile和页图均在同一run目录。
- 主稿SHA256：`4b6c38d14c15e43e833fdabc1a285d2859396a5e2dd9c206a7d26eda603f68af`。
- PDF SHA256：`53a7cc169614555b406c8e97373d159e621ce703c7a41007ca8a16850a8c3b52`。
- 布局receipt：`Temp/runs/20261005/review-manuscript-2046/pages/receipt.json`；文字越界、缺失源码标题、孤立末尾标题均0。实际查看全部7页PNG，表格、公式和图例可读，未发现遮挡截断。
- 工具：pandoc、现有Node/Chrome、带PyMuPDF/Pillow的本机Python；这是阅读版，不是指定投稿模板。

## 科学与隐私边界

保留原近提示词隔离缺陷、历史未记录成本、训练曝光未知、单审阅人和开发性外部结果等限制。独立保留1278prompt未确认；未新增GPU、下载或人工审查任务。公开入口不认证全部文字语义、参考文献真实性、精确等算力或独立模型推理。私有数据不加入Git；用户原PDF删除未暂存、未恢复。当前文档交付已结束，后续研究须另有明确需求。
