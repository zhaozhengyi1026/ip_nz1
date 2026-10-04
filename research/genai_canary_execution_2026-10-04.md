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

## 23:54更新：首次失败与同配置修复

644152权威sacct为FAILED1:0、55秒，子step59秒。失败发生在模型启动前的命令一致性校验，没有创建运行输出目录。Linux只读逐项检查证明manifest和获取receipt SHA一致；差异仅Windows `str(Path)`反斜杠与Linux正斜杠。

修复命令构造为`Path.as_posix()`，生成新冻结`genai_canary_runtime_freeze_v2_2026-10-04.json`（SHA ae1d2c53979af743eb319a8f0529c47a7d27de8503590b78fb3658d8113a6126）。旧freeze、manifest、图像、模型revision、template与调用参数不变；旧freeze描述旧代码，不能用更新后的wrapper重现旧代码hash，历史版本保留在Git。

增加路径格式测试，2项针对性测试通过。只同步新wrapper和v2冻结后，在login节点做轻量CPU预检查：所有source SHA、命令、两个输入SHA及24图SHA均通过，未在login节点跑推理。刷新savail，再手动提交同一配置新作业644184；23:54 squeue/sacct核实RUNNING，dgx-09，容器导入。不是因观察超时重启，也不是自动按结果换样本。

新输出为`artifacts/genai-canary-644184/`，其终态与输出仍待检查。旧失败已花费GPU allocation时间，不能忽略其资源费用或将55秒当模型推理时间。

## 2026-10-05 00:01更新：部分生成失败保留及评分接续

644184权威终态FAILED1:0、2:22（step2:27）。问题生成进程完成文件写入：3成功组、1失败组（01539，claim含显式否定）。该生成器以exit2表示存在结构失败；包装器此前误把任何非零退出码当作基础设施致命失败，评分阶段尚未开始。真实生成阶段wall84.3989秒包含失败尝试、启动和加载，不是纯推理时间。

已修复包装器：生成器exit2只有在模型revision及所有成功/失败组身份、prompt完整一致后才允许继续，其他退出失败仍中止。失败组不替换、不改问题提示或validator、不删除6张对应图像。

问题产物已回收至`Temp/runs/20261004/genai-canary-644184/`。新v3 freeze（SHA9190c4d22d29cf048d74851a080adc5a1926c443f280c3024ecb64f08e8d9a60）固定复用原644184问题文件hash和3/1状态；新作业644247只运行剩余三评分阶段，将原问题逐字节复制到新输出并记录question_reuse.json，不重新生成。旧生成时间/失败成本仍属于整条canary链，不能只报新作业费用。

Linux端新source/命令/复用问题SHA及组对应预检查通过；刷新savail后提交644247，00:01 squeue核实RUNNING、dgx-09。4项针对性测试通过，包括部分失败完整覆盖可以保留、缺失组必须拒绝。这里核的是身份/参数衔接，不是语义正确性或完整评分成功。
