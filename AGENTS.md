# 本地文件创建与整理规则

本文件适用于本仓库及其所有子目录。完整目录说明见 `docs/local_file_rules.md`。

1. 所有临时文件、测试目录、下载缓存和新虚拟环境必须放在本项目 `D:\HKUST\ip_nz1\Temp` 下。不得使用 C 盘用户目录、系统临时目录或桌面存放项目输出；不要更改 HOME/CODEX_HOME。
2. 新任务使用 `Temp/runs/YYYYMMDD/<task>-<job-or-run-id>/`；管理清单放 `Temp/admin/`，可重建缓存放 `Temp/cache/`，新环境放 `Temp/envs/`，传输备份放 `Temp/archives/`。先设置 TEMP/TMP；需要时同时设置 MPLCONFIGDIR/PIP_CACHE_DIR/HF_HOME 等到上述项目目录。
3. 根目录只放项目入口、计划、依赖/配置及规则。代码进 `scripts/`，测试进 `tests/`，集群作业进 `superpod/`，说明进 `docs/`，研究协议/结果进 `research/`，公开冻结证据进 `research/artifacts/`，论文图进 `research/figures/`。
4. 私有人工数据进 `data/human_reviews/`；图片/原始数据进 `data/`；工具进 `.tools/`；第三方仓库进 `external/`。不得把私有标签、身份映射、token、模型权重或完整logits加入Git。
5. 历史路径及冻结artifact不可批量重命名或覆盖。现存旧Temp目录是兼容保留，不是新文件的推荐位置。移动前检查引用与活动进程；保留原路径/新路径/哈希记录。不得移动正在运行任务的输入输出或虚拟环境，不移动浏览器profile以避免损坏用户状态。
6. 新实验输出用唯一日期/run ID，默认拒绝覆盖；临时结果校验后再发布。区别合成测试、人工数据、探索性结果与确认性结果；文件整理不改变科研结论。
7. 不自动删除。先登记用途、引用、体积及是否可恢复；重要数据删除须用户明确授权。遵守已有用户PDF删除，不恢复。
8. 持续更新 `research/task_log.md`，记录时间、工作、结果、输出路径、测试和下一步。提交时显式列出任务文件，避免 `git add .` 或把用户其他修改混入。
