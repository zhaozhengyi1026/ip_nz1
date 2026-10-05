# GenAI CPU分析复现与公开边界

交付更新：当前统一公开命令为`python scripts/verify_public_package.py --output Temp/runs/20261005/<new-run>/public-receipt.json`，具体环境设置见[交付说明](review_delivery_2026-10-05.md)。GenAI专项现在同时核原11项pilot和新6项transport关联；下文11项/三个测试是16:32历史时点。

## 实际完成的重放

2026-10-05 16:32，在新的`Temp/runs/20261005/genai-cpu-reproduction-1634/`中依次运行成本checker、固定校准信号/名单构建和开发统计。使用既有CPU环境，不下载、不联网、不启动GPU、不解析保留评分。成本checker不读参考，信号构建隔离参考；最后统计步骤确实读取既有私有开发参考。

独立逐字节比较五个新输出与原输出，全部一致：

| 输出 | SHA-256 |
|---|---|
| measurement.json | 417267ca47fa92c61c4a338c7aa62b1d49da075b1adbe0fdea341423f0eeb78e |
| results.json | 837ce412e1ba3360cf0b7467130b77e4c9c6cbf8b51183a2f262078a1b9c1143 |
| signals.csv | e9da0bcfdd64eb821e375ff72cbabd5d938a7f883d45cbf8df3002218e1cbc2e |
| selections.json | 89c3213f8cdd4bf3d5b1d039cd25b96c6a6d6565c114ee068b02a7d57e2c6258 |
| receipt.json | 09eebd8fc6669461883115b02a987b3d8b7bbc576bfc365b5447d39ec25c861d |

这证明当前本机输入和源码可确定性重建现有成本、信号、15名单及开发端点/固定簇区间，不是独立统计实现、GPU推理复跑、全logits认证或语义正确性证明。

## 哪些输入不是公开仓库的一部分

公开正文一致性入口：`python scripts/check_manuscript_genai_numbers.py`。实际运行通过11个5.15内指定关联，覆盖raw五方法捕获数/mass、L−D双指标区间、原rank38/ceil39数量、生成失败和fresh成本比/共同基线。三个测试验证当前文本通过、交换方法数和改错成本比会拒绝。它读取公开汇总，不读私有参考，不独立重算统计，也不覆盖该节全部数字或整篇论文。图像/评分语义仍未认证。

Git包含运行冻结、manifest、旧校准及公开汇总，但不包含完整生产回收目录、图片、逐图信号或私有开发标签。只clone仓库不能运行完整CPU重放。成本checker需要645547原始生产JSON、journal、阶段meta等完整目录；build脚本会验证其所有文件集合/hash。统计需要原规范化开发标签，位于data/human_reviews/genai_development_20261005/labels.csv，不能用合成测试或新48图答案替代。

不要为绕过缺输入而删除hash门禁、伪造receipt或读取保留标签。公开汇总检查只能证明它覆盖的数字/来源，不能替代完整推理复现。模型运行参数和版本见genai_cost_pilot_runtime_freeze_2026-10-05.json；GPU命令依赖冻结SuperPOD容器、权重及输入路径，不应在本机或登录节点直接执行。

## 本机CPU重放命令

从仓库根目录运行，`$reproPath`必须换为不存在的新run ID，拒绝覆盖。以下示例尚未另行运行，实际已运行目录如上。

```powershell
$reproPath='D:\HKUST\ip_nz1\Temp\runs\20261005\genai-cpu-reproduction-run02'
New-Item -ItemType Directory -Path $reproPath -ErrorAction Stop | Out-Null
$env:TEMP=$reproPath
$env:TMP=$reproPath
$env:PYTHONDONTWRITEBYTECODE='1'
$py='Temp/analysis-cpu-venv-20261003/Scripts/python.exe'
& $py scripts/summarize_genai_cost_pilot.py --run Temp/runs/20261005/genai-cost-pilot-645547 --output $reproPath/measurement.json
if ($LASTEXITCODE -ne 0) { throw 'cost validation failed' }
& $py scripts/build_genai_pilot_signals.py --run Temp/runs/20261005/genai-cost-pilot-645547 --measurement $reproPath/measurement.json --output $reproPath/signals
if ($LASTEXITCODE -ne 0) { throw 'signal construction failed' }
& $py scripts/evaluate_genai_development_pilot.py --signals-dir $reproPath/signals --output $reproPath/results.json
if ($LASTEXITCODE -ne 0) { throw 'development analysis failed' }
```

原selector的后验开发诊断是另一脚本，不能混入预定pilot结果。实际36名单重建和针对性测试见任务日志16:31条目。所有结果仍只支持开发失败边界，不改变独立保留确认尚未执行的状态。
