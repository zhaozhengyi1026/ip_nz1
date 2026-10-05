# GenAI 开发参考评分分歧诊断

2026-10-05 19:17，仅使用已读取的开发参考与固定384图信号；不解析保留评分、不重新校准或改变主目标。原105个“大误差”仍定义为固定Q相对三人平均参考偏离>.25。

新增事后参考稳健性诊断：三个人的分数都与Q相差>.25且同向。用规范化rater_min/rater_max可精确判断：`min(ratings01)-Q>.25`或`Q-max(ratings01)>.25`，不需要重造人工标签。它不是原“两judge同向共同错误”的定义，也不是新的主要结果。

实际结果：

- 105个平均参考大误差中，53个满足三人都同向大偏差，其中51个Q低于三人、2个Q高于三人。
- 其余52个不满足这个更严格条件，不等于机器正确或参考错误，只说明不能声称三人都支持同样幅度的误差。
- 三人完全同分的131张图中，44个为大误差且全部满足严格条件；原量表最大差1分的201张中，大误差42个、严格9个；差2分的51张中，大误差19个、严格0个；差3分的1张没有大误差。

因此，外部低估现象不能全部归因于“平均分掩盖人工分歧”：存在44个完全同分的大误差，另9个差1分但仍三人同向支持大偏差。同时，近半平均参考大误差不能直接解释成一致人工支持的机器失误。人工一致本身也不证明客观真值，更不能区分校准迁移与参考构念/提取遗漏等原因。

不按严格子集替换主评价、重新选池或宣称某信号恢复优势；这是单个固定开发pilot的事后构念诊断，无新显著性/总体推广结论。结果尚未写入论文。

## 复现与证据

脚本`scripts/diagnose_genai_reference_spread.py`检查两固定输入SHA、384图、三人参考范围及严格阈值，拒绝输出覆盖。独立初步CSV循环与正式脚本总数一致；两合成测试验证“平均大误差不一定三人都支持”与>.25严格边界。

```powershell
& Temp/analysis-cpu-venv-20261003/Scripts/python.exe scripts/diagnose_genai_reference_spread.py --signals Temp/runs/20261005/genai-cost-pilot-signals-1608/signals.csv --labels data/human_reviews/genai_development_20261005/labels.csv --output Temp/runs/20261005/<unique-run>/reference-spread.json
```

先创建未使用目录并设置项目内TEMP/TMP；替换`<unique-run>`。公开[聚合结果](artifacts/genai_reference_spread_diagnostic_2026-10-05.json)不含逐图评分或身份；完整重放需私有标签，公开clone本身不够。
