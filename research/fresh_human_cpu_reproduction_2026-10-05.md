# Fresh48 人工结果 CPU 重放

2026-10-05 19:07实际执行，不是计划或只读旧receipt。以原始CSV、匿名images.csv、私有身份映射、固定rubric/panel和两judge生产receipt/scores为输入，重新运行汇总→12prompt配对bootstrap→公开allowlist导出→32不确定情景。新输出位于`Temp/runs/20261005/fresh-cpu-replay-1907/`，不覆盖历史。

四文件SHA与原件一致，逐字节重现：

| 新输出 | 比较原件 | SHA256 |
|---|---|---|
| summary.json | Temp/runs/20261005/fresh-human-review-1737/summary.json | 13eace5b2e7b08fd51c03ebf9668de953c4ef2b81486ad60dd0b1e3d6f05a6db |
| paired.json | 同上目录/paired.json | 65892ea1e919eb8c1860f3a988e04b9ab106e4d5e933d7ba6a2f04cc8c58dd6c |
| public.json | research/artifacts/fresh_human_panel_aggregate_v2_2026-10-05.json | fc4a0596273ff7f02ce90a29ca6632aff51b94ea080359e767101ed6bf57e934 |
| sensitivity.json | research/artifacts/fresh_uncertain_sensitivity_2026-10-05.json | 2706ad9bf80a31a80647ed04c6f50a4c7fd7440882f50b0d9cabec1c345c6a9f |

## 输入与边界

必须有项目已有CPU环境及numpy、私有原CSV/映射和生产scores；仅clone公开Git仓库不足以执行完整链。汇总含身份和逐图答案，只能留本地忽略目录。公开聚合/敏感性只含allowlist结果与来源SHA。

本次重放不需要图片解码、网络、VPN、GPU或读取GenAI保留评分；没有重推理或重新人工裁决，不能证明机器预测/人工参考的客观正确性。它证实当前分析代码在相同已保存输入上能重现实际发表的聚合与配对区间，不是跨平台或独立人员复现认证。

## 重放命令

在仓库根目录运行，`fresh-cpu-replay-new01`须替换为未使用的日期/run ID。每个正式脚本拒绝覆盖；每步非零立即停止。

```powershell
$freshReplay = 'D:\HKUST\ip_nz1\Temp\runs\20261005\fresh-cpu-replay-new01'
New-Item -ItemType Directory -Path $freshReplay -ErrorAction Stop | Out-Null
$env:TEMP = $freshReplay
$env:TMP = $freshReplay
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONIOENCODING = 'utf-8'
$freshPython = 'Temp/analysis-cpu-venv-20261003/Scripts/python.exe'
$freshAnnotations = 'data/human_reviews/incoming/fresh48-20261005-1737/fresh_t2i_annotations.csv'
$freshMapping = 'Temp/fresh-t2i-blind-assets-20261004/PRIVATE_identity_map.csv'
$freshQwen = 'Temp/fresh-t2i-vlm-qwen38-642365'
$freshGemma = 'Temp/fresh-t2i-vlm-gemma4-642366'
& $freshPython scripts/summarize_fresh_human_panel.py --annotations $freshAnnotations --review Temp/fresh-t2i-blind-assets-20261004/review --mapping $freshMapping --judge-run $freshQwen --judge-run $freshGemma --output $freshReplay/summary.json
if ($LASTEXITCODE -ne 0) { throw 'Summary failed' }
& $freshPython scripts/analyze_fresh_prompt_pairs.py --summary $freshReplay/summary.json --output $freshReplay/paired.json
if ($LASTEXITCODE -ne 0) { throw 'Paired analysis failed' }
& $freshPython scripts/publish_fresh_human_aggregate.py --summary $freshReplay/summary.json --paired $freshReplay/paired.json --output $freshReplay/public.json
if ($LASTEXITCODE -ne 0) { throw 'Aggregate failed' }
& $freshPython scripts/analyze_fresh_uncertain_sensitivity.py --summary $freshReplay/summary.json --annotations $freshAnnotations --mapping $freshMapping --qwen-run $freshQwen --gemma-run $freshGemma --output $freshReplay/sensitivity.json
if ($LASTEXITCODE -ne 0) { throw 'Sensitivity failed' }
Get-FileHash -LiteralPath $freshReplay/summary.json,$freshReplay/paired.json,$freshReplay/public.json,$freshReplay/sensitivity.json -Algorithm SHA256
```

SHA不同则保留输出并检查来源/序列化/代码，不覆盖冻结文件来使检查通过。正确重放不需要发布私有summary或CSV。
