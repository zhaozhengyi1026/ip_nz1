# 开发图像获取与接续

2026-10-05 15:08（北京时间）启动本机后台获取。仅固定manifest中的322开发prompt × 6生成器 = 1932图，不依据已读开发分数挑图；不提取保留图像，也不读取评分输入。此处扩大的是输入获取，不是GPU实验授权；既有4 GPU小时开发上限和确认实验门禁不变。

输入：`Temp/runs/20261004/genai-dev-inputs-2338/manifest.csv`，SHA由既有公开input plan校验；官方ZIP revision及冻结RangeFile实现保持不变。24图canary文件只读复用并核原receipt SHA及ZIP CRC；其余图片按精确HTTP Range获取、ZIP CRC验证、Pillow解码、SHA记录。没有全ZIP SHA或许可认证主张。

输出：`Temp/runs/20261005/genai-dev-fetch-1510/acquisition/`；外层`stdout.log`、`stderr.log`。启动PID 29864（仅本次进程身份，不能作为以后仍存活的证明）。6个线程各处理一个生成器，不占GPU；D盘启动时可用约250 GB。

程序每张记录progress.jsonl；`--resume`核manifest/下载代码/RangeFile SHA及已有图片SHA，不覆盖不同文件。若写文件时中断留下`.part`，程序会拒绝继续该文件，须保留并检查，不能承诺任意字节位置无损续传。已完整且有记录的图片可直接跳过；无记录完整图须与源重新匹配。网络失败保留已成功项及stderr，无自动换样本、无无限重试。

从项目根目录接续（先确认没有同目录下载进程；TEMP/TMP设在本次外层目录）：

```powershell
& Temp/analysis-cpu-venv-20261003/Scripts/python.exe -u scripts/fetch_genai_development_images.py --manifest Temp/runs/20261004/genai-dev-inputs-2338/manifest.csv --reuse Temp/runs/20261004/genai-image-fetch-2342/canary --output Temp/runs/20261005/genai-dev-fetch-1510/acquisition --resume
```

关闭Codex不终止独立进程；Windows关机不能继续下载，之后按上述命令接续。进度以progress行数及实际进程/错误日志核实，只有最终receipt才表示全部获取完成。

下一步：下载期间准备固定从零/复用成本对照及旧来源图像重复核查；GPU启动前仍须冻结具体实验范围、调用/失败计时实现和费用，不能将1932图下载完成自动等同于1932图GPU任务。保留1278prompt评分仍隔离，开发观察不是确认结论。

15:35结果更新：1932图全部完成；独立复核1932个文件SHA无不一致，文件hash均唯一，解压字节1,152,629,859。公开[获取汇总](artifacts/genai_development_image_acquisition_2026-10-05.json)。新1932图对旧3000图的实际文件及解码RGB比较均无匹配，见[完整精确重复核查](artifacts/genai_development_old_image_overlap_2026-10-05.json)；不证明近重复/语义/训练曝光独立。下载任务已完成，无需再接续。只同步384图pilot输入到集群，1932图尚未全部上集群，未提交全量GPU实验。
