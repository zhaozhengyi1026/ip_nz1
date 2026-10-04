# GenAI开发首轮24张图像获取完成

固定成员为01034/00835/01038/01539，各六个官方生成器。24/24个计划图文对全部取得，未读取人工评分值、未提取保留集图像、未提交GPU。图像留本地研究路径，不在Git中再分发。

官方六ZIP总大小3,489,576,583字节；服务器支持HTTP Range，因此只读取ZIP目录及24个固定成员，累计响应载荷10,052,231字节。解压后24张共14,564,983字节。网络计数不含TLS/HTTP头，也不是GPU费用。

每次请求要求206及精确Content-Range，并检查ETag一致；拒绝服务器忽略Range后的整包响应或压缩包变化。zipfile验证每成员CRC，再用Pillow verify/load检查实际图像可解码。另用PowerShell对24个落盘文件独立重算SHA256，0不匹配、24个唯一hash。CRC和成员hash不等于测量整个压缩包SHA；公开receipt明确`whole_archive_sha256_measured=false`。

- 图片及进度：`Temp/runs/20261004/genai-image-fetch-2342/canary/images/`和`progress.jsonl`。
- 实际完整receipt：同目录`receipt.json`，核验后逐字节复制至`research/artifacts/genai_canary_image_acquisition_2026-10-04.json`，无图像字节或评分值。
- 获取脚本：`scripts/fetch_genai_canary_images.py`；3项测试覆盖正常Range、误返整包和ETag变化。

没有发现24张内部的精确文件重复，但尚未对完整旧图像来源做重复/近似审查；图像许可与模型训练暴露也未认证。官方数据公开提供下载不等于取得重新发布每张图的权利。当前仅本地研究使用。

下一步固定调用source/revision/template并传入SuperPOD，先做24张接口与计时试跑。只在真实接口/完整记录检查后考虑扩大开发范围，不在这24张上选出有利权重或宣称确认性性能。
