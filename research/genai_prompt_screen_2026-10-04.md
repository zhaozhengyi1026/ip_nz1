# GenAI-Bench无评分解析prompt获取与重合筛查

## 实际进展

固定官方ZIP来源`BaiqiL/GenAI-Bench-1600` revision `e51e8a8070fadfbfe1f160436bf14e7664e87247`。它与parquet来源`BaiqiL/GenAI-Bench` revision `94e543b0801feade1419873335191de90b68d164`是不同仓库，不能互换revision。[官方文件列表](https://huggingface.co/datasets/BaiqiL/GenAI-Bench-1600/tree/e51e8a8070fadfbfe1f160436bf14e7664e87247)

官方loader将`genai_image.json`中的prompt及models下的人工评分一起加载；没有独立prompt文件。因此未执行官方loader或下载parquet整表，而使用本项目project_genai_prompts.py仅解析顶层索引、字段名及prompt字符串，其余字段词法跳过，不转成人工评分值。[官方loader](https://github.com/linzhiqiu/t2v_metrics/blob/6ecb74f92028f42c7e64546d3a71e98c8c73068f/dataset.py)

必须准确披露：网络响应包含人工评分字节，程序在内存中扫描了这些字节以定位字段边界；评分值未解码、未输出、未保存原始响应，也未进入选择规则。这不是“评分字节从未到达本机”。跳过字段不做完整评分schema验证，后续标签合法性仍待按协议检查。

- 原始响应SHA256：`a7e15e46786b64f5d3518d3450b2b5a86438f2b946e8d093dcaf0d5c5c094b1e`。
- 仅prompt投影：`Temp/runs/20261004/genai-projection-2340/prompts.json`，SHA256 `76fd6a254866c5fb5e99d5492de66aff714ae9797cdb4dcd2d35189c09d66e04`。
- 1600组，与EvalMuse完整2991组比较，覆盖范围比只查已用清单更保守。
- 忽略空白/大小写的相同对数0；联合char_wb TF-IDF 3–5gram余弦相似度≥0.8的候选对数0。阈值在运行前写入脚本，未按结果调整。
- 公开结果：`artifacts/genai_prompt_overlap_screen_2026-10-04.json`。没有GPU、外部图像下载或逐条评分分析。

## 下一步与边界

通过的是一次词法候选筛查，不是语义独立性认证、图像重复检查或模型训练污染排除。下一步检查候选池内部近似prompt簇并冻结开发/保留划分；尚不揭示保留评分。图像获取及许可审查、开发错误率/功效与实际成本仍未完成，不启动确认性GPU研究。

3项投影测试验证带转义/括号的字符串不会混入评分，以及重复索引、缺失prompt会拒绝；它们不代替对真实评分schema的验证。GitHub匿名API限流，改用git ls-remote固定官方loader版本；HF API可正常返回revision。没有为此读取token。
