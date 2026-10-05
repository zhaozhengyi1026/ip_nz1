# 导师审阅交付说明

## 阅读顺序

1. [精简英文主稿](manuscript_review_2026-10-05.md)：研究问题、规则版本、核心结果、成本、外部失败和局限。
2. [核心证据总表](core_evidence_2026-10-05.md)：每条主张的数据池、双指标/区间、成本边界和来源。
3. [完整技术补充稿](manuscript_v0.md)：保留v12全部实验章节、详细表述、原引用与历史复现记录。
4. [中文简明结果说明](supervisor_summary_2026-10-05.md)：适合快速讨论的结论和问题。

精简主稿是本次面向导师的正文，完整技术稿与冻结artifact保留原路径。历史进度见[任务日志](task_log.md)及[current_status历史存档](current_status_history_2026-10-05.md)。本次据[Oct5审计](project_comprehensive_review_2026-10-05.md)执行编辑与交付整理。

## 公开验收

在项目根目录使用Python3.12及`requirements-analysis.txt`所记录的CPU依赖；新的环境放项目Temp/envs。仓库现有CPU环境位于`Temp/analysis-cpu-venv-20261003/`，完整克隆不会携带该环境。

```powershell
$deliveryTemp = Join-Path (Get-Location) 'Temp/runs/20261005/review-delivery-new01'
New-Item -ItemType Directory -Path $deliveryTemp -ErrorAction Stop | Out-Null
$env:TEMP = $deliveryTemp
$env:TMP = $deliveryTemp
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONIOENCODING = 'utf-8'
$env:MPLCONFIGDIR = Join-Path (Get-Location) 'Temp/cache/matplotlib'
$deliveryPython = 'Temp/analysis-cpu-venv-20261003/Scripts/python.exe'
& $deliveryPython scripts/verify_public_package.py --output $deliveryTemp/public-receipt.json
if ($LASTEXITCODE -ne 0) { throw 'Public delivery checks failed' }
& $deliveryPython -m unittest discover -s tests -q
if ($LASTEXITCODE -ne 0) { throw 'Tests failed' }
```

替换run ID以拒绝覆盖。干净目录可使用指向既有CPU环境的绝对解释器路径。统一入口共17个检查：原14个加GenAI、fresh和精简主稿/证据表关联。它检查公开采样和指定数值/来源，不认证所有图像语义、每条文字或每篇引用的真实性。

## 需要私有输入的重放

| 分析链 | 输入前提 | 命令与实际重放凭证 |
|---|---|---|
| 原正式与后续 | 私有整体参考、已保存自动特征及冻结名单 | [后续复现说明](followup_reproducibility_audit_2026-10-03.md)及[技术稿](manuscript_v0.md) |
| GenAI384 | 完整645547生产输出、固定校准及已规范化开发参考 | [GenAI CPU重放](genai_cpu_reproduction_2026-10-05.md)，五文件字节一致 |
| 新48图人工分析 | 原CSV、匿名images.csv、身份映射、固定rubric与两judge生产输出 | [fresh CPU重放](fresh_human_cpu_reproduction_2026-10-05.md)，四文件字节一致 |
| 三人参考敏感性 | GenAI固定signals、开发labels及原selections | [参考分歧报告](genai_reference_spread_diagnostic_2026-10-05.md) |

这些输入不在公开仓库；测试中的私有输入skip应如实报告。私有标签、身份映射、原图和完整logits保持原有存放与Git忽略规则。

## 阅读PDF

工具前提为pandoc、Node、现有Chrome及带PyMuPDF的Python。浏览器profile、HTML、PDF、页图和布局receipt均放一个新的项目Temp/runs目录；用`scripts/render_manuscript_preview.mjs`和`scripts/check_manuscript_pdf_layout.py`。主稿命令沿用`--from=markdown+tex_math_single_backslash --mathml --embed-resources --resource-path=research --css=research/manuscript_preview.css`。

最终阅读PDF和干净源码验收的具体路径、commit、SHA及结果记录在[本次交付验收](review_delivery_acceptance_2026-10-05.md)。这是导师阅读版，后续指定投稿目标时再按对应格式处理。

## 当前结束条件

此次文档工作完成后按用户要求停止。已执行的分析和原实验局限全部保留；没有新增GPU作业或新增人审要求。后续投稿、演示稿或新确认研究可在明确需求后安排。
