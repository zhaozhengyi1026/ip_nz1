# 本地文件存放规则

## 去哪里找东西

| 位置 | 内容 | Git |
|---|---|---|
| 根目录 | README、plan、AGENTS、依赖及Git配置 | 是 |
| `docs/` | 本地使用说明、文件规则和导航 | 是 |
| `scripts/`、`tests/` | 正式代码、自动测试 | 是 |
| `scripts/legacy/slides/` | 旧PPT修补工具；不属于实验流程 | 是 |
| `superpod/` | SSH/集群运行说明和Slurm作业 | 是 |
| `research/` | 研究方案、协议、分析报告、论文和任务日志 | 是 |
| `research/artifacts/` | 可公开、经过核验的冻结记录/汇总；已有私有文件除外 | 仅公开文件 |
| `research/figures/` | 论文中正式使用的图 | 是 |
| `data/` | 原始数据、图片及人工标签 | 否 |
| `data/human_reviews/incoming/` | 用户交回的原始审查CSV，不改内容 | 否 |
| `external/` | 第三方项目源码 | 否 |
| `.tools/` | rsync等本地工具，保持可执行路径稳定 | 否 |
| `human_on_demand_defense_codexppt_final/` | 现有提案PPT和讲稿 | 是 |
| `human_on_demand_defense/` | 旧幻灯片制作工作区，历史保留 | 否 |
| `Temp/` | 临时输出、缓存、环境、测试和历史实验回收件 | 否 |

研究文档较多，但已被代码、冻结凭证和历史日志引用。本轮采用分类导航而非整体搬迁，避免破坏可复现路径。已有私有标签位于research/artifacts的，按旧流程兼容保留；新人工输入统一放data/human_reviews，不批量迁移旧冻结输入。

## 新文件创建规则

- 先选择文件角色，再确定目录，不在根目录临时堆放CSV、图片、脚本、日志或压缩包。
- 新任务目录：`Temp/runs/20261004/fresh-generation-643701/`。命名用英文小写、连字符和明确的实验/job ID；跨系统文件名不含空格、冒号和中文标点。正式报告可沿用现有`name_YYYY-MM-DD.md`约定。
- 一次实验一个目录，保留receipt及stdout/stderr，状态明确为planned/running/completed/failed。失败记录不删除；不要以final/latest等模糊命名覆盖旧版本。
- 管理/目录盘点：`Temp/admin/organization-YYYYMMDD-HHMMSS/`；传输Git bundle：`Temp/archives/git-bundles/`；可重建缓存：`Temp/cache/<tool>/`；新环境：`Temp/envs/<purpose>-<date>/`。
- 输入数据保持只读。校验成功后才将公开结果发布到research/artifacts；不要把整个Temp目录或全logits拷入Git。大于10MiB的新增公开文件要说明必要性，优先发布小汇总、SHA及复现命令。
- token只使用登录工具/受控环境变量，不写日志、命令回显、receipt、配置或仓库。路径清单可能暴露私有文件名，完整清单留本地，不公开。

## Windows启动任务前

```powershell
$projectTemp = Join-Path (Get-Location) 'Temp'
$taskTemp = Join-Path $projectTemp 'runs/20261004/my-task-run01'
New-Item -ItemType Directory -Force $taskTemp | Out-Null
$env:TEMP = $taskTemp
$env:TMP = $taskTemp
$env:MPLCONFIGDIR = Join-Path $projectTemp 'cache/matplotlib'
$env:PIP_CACHE_DIR = Join-Path $projectTemp 'cache/pip'
```

日期与run ID按实际任务更换；始终在仓库根目录运行。缓存变量按工具需要设置，不设置无关变量，也不覆盖HOME。pytest还需显式`--basetemp <task>/pytest`；npm/Hugging Face/编译缓存需要时指定项目内cache子目录。默认CPU环境目前仍是`Temp/analysis-cpu-venv-20261003/`，移动venv会使绝对路径失效，因此保留它。

## 历史文件、移动与删除

- 已冻结结果、历史输入、浏览器profile、工具和虚拟环境保留原路径；旧Temp目录仅允许继续既有工作流，不用于新的临时堆放。
- 本次归档的传输备份和原始审查CSV，移动前后逐文件SHA相同；映射在本地管理目录。没有删除文件，没有释放空间承诺。重复文件先登记，不凭文件名判定可删除。
- 移动必须在D盘本项目内、目标不存在、无活动任务引用；禁止用跨shell拼接命令进行批量删除/移动。历史日志不修改，新日志记录路径迁移。
- 需要清理空间时先提出文件清单、大小、恢复来源与风险，取得明确删除授权后操作。本规则不构成删除授权。

## 盘点命令

```powershell
& Temp/analysis-cpu-venv-20261003/Scripts/python.exe scripts/inventory_local_workspace.py --output Temp/admin/organization-YYYYMMDD-HHMMSS
```

输出`files.csv`（逐路径分类）与`summary.json`（数量/逻辑大小）。只读取文件元数据，不读取文件内容，不跟随symlink/junction。逻辑大小不是文件系统实际占用，也不能用来判断可删除性。使用新的输出目录，命令拒绝覆盖旧盘点。
