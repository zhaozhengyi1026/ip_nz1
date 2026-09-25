# Human-on-Demand：有限人工预算下的 T2I 评估器错误审核

更新日期：2026-09-17。状态：研究计划，尚无实验结果。

暂定英文题目：**Can Disagreement Help Humans Find T2I Judge Errors?**

资源约束：一人、两个月、有限 GPU；优先复用公开图像和既有人工标签，不训练生成模型，不开展大规模新标注。

## 1. 选定的问题

如果只能人工检查 10% 的文本—图像对，应该检查哪些样本？常见选择是多个自动评估器意见不同的样本，但它们也可能对同一张图给出相近且错误的评分。本项目检验：**整体 judge 与 atomic judge 的差异，能否帮助发现 disagreement sampling 遗漏的共同错误，并在未见生成模型上保持收益？**

这里每个 judge 都是一张一张评价图片，不涉及左右交换、第三张图片或多图上下文。

例如，提示词要求“两只红鸟站在蓝色长椅上”。两个 judge 的整体评分都较高，但逐项检查发现只有一只鸟。这样的差异可以作为人工审核线索；它不是错误的证明，因为原子检查本身也可能错，整体评分也不必等于所有条件的算术平均。

主任务是**有限预算下发现自动评分错误**，不是重新设计一个通用 T2I 分数，不是保证恢复完整排行榜。

### 1.1 最低可行贡献

1. 把 T2I evaluator audit 明确定义为“固定人工预算下的错误发现（error triage）”问题，而不是重新设计一个 T2I 总分。
2. 定量分析不同家族的 T2I judges 一致判断时，相对独立人工审计标签的共同错误及其分布。
3. 验证 holistic–atomic discrepancy 能否在相同人工预算和匹配推理成本下，补充分歧采样；主要指标为 Error Recall@B 和 Captured Error Mass@B。
4. 给出按 prompt 隔离、尽可能跨生成模型验证的可复现审核协议，公开选择规则、成本和失败案例。

这是一个待验证的小规模实证研究，不预先保证首次性或发表结果。不能把“少量人工＋自动评价”“分歧采样”“原子检查”单独称为创新。本文唯一拟主张的增量是：**在固定人工预算下，holistic–atomic discrepancy 是否能提高 evaluator error 的发现效率，并且这种收益是否能跨生成模型迁移。**若已有工作覆盖相同问题、信号和迁移协议，应在第一周调整或停止，不能仅换一个任务名称。

### 1.2 与 GenEval 2 的明确边界

GenEval 2 已经使用 atomic visual primitives、逐 atom 人工标注，并提出 Soft-TIFA 将 atom-level 判断聚合为 prompt-level 分数。因此，本文不把以下内容作为创新：新的 atomic benchmark、原子分数聚合公式、整体—原子相关性、或“原子评价更接近人类”这一结论。

本文与 GenEval 2 的区别在于研究目标和实验单位：GenEval 2 主要构建更难的 T2I benchmark 并提高 human alignment；本文固定现有 judges 和测试池，把样本选择作为一个有限预算审计问题，比较 random、disagreement、atomic-only、discrepancy 和 combined sampling 在同一人工预算下发现 evaluator 错误的能力。GenEval 2 的数据最多作为外部测试集，不能直接复用其人工标签来制造本文的“真值”。

### 1.2 与原计划的关系

原来的“学习原子聚合权重、依赖图和 MLP”不再是主线。原子分解仅作为审核信号，不开展聚合架构竞赛、错误严重性学习或大规模偏好训练。此前查阅的 TIFA、DSG、Gecko、EvalMuse、VisionReward 等仍用于定位已有机制和选择数据。

本目录未提供个人既有项目的代码和实验，因此这里的“已有工作”主要指公开研究，不能视为已完成与个人全部研究成果的查重。

## 2. 与已有工作的关系

### 2.1 查新范围与证据边界

截至上述日期，结合此前查阅的 T2I 评价论文，以及本轮补充的主动评价、有限标注采样、prediction-powered evaluation 和 judge 可靠性研究进行定位。以下对照用于明确研究范围，不等于所有论文均已全文复现，更不构成穷尽性新颖性证明。

第一周必须阅读最直接近邻的正文、附录和可用代码，记录“任务目标、选择信号、人工预算、测试划分、成本对照、迁移设置”。不能仅凭摘要没有提及，就断言某工作没有对应实验。2026 年预印本与正式发表工作分开记录。

### 2.2 人工预算、主动采样与统计评价：最直接近邻

| 工作 | 已有内容 | 与本项目的关系和约束 |
| --- | --- | --- |
| Query by Committee [1] | 以委员会分歧选择需要获取标签的样本 | 分歧采样是经典思想，不能作为新算法；本项目固定 judges，不通过审核重训生成器 |
| Active Testing [2] | 为模型评价主动选择测试标签，并处理选择引入的估计偏差 | “节省测试标注”已有系统研究；发现更多错误与无偏估计总体性能是不同目标 |
| Active Surrogate Estimators [3] | 利用代理模型提高有限标签下模型评价的效率 | 轻量错误预测器属于已有方法家族；如果引入学习式选择，须交代监督成本与对照 |
| CASF：Better than Random [4] | 在 NLG 中选择人工评价子集，提高系统排序可靠性 | 不能声称首次研究有限人工预算或恢复排名；其代表性采样目标与错误富集不同 |
| Metric Match [5] | 选择人工标注子集，估计 LLM judge 与人工之间的相关性可靠度 | 最直接的 judge 元评价近邻之一；本项目主目标是找出高误差个例，不是估计相关系数 |
| Prediction-Powered Ranking of LLMs [6] | 结合少量人工和大量模型比较，给出模型排名的不确定性 | 若扩展排行榜，必须对照；本阶段不声称具有同类统计保证 |
| Which Metrics Save the Most Human Annotation? [7] | 用 prediction-powered evaluation/meta-evaluation 研究自动指标节省人工的能力 | “省多少人工”本身已有直接研究；需区分误差发现率和总体指标估计效率 |
| PRECISE [8] | 使用 prediction-powered 方法校正 LLM 评价的偏差，应用于排序评价 | 简单将被选样本替换成人工标签，不等同于有偏差控制的估计方法 |

重点判断：上述研究使宽泛的 Human-on-Demand 题目不够独特。本项目只把候选增量落在 **固定人工预算下的 evaluator error triage：holistic–atomic discrepancy 是否能补充分歧采样，并在生成模型留出集上保持 Error Recall@B / Captured Error Mass@B 的收益**。这不是新的 atomic metric，也不是新的 T2I benchmark；组合是否有增量仍需实证验证。

CASF 和 Metric Match 的优化目标不同，不强行把它们改造成错误发现算法再宣布胜出。若加入总体排名或相关性估计实验，则应按其原目标实现和比较。主实验优先采用目标一致的错误预测、分歧和不确定性基线。

### 2.3 T2I 整体与原子评价：信号来源不是创新

| 工作 | 已有内容 | 本项目采用或避免的做法 |
| --- | --- | --- |
| TIFA [9] | 从提示词构造问答，检查图像条件满足情况 | 原子问答已有先例；采用冻结的问题生成流程 |
| DSG [10] | 原子命题和依赖结构，处理回答一致性 | 不把依赖关系作为新贡献；若使用官方依赖规则，准确记录其置零且保留分母的行为 |
| Gecko [11] | 问题覆盖、过滤、VQA 分数处理和人类评价协议 | 整体与原子尺度需要校准；分解遗漏和 QA 偏差必须检查 |
| VQAScore / GenAI-Bench [12] | 整体图文匹配评分及人类评价数据 | 整体评价参照和候选数据；不能默认分解优于整体 |
| EvalMuse [13] | 整体及元素人工反馈、相应评价模型 | 首选数据候选；人类整体评分用于审核目标，人工元素标签不能偷偷进入选择器 |
| VisionReward [14] | 细粒度清单及学习式加权视觉奖励 | 不再把学习原子权重作为贡献，也不直接把偏好奖励当纯对齐真值 |
| RubricRM [15] | 输入自适应的评价维度、权重与评分标准 | 动态 rubric 不是空白；本项目采用固定轻量流程控制变量 |
| REVEALER [16] | 元素级定位、推理与对齐判断 | 更强原子 judge 是可能的替代来源，不是本阶段必须训练或复现的对象 |

拟用的“整体—原子差异”不是逻辑矛盾检测的充分条件：整体评分可以容忍小细节缺失，原子均值也不具有天然的人类严重性含义。必须用独立人工标签检验其是否真的有助于选样。

### 2.4 评估器失效、校准与相关误差

| 工作/方向 | 已有研究范围 | 对本项目的约束 |
| --- | --- | --- |
| What makes a good metric? [17] | 图文一致性指标的构念效度、输入敏感性和捷径 | “judge 会错”“yes bias 存在”不足以构成贡献；要测预算下的可发现性 |
| FineGRAIN [18] | T2I 失败模式及 VLM judges 的识别能力 | 错误分类不新；不能把其自动标注直接当独立人工真值 |
| On Calibration of Modern Neural Networks [19] | 预测概率校准 | 一致不等于置信；自报 confidence、分数高低也不等于校准过的错误概率 |
| Selective prediction / learning to defer | 拒答、转交专家、风险—覆盖率权衡 | 主动交给人不新；本项目做固定池的一次性审核，而非训练通用转交策略 |
| Ensemble uncertainty / correlated errors | 多模型可能共享偏差，不确定性依赖模型与分布 | 不能声称首次发现共同错误；第一周补查多模态 judge 的相关误差与审核工作 |

后两类是明确的查新待办，不以泛泛方向名替代正式引用。若最终贡献涉及置信校准或学习式转交，必须增加相应原始论文和直接基线后才能提出该主张。

不同家族模型也可能共享预训练数据和视觉偏差，因此“跨家族”只减少同源因素，不证明错误独立。整体与原子由同一模型给出，也可能一起遗漏同一条件；需要报告这种失败情况。

### 2.5 人工标签及研究目标

| 数据/工作 | 用途 | 限制 |
| --- | --- | --- |
| EvalMuse [13] | 整体对齐标签主数据候选 | 审计实际公开划分、图像和生成器元数据，不按论文总量假设全可下载 |
| Gecko [11]、GenAI-Bench [12] | 独立对齐数据候选 | 不混用单图评分、成对比较、不同评分模板 |
| RichHF [20] | 错配与局部问题分析，备选外部数据 | 区域/词标签不直接等于连续整体对齐分数 |
| MHP / MPS [21] | 区分语义对齐、审美、细节和总体偏好 | 检查实际标签与模型发布范围 |
| Pick-a-Pic [22]、HPS v2 [23] | 偏好任务的背景或未来扩展 | 综合偏好不作为本阶段对齐标签的替代品 |
| Verifiable and Reproducible Human Evaluation [24] | 人工评价流程和可复现性 | 报告评分尺度、人数、聚合方法与标签不确定性 |

公开人工评分是参考标准，不是无误真值。高标注分歧样本上的“自动错误”需单独分析；不能只人工复核方法选中的好看案例。

### 2.6 主张清单与投稿前查新

可以尝试验证：

- 在指定数据和 judges 上，低分歧区域包含多少共同错误，分歧采样会漏掉多少。
- 整体—原子差异在已有分歧、不确定性、提示词复杂度之外是否有增量价值。
- 增量价值在未见提示词、生成模型及合理成本约束下是否保持。

不能直接主张：

- 首次用人工校正自动评价、首次主动采样、首次发现模型共同偏差。
- 首次原子评价、首次学习权重，或整体—原子不一致必然意味着整体错。
- 自动恢复无偏排行榜、获得统计覆盖保证，或已证明现实标注工时节省。
- 仅在一个 judge 组合上有效即可推广到所有 T2I evaluators。

第一周与投稿前分别检索：T2I/VLM judge auditing、shared/correlated errors、agreement failure、budgeted human evaluation、active testing、selective prediction、holistic/atomic inconsistency。优先追踪 [2]–[8]、[11]、[13]、[17]、[18] 的引用与后续论文。保存逐篇对照表和检索日期。

## 3. 操作定义与假设

### 3.1 固定被审核对象

样本 i 为提示词和一张生成图像。人工整体对齐标签 y_i 按数据集量表映射到 [0,1]。两个 judge 的整体分数在开发集上分别校准后为 s1_i、s2_i。

- 固定自动基准分数：q_i = (s1_i + s2_i) / 2。
- 连续误差：e_i = |q_i - y_i|，作为主要、少依赖阈值的审核目标。
- 显著错误：E_i = 1[e_i > δ]。
- judge 分歧：d_i = |s1_i - s2_i|。
- 一致区域：d_i ≤ τ。
- 共同错误：一致区域中，两位 judge 都与 y_i 相差超过 δ，且误差同向。

δ 根据量表和开发集标注噪声确定，τ 在开发集预设；测试后不得为突出结果修改。报告预先约定的阈值敏感性。没有额外置信证据时，只称“一致错误”，不用“高置信错误”。

所有选样方法审核同一个冻结的 q_i。不能让某方法换了更强评分器，再将误差变化归因于选样。

### 3.2 原子差异信号

仅从提示词生成条件问题，缓存并在所有对应图片间复用。对每张图获得原子软分数，计算简单平均 a_i；开发集拟合低容量映射 g，使其与整体评分尺度可比较。

候选差异信号：

- c_i = |q_i - g(a_i)|。
- 方向性分量：整体高估线索 max(q_i - g(a_i), 0)。
- 辅助控制：原子数、提示词长度、最低原子分数、无效答案率。

g 的输入不能包含测试人工标签。映射会吸收部分尺度差异，但不能证明整体与原子测量完全相同。原子预测的可用性、unknown 和解析失败单独记录，不一律当作“不满足”。

### 3.3 假设

- H1：一致区域中存在具有实际规模的共同错误，分歧采样不能充分覆盖。
- H2：c_i 在 d_i 和简单复杂度特征之外提供错误预测信息。
- H3：同等人工预算下，结合两类信号优于强分歧/错误预测基线。
- H4：收益不是单纯增加推理调用的结果，且至少在一个明确的分布外设置中保持。

假设允许被否定。只观察到 H1 不足以自动形成有价值的研究论文。

## 4. 数据与防泄漏

### 4.1 数据审计

首选检查 EvalMuse；备选 Gecko 或 GenAI-Bench 中实际公开且适配的单图人工对齐标签。主数据必须有图片、提示词、人工评分及清楚的评分说明。跨生成模型主张还必须有可信的 generator ID。

记录：

- 实际下载数量、许可、失效链接和过滤规则。
- 人工量表、每图标注人数、聚合方式、是否存在原始评分。
- 整体标签是否独立获得，不能由原子标签重新聚合制造“人工整体真值”。
- 生成器、提示词来源、重复图像和近重复提示词。
- judges 或 reward models 是否已在该数据上训练；不明确则披露。
- 数据缺失是否集中在某个生成模型或难度类别。

EvalMuse 的论文规模与官方公开子集可能不同，不能预先假定全部测试标签或元数据可用。若所有候选都不支持任务，不临时改用自动伪标签充当人工标签。

### 4.2 规模和划分

- 第一周：300–500 个样本，全部作为探索/开发数据，不再作为最终测试。
- 正式阶段：暂定总计 2,000–4,000 个可用样本，按速度测试、独立提示词数和错误事件数调整。
- 开发数据用于校准、固定阈值和选择规则；测试数据锁定后只用于最终评价。
- 同一提示词及其近重复版本不能跨开发/测试泄漏。
- 有足够元数据时，将至少一个生成模型完整留出；开发时不使用其人工标签。主结果同时满足未见提示词和未见生成器。
- 元数据不足时，可用独立数据集迁移，但明确这是跨数据集实验，不冒称跨生成器泛化。
- 外部验证为优先扩展项，不为堆数据牺牲主协议质量。

测试选择器只读取图像、提示词和自动特征。人工标签由独立评价模块保存，先保存选样 ID，再揭示对应标签。禁止依据测试错误挑数据、调阈值或调组合权重。

### 4.3 人工预算如何计算

5%、10%、20% 指固定测试池中可揭示人工标签的样本比例，10% 为主预算。开发集已用标签另行列账，不能把“测试只用 10%”写成“全流程只需 10% 人工”。

已有评分常由多人聚合，一个样本标签揭示并不等于一次现实人工操作。结果先解释为离线标签预算效率，不直接折算现实工时或费用。

本人仅做约 50–100 个样本的数据/案例复核，按随机、分歧高、差异高、共同错误等预定层抽取；不把单人复核称为新的多人金标准。

## 5. 模型、方法和公平基线

### 5.1 推理范围

选择两个不同家族、约 7B–14B 级别且许可合适的开放 VLM；具体检查点在第一周依据显存、速度、评分输出能力和数据重叠确定，锁定版本。不默认同时驻留显存，顺序加载运行。

固定单图整体评分提示词、解码参数和预处理。原子检查先用一个 judge，第二个原子后端仅作小规模稳健性检查。优先批量/缓存推理，原子问题数量与覆盖规则由开发集决定，不能看图片或测试标签后挑问题。

不训练 VLM，不生成数万张新图，不依赖大量付费 API。

### 5.2 一次性审核策略

所有方法从相同测试池选择 B 个样本：

| 策略 | 定义 | 地位 |
| --- | --- | --- |
| Random | 均匀随机，重复 100 个随机种子 | 必须 |
| Disagreement | 按 d_i 从高到低选 | 必须 |
| Uncertainty | 按开发集验证过的不确定性信号选 | 能可靠取得时必须；不得把低评分直接叫低置信度 |
| Complexity | 原子数/提示词长度等简单难度排序 | 必须，排除只是在挑复杂提示词 |
| Atomic-only | 最低原子分数或原子未满足比例 | 必须，检验是否真的需要差异 |
| Discrepancy-only | 按 c_i 选择 | 必须 |
| Disagreement + discrepancy | 两者开发集百分位的固定加权和 | 首个候选方法，权重只在开发集决定 |
| Learned error predictor | 同一开发集上的低容量回归/逻辑模型，预测 e_i 或 E_i | 可选增强；比较加入 c_i 前后，训练预算一致 |
| Oracle | 按真实 e_i 或 E_i 排序 | 仅离线上界，不是可部署方法 |

不先做多轮主动学习、不做复杂神经选择器。自报置信度若不可校准，作为弱探索基线明确标注；重复整体评分的方差可作为替代，但要计费。

### 5.3 推理成本控制

原子检查需要额外调用，不能默认是“廉价”优势。至少做：

1. 基础成本层：两个整体 judges 的随机/分歧选择。
2. 增强成本层：整体＋原子；同时比较使用相近 GPU 时间/视觉输入次数/token 预算的额外整体评分或独立 judge。
3. 同信息层：所有学习式选择器获得相同特征预算，通过消融判断 c_i 的增量；不能故意不给基线可用信号。

记录实际总 GPU 时间、每图时间、视觉输入次数、生成 token、显存峰值和失败率。相同调用数不一定相同成本；至少同时给时间与调用量。若原子方案仅在显著更多算力下获益，应如实呈现成本—效果曲线，不宣称全面更优。

## 6. 实验和统计

### E1：一致是否可靠？

报告 d_i 与 e_i 的关系、一致区域的错误率、共同错误占比，以及分歧采样遗漏的共同错误。按生成器、提示词复杂度、可用错误类别和人工标注分歧切片。

高一致性不等于低风险是背景问题；核心在于量化其对实际审核预算的影响。

### E2：固定预算能发现多少错误？

主指标：

- Error recall@B：选中的显著错误数 / 全池显著错误数。
- Precision@B：选中的显著错误数 / B。
- Captured error mass@B：所选样本 e_i 总和 / 全池 e_i 总和。
- 共同错误发现率，以及未选部分残留的平均误差。

全池结果为主，低分歧子集为机制分析。不能只在为候选信号量身定做的子集上报胜利。分母为零时记为不可计算，并报告事件数。

### E3：增量与成本消融

比较 d、c、原子低分、复杂度、不确定性及其组合；在同开发标签预算和同容量预测器下增减 c。对照额外整体调用，检查收益是否只是多计算了一次。

小规模替换原子后端、问题模板、校准方式，检查结果是否依赖单个提示词工程选择。失败解析保持相同处理规则。

### E4：迁移

在预先留出的生成模型上重复 E2/E3，不重新拟合选择器或校准器。资源允许再增加一个数据集；若迁移收益消失，将适用范围收窄，不用同分布成绩替代跨模型主张。

### 6.1 统计报告

- 提示词为聚类单位做配对 bootstrap，建议 2,000 次；同提示词的多张图不能当完全独立样本。
- 以 Recall@10% 和 Captured error mass@10% 为预注册主结果，其他预算及切片为辅助。
- 报告与最强适用基线的差值和 95% 区间、错误事件数及独立提示词数。
- 随机基线的种子波动与数据抽样不确定性分开。
- 固定生成器集合下的置信区间不表示能推广到任意未见模型。
- 若错误事件太少，不以不显著证明方法等价；说明统计能力不足。
- 阈值、校准方式、方法选择和停止规则在最终测试前冻结。

### 6.2 排行榜：只作可选扩展

用选中样本的人工评分替换 q_i，可测当前有限池的剩余误差和生成器均分变化。但选择是有偏的，未审核区域仍可能系统性出错；这不是无偏总体估计，更不具有排名覆盖保证。

只有主线提前完成，才考虑带随机探索、已知纳入概率和适当估计器的扩展，并按 Active Testing/PPI 等已有方法设计。两个月主目标不包含新统计理论、完整排行榜恢复或对 10% 预算的保证。

## 7. 第一周立项门槛

按顺序完成：

1. 阅读直接近邻并形成差异表，特别检查已有多模态审核是否使用相同整体—原子信号。
2. 确认至少一个可合法使用的公开人工对齐数据集；抽查图片、评分、生成器字段。
3. 跑通 300–500 个开发样本的两个整体 judges 与原子流程，实测速度和输出有效率。
4. 观察一致错误的数量、差异信号的增量，以及相同预算下与分歧基线的差距。
5. 估算正式实验总调用和复核量，冻结正式协议。

继续条件：未发现直接覆盖核心设计的研究；数据和成本可行；共同错误不是极少事件；候选信号有值得进一步验证的增量。例如 Recall@10% 相比强基线提高约 5 个百分点可作为实践参考，但不是统计定律或必须凑出的阈值。

停止或收缩条件：

- 发现直接重复，且两个月内没有清楚、可验证的新差异。
- 没有合适的独立人工标签；不以新增数千人工标注强行补救。
- 同成本基线已解释全部收益，或信号只是原子数量/低原子分数的替代。
- 跨生成器所需元数据缺失，则删除该主张并重新评估研究价值。
- 推理成本超出可用时间，优先缩减数据和扩展实验，不添加训练任务。

预实验不要求达到最终显著性，但应有足够错误事件支撑判断；记录失败和不确定性，不反复更换子集直到出现正结果。

## 8. 八周安排

| 周次 | 工作 | 交付物 |
| --- | --- | --- |
| 第 1 周 | 直接查新、数据审计、300–500 样本预实验、速度测试 | 继续/停止判断与冻结的研究边界 |
| 第 2 周 | 数据去重和划分，评分校准，缓存与选样/标签隔离 | 数据清单、配置、可运行最小管线 |
| 第 3 周 | 主数据整体与原子推理；基础选择策略 | 完整自动特征及成本日志 |
| 第 4 周 | 正式预算实验、同成本对照 | E1/E2 主结果与初步区间 |
| 第 5 周 | 消融及留出生成器验证 | E3/E4、失败案例 |
| 第 6 周 | 小规模人工复核；必要的外部验证 | 误差解释、局限和稳健性结果 |
| 第 7 周 | 完成论文初稿和复现文档，更新查新 | 图表、初稿、配置与脚本 |
| 第 8 周 | 检查泄漏、复跑关键配置、收缩主张并定稿 | 可复现实验包与研究稿 |

最先删除的扩展：排行榜、额外数据集、第三个 judge、大量模板、学习式选择器。必须保留：数据隔离、强基线、成本对照、误差事件数和置信区间。

## 9. 资源、产物与成功标准

不预先承诺 GPU 总小时数：第一周分别测整体调用、单原子检查、批处理效率，按实际样本数和问题数估算，并预留重跑时间。检查显存容量和精度设置；量化版本固定，不混用不同精度结果。

预计新增人工工作以文献阅读、数据审计和 50–100 个案例复核为主。公开标签承担正式离线评价，不将下载到的标签描述为本项目自行标注。

交付：

- 数据 manifest、来源/许可说明、prompt-disjoint 和 generator-holdout 划分。
- judges、模板、校准参数、自动特征和成本日志。
- 一次性预算选择与隐藏标签评测脚本、随机基线和 oracle 上界。
- 主表、成本曲线、迁移/消融结果和预定规则抽取的案例。
- 相关工作逐项对照和明确的负面结果/适用范围。

成功不是做出很多表，而是能够可信回答：**在相同人工审核预算下，什么信号能找到分歧采样漏掉的 T2I judge 错误，收益是否值得额外成本，在哪些分布上失效？** 如果没有稳定增量，就据实结束，不把工程完成等同于研究贡献。

## 10. 参考资料

以下链接对应前述研究定位；第一周仍需完成直接近邻的正文、附录和实现核查。

1. Seung et al. Query by Committee (1992). [出版信息](https://collaborate.princeton.edu/en/publications/query-by-committee/)
2. Kossen et al. Active Testing: Sample-Efficient Model Evaluation (ICML 2021). [论文](https://proceedings.mlr.press/v139/kossen21a.html)
3. Kossen et al. Active Surrogate Estimators: An Active Learning Approach to Label-Efficient Model Evaluation (2022). [论文](https://arxiv.org/abs/2202.06881)
4. Ruan et al. Better than Random: Reliable NLG Human Evaluation with Constrained Active Sampling (AAAI 2024). [论文](https://ojs.aaai.org/index.php/AAAI/article/view/29857)
5. Unell et al. Metric Match: A Subset Selection Approach to Evaluating LLM Judge Reliability (2026 预印本). [论文](https://arxiv.org/abs/2606.15029)
6. Prediction-Powered Ranking of Large Language Models (2024). [论文](https://arxiv.org/abs/2402.17826)
7. Gao et al. Which Metrics Save the Most Human Annotation? Prediction-Powered Evaluation and Meta-Evaluation (2026). [论文](https://arxiv.org/abs/2608.26638)
8. Divekar and Majumder. PRECISE: Reducing the Bias of LLM Evaluations Using Prediction-Powered Ranking Estimation (2026). [作者机构出版页](https://www.amazon.science/publications/precise-reducing-the-bias-of-llm-evaluations-using-prediction-powered-ranking-estimation)
9. TIFA: Accurate and Interpretable Text-to-Image Faithfulness Evaluation with Question Answering (2023). [论文](https://arxiv.org/abs/2303.11897)
10. Davidsonian Scene Graph (DSG). [论文](https://arxiv.org/abs/2310.18235)
11. Revisiting Text-to-Image Evaluation with Gecko. [论文](https://arxiv.org/abs/2404.16820)
12. Evaluating Text-to-Visual Generation with Image-to-Text Generation (VQAScore / GenAI-Bench). [论文](https://arxiv.org/abs/2404.01291)
13. EvalMuse: A Comprehensive Benchmark for Text-to-Image Evaluation. [论文](https://arxiv.org/abs/2412.18150) · [官方仓库](https://github.com/DYEvaLab/EvalMuse)
14. VisionReward: Fine-Grained Multi-Dimensional Human Preference Learning for Image and Video Generation. [论文](https://arxiv.org/abs/2412.21059)
15. RubricRM (2026 预印本). [论文](https://arxiv.org/abs/2608.26956)
16. REVEALER: Reinforcement-Guided Visual Reasoning for Element-Level Text-Image Alignment Evaluation (ACL 2026). [论文](https://aclanthology.org/2026.acl-long.2200/)
17. What makes a good metric? Evaluating automatic metrics for text-to-image consistency. [论文](https://arxiv.org/abs/2412.13989)
18. FineGRAIN: Evaluating Failure Modes of Text-to-Image Models with Vision Language Model Judges. [论文](https://arxiv.org/abs/2512.02161)
19. Guo et al. On Calibration of Modern Neural Networks (ICML 2017). [论文](https://proceedings.mlr.press/v70/guo17a.html)
20. Rich Human Feedback for Text-to-Image Generation (CVPR 2024). [论文](https://arxiv.org/abs/2312.10240)
21. MPS / MHP. [论文](https://arxiv.org/abs/2405.14705) · [官方仓库](https://github.com/Kwai-Kolors/MPS)
22. Pick-a-Pic: An Open Dataset of User Preferences for Text-to-Image Generation. [论文](https://arxiv.org/abs/2305.01569)
23. Human Preference Score v2. [论文](https://arxiv.org/abs/2306.09341)
24. Toward Verifiable and Reproducible Human Evaluation for Text-to-Image Generation (CVPR 2023). [论文](https://arxiv.org/abs/2304.01816)
25. GenEval 2: Addressing Benchmark Drift in Text-to-Image Evaluation (2025/2026). [论文](https://arxiv.org/abs/2512.16853) · [代码与数据](https://github.com/facebookresearch/GenEval2)
