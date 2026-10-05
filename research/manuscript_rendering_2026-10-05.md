# 当前论文阅读PDF核查

来源：未修改的`research/manuscript_v0.md`（Draft v4，2026-10-04），SHA `3b71086f8fe2d3e050ac79d7fb91a4df788ad801e2c25098137f8ffbd690dae3`。本轮将全面审计P4的“最新正文变化后尚未渲染”缺口推进为此版本的实际阅读排版核查，不是投稿模板或整个项目已完成。

## 产物与实际结果

- HTML：`Temp/runs/20261005/manuscript-render-1550/preview.html`，SHA `ff281de169a3efe988d25ad42cbb7756bef0f9f7d558dd76b8789d77ca978fba`。
- 阅读PDF：`Temp/runs/20261005/manuscript-render-1550/browser/reading.pdf`，22页，SHA `ecbfd7f9c9c9bdd62245b73171743b1af49510231146e8136fe99352490f8b82`。
- Chrome实测：1个h1、31个MathML、5幅原图完成解码（旧10月3日PDF只有4图），1400px视口/1024px正文宽。A4、0.6inch margins，离线embed资源，未投稿/对外发布PDF。
- PyMuPDF全22页：文本bbox越出页面0，源标题未提取0，最后文本块为独立标题的候选0；5图出现在9/10/12/14/18页。全页PNG、缩略总览与receipt位于同任务目录`pages/`。
- 实际查看22页缩略总览，并放大查看17/18/19页，覆盖新增5.14正文、54cell图区间/图注及转入Discussion/Limitations处，没有观察到明显裁切。缩略图不支持逐句可读或每页细排版认证，数字正确性未在此重新复算。

## 复用方式

正式复用脚本`render_manuscript_preview.mjs`（本机Chrome/Node内置CDP）及`check_manuscript_pdf_layout.py`（既有D盘Anaconda的PyMuPDF/Pillow）；生成/检查目录均拒绝复用旧运行目录。先用Pandoc按10月3日已验证的math extension命令生成唯一HTML，再执行：

```powershell
node scripts/render_manuscript_preview.mjs <html> <unique-browser-output>
python scripts/check_manuscript_pdf_layout.py --pdf <reading.pdf> --source research/manuscript_v0.md --output <unique-pages-output>
```

TEMP/TMP、browser profile及图片全部在本项目D盘Temp/runs；旧PDF/profile保留不动。CPU分析venv没有fitz，本次改用已存在的`D:/anaconda3/python.exe`，没有安装依赖或在C盘生成输出。一次文本诊断因GBK无法打印数学Unicode报错，随后设置PYTHONIOENCODING=utf-8，不影响PDF产物。

## 边界

此正文尚未整合正在运行的384图GenAI开发pilot；该实验和成本小试目前独立报告。后续若论文内容/图表变更，必须重建和检查新版本，不将本次hash/页数沿用为自动验收。未认证全部引用准确、全部图片标签可读、论文新颖性、投稿适配或独立确认完成。
