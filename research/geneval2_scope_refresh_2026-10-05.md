# GenEval 2方法与漂移主张边界复核

日期2026-10-05；这是直接邻近方法的有界复核，不是穷尽查新或结果重跑。读[论文v1相关章节](https://arxiv.org/html/2512.16853v1)，重点§3、§5.5及方法/附录结构，并读官方README和完整evaluation.py、soft_tifa_analysis.py。arXiv记录仍列v1；HTML内日期字段与提交历史不是同一字段，不据此推定新的版本发布日期。

## 直接证据与项目区别

论文§5.5按VQA模型和T2I模型的发布时期比较人类对齐AUROC，并指出未来更大分布变化仍可能使Soft-TIFA退化。这不是防漂移保证。本项目的GenAI开发反转和原生成器留出，是固定数据分布下的选择信号诊断，不是有时间顺序、连续重复人工采样的漂移监测。

官方评分源码读取benchmark内预置vqa_list，输出逐问题分数，用算术或几何聚合估计生成模型表现；分析源码按skill和atomicity汇总。上述两个文件未实现固定人工名额下、针对冻结Q相对人工参考的误差发现名单。该观察仅限 inspected 文件，不证明仓库之外或后续文献不存在类似方法；不能声称首先比较整体与原子评估。

git ls-remote读到HEAD `a6e82d2289e8d418f27f0adee77908b07060eea3`，随后访问该commit的[评分源码](https://raw.githubusercontent.com/facebookresearch/GenEval2/a6e82d2289e8d418f27f0adee77908b07060eea3/evaluation.py)及[分析源码](https://raw.githubusercontent.com/facebookresearch/GenEval2/a6e82d2289e8d418f27f0adee77908b07060eea3/soft_tifa_analysis.py)。没有clone、导入或执行：评分模块顶层会加载Qwen权重，不能把普通导入当只读检查。

## 对当前稿的决定

当前论文§2.1已明确不提出后继benchmark或新alignment metric，结论也不宣称通用漂移解决方案；本轮不为了“benchmark drift”标题扩大结论或追加GPU。研究贡献保留为固定预算的评分错误发现、强组件无稳定组合增量、缓存/从零成本差异，以及外部开发失效条件。

本轮未新增时间漂移实验、没有重现对方论文数字，不用对方总体AUROC结果反驳或替代本项目Error Recall/Mass。若之后开展时间漂移监测，需要单独明确时间点、生成器变化、人工参考构念及重复测量设计；现有负面开发pilot本身不满足该要求。
