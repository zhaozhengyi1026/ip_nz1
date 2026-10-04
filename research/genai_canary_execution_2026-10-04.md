# GenAI 24图接口试跑：已提交

2026-10-04 23:51（北京时间）：SuperPOD作业644152处于RUNNING，normal分区、dgx-09、单GPU、1小时上限，容器正在导入。不是完成或已通过门禁。

提交前已rsync传输11个明确代码/输入文件及24张图片，两个传输退出码均0；刷新savail有可用资源。批作业为`superpod/genai_canary.sbatch`，未在login节点跑模型。

运行冻结：`artifacts/genai_canary_runtime_freeze_2026-10-04.json`，SHA256 `18aeca83813b758cb9e5114c8e31539f1284f0e9cc6fb4a98be515df522f8799`。明确代码SHA、24图manifest和获取receipt SHA及逐阶段命令。执行入口先核所有源和图片hash，任一不匹配不进入模型；唯一作业输出目录拒绝覆盖。

四阶段复用原管线：

1. Qwen3-VL-8B（revision0c351dd…）以原claim/question提示生成问题，两个token上限1536。
2. 同revision Qwen整体评分，原template，生成上限8；包含首样本repeat和前2图batch诊断。
3. Gemma3-12B（revision96b6f1…）同原整体template与诊断。
4. 同revision Qwen原子评分，原template，保留问题生成失败的不可用记录。

extra judge不在本轮，不能把这次接口试跑称同成本完整对照。阶段wall时间记录包括进程启动/加载等，旧生成器未补完整逐次失败计时，因此本轮也不关闭完整失败成本门禁。问题结构成功不代表语义正确。

远端结果：`/scratch/mscbdtspod2026/zzhaodn/ip_nz1/artifacts/genai-canary-644152/`；Slurm日志同artifacts下`slurm-genai-canary-644152.{out,err}`。需要检查最终sacct和实际四阶段产物，不能只看squeue消失或进度文本判成功。任何失败保留记录，不自动重启或换样本。

1项针对性命令测试通过（四阶段固定revision、不同输出、问题路径衔接和允许失败标志）。未把该测试当实际GPU成功；当前没有读取开发或保留人工评分。
