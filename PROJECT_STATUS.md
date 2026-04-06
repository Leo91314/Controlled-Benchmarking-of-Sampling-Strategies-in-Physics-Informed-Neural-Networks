# PROJECT_STATUS

## Stage A - 远程连接与环境探测
- 时间: 2026-03-31T19:33:46+08:00
- 状态: 已完成并验证
- 目标: 建立远程连接并完成环境探测，输出可执行后续方案

### 已完成项
1. SSH 连接验证
- 非交互式 SSH key 登录验证失败（无 key 登录）
- 交互式 SSH 登录验证成功

2. 系统与工具链探测
- OS: Ubuntu 24.04.4 LTS
- Kernel: Linux 6.17.0-19-generic x86_64
- GPU: NVIDIA GeForce RTX 4090 D (24GB)
- Driver/CUDA Runtime: 580.126.09 / CUDA 13.0 (`nvidia-smi`)
- CUDA Toolkit (`nvcc`): 未安装
- Python: 3.13.5
- pip: 25.1
- conda: 25.7.0
- docker: 28.2.2 (daemon 可访问)
- git: 2.43.0

3. 资源与目录探测
- `/` 分区: 438G 总量，16G 可用，使用率 97%
- `/data`: 15T 总量，14T 可用，使用率 1%
- 推荐工作目录: `/data/pinn_camwa_sakana`

### 风险与阻塞
1. root 分区空间紧张，不适合继续在 `/home` 扩展环境。
2. 当前 Python 3.13 对部分科学计算/深度学习依赖兼容性风险较高。
3. 缺少 `nvcc`（可选），若后续不编译 CUDA 扩展可暂不安装。

### 最小修复策略（已制定，待 Stage C 执行）
1. 在 `/data` 新建 conda 环境（Python 3.11）。
2. 优先安装可直接运行 PINN baseline 的依赖，不先扩展额外组件。
3. 保留 Docker 方案作为可回滚替代执行路径。

### 验证输出
- 关键命令已执行并返回有效输出: `nvidia-smi`, `python --version`, `pip --version`, `conda --version`, `docker --version`, `git --version`, `df -h`
- 日志已写入本文件与 `RUNBOOK.md`

### 下一步
- 进入 Stage B，在 `/data/pinn_camwa_sakana` 初始化仓库与固定目录结构。

## Stage B - 项目初始化
- 时间: 2026-03-31T19:00+08:00 (approx)
- 状态: 已完成并验证
- 目标: 在 `/data/pinn_camwa_sakana` 完成仓库与结构初始化，统一管理项目文档

### 已完成项
1. 创建项目根目录并初始化 Git 仓库。
2. 按约定创建目录结构与占位文件。
3. 将 `/home/user/PROJECT_STATUS.md`、`/home/user/RUNBOOK.md` 复制到项目根目录。
4. 新建并填充 `README.md`、`TODO.md`、`DECISIONS.md`、`.gitignore`。
5. 初始化 `experiments/registry.csv` 表头与 `.gitkeep` 占位。

### 验证
- `find` 检查目录结构。
- `ls -la` 检查关键文件存在。
- `git rev-parse --is-inside-work-tree` 与 `git status -sb` 检查仓库状态。

### 结果
- Stage B 范围内任务完成，未进入 Stage C。

## Stage C - 环境与依赖配置
- 时间: 2026-03-31T20:00+08:00 (approx)
- 状态: 已完成并验证
- 目标: 在项目内建立 Python 3.11 独立运行环境，完成依赖安装与导入验证，不进入 Stage D

### 执行摘要
1. 检查 conda 管理能力：`conda 25.7.0` 可用，确定 conda 为主方案。
2. 在项目内使用前缀环境：`/data/pinn_camwa_sakana/.conda/envs/pinn311`，避免污染系统 Python 3.13。
3. 完善 `environment/requirements.txt`、`environment/environment.yml`、`environment/Dockerfile`、`environment/setup_remote.sh`。
4. 运行 `./environment/setup_remote.sh` 完成创建/更新与导入检查。
5. 二次运行 `setup_remote.sh` 验证幂等性（存在环境时走 update 路径并再次通过检查）。

### 关键实测输出
- `python --version` -> `Python 3.11.15` (in `pinn311`)
- `pip --version` -> `pip 26.0.1` (python 3.11)
- `python -c "import torch; print(torch.__version__)"` -> `2.4.1`
- `python -c "import numpy, scipy, matplotlib, pandas, yaml, sklearn, tqdm; print('IMPORT_OK')"` -> `IMPORT_OK`
- `python -c "import torch; print(torch.cuda.is_available())"` -> `True`
- 版本矩阵（实测）:
  - torch 2.4.1, numpy 1.26.4, scipy 1.12.0, matplotlib 3.8.4, pandas 2.2.3, pyyaml 6.0.3, sklearn 1.5.2, tqdm 4.66.6, torch cuda 12.1

### 与既有记录的差异
- Stage A 记录系统默认 Python 为 3.13.5；当前已新增项目内 Python 3.11 环境并优先用于项目运行。
- 初版宽松依赖约束会拉取较新包版本；已在本阶段收紧 `environment.yml` 到更稳定常见的版本区间并完成重装验证。

### 风险与注意事项
1. conda 仍提示 base 可升级（非阻塞项），本阶段未改动系统/base conda。
2. Dockerfile 已作为保底方案写入，但本阶段未执行 docker build/训练验证。
3. `setup_remote.sh` 已具备基础幂等性（create/update 分支），后续可在 Stage C+ 加入更细粒度日志落盘。

### 结果
- Stage C 目标达成：环境与依赖真实安装并验证通过，未进入 Stage D。

### Stage C 回读修正
- 回读时发现 `.conda/` 未在 `.gitignore` 中，已补充忽略规则：`.conda/`、`.venv-py311/`。
- 修正后 `git status -sb` 不再出现本地环境目录噪声条目。

## Stage D-min - Poisson + Uniform 最小闭环
- 时间: 2026-03-31T20:30+08:00 (approx)
- 状态: 已完成并验证
- 执行边界:
  - 仅实现 Poisson PDE + uniform sampler
  - 仅实现 `train.py` / `eval.py` / `plot.py` 及最小依赖模块
  - 不进入 Burgers/Helmholtz，不进入 residual/hybrid_rb，不进入 E 及之后

### 实现文件（最小必要）
- `src/pde/poisson.py`
- `src/models/mlp.py`
- `src/models/pinn.py`
- `src/samplers/uniform.py`
- `src/losses/pinn_losses.py`
- `src/train.py`
- `src/eval.py`
- `src/plot.py`
- `src/utils.py`
- `configs/common.yaml`
- `configs/poisson.yaml`

### 真实执行与结果
1. 训练命令（已执行）
- `python -m src.train --config configs/poisson.yaml --run_name poisson_uniform_smoke`
- 关键日志：epoch 400 时 `relative_l2` ~ 6.48e-03

2. 评估命令（已执行）
- `python -m src.eval --config configs/poisson.yaml --run_dir experiments/runs/poisson_uniform_smoke`
- 输出 `metrics.json`（真实生成）

3. 作图命令（已执行）
- `python -m src.plot --config configs/poisson.yaml --run_dir experiments/runs/poisson_uniform_smoke`
- 输出真实图像：`figures/loss_curve.png`、`figures/solution_error.png`

4. 输出目录核验（已执行）
- `experiments/runs/poisson_uniform_smoke/` 下已确认存在：
  - `metrics.json`
  - `config_snapshot.yaml`
  - `train_log.csv`
  - `figures/loss_curve.png`
  - `figures/solution_error.png`

### 指标快照（metrics.json）
- relative_l2_error: 0.0064774793572723866
- boundary_error: 0.0036508413031697273
- residual_mse: 0.003169733565300703
- epoch: 400
- wall_clock_sec: 1.213012933731079

### 限制与风险
1. 本轮为 smoke 级最小闭环，目标是链条真实跑通，不追求最优精度。
2. 训练/评估过程出现一次性 CUDA context 警告（cuBLAS context 初始化），不影响结果产出。
3. 尚未实现 Burgers/Helmholtz、residual/hybrid_rb、多 seed、批量实验与汇总。

## Stage D-poisson-sampler-extension - residual/hybrid 补做
- 时间: 2026-03-31T20:55+08:00 (approx)
- 状态: 已完成并验证
- 执行边界:
  - 仅 Poisson 采样扩展（uniform 已有基线 + 新增 residual/hybrid）
  - 不进入 Burgers/Helmholtz，不进入多 seed，不进入 Stage E/F 及之后

### 预检查结论
1. `experiments/runs/poisson_residual_smoke` 不存在。
2. `experiments/runs/poisson_hybrid_smoke` 不存在。
3. `src/samplers/residual.py` 与 `src/samplers/hybrid_rb.py` 为空文件。
4. `train.py` 仅支持 `sampler=uniform`，不支持配置切换。

### 最小实现改动
- 新增实现:
  - `src/samplers/residual.py`: 残差引导重采样（候选点残差加权采样 + 少量 uniform 混合）
  - `src/samplers/hybrid_rb.py`: 在 residual 基础上加入 boundary-band 采样
- 最小修改:
  - `src/train.py`: 支持 `uniform/residual/hybrid_rb` 配置切换
  - `src/eval.py`: `metrics.json` 中 sampler 字段改为从配置读取
  - `configs/ablation_residual.yaml`
  - `configs/ablation_hybrid.yaml`

### 真实运行（已执行）
1. residual 实验
- train: `python -m src.train --config configs/ablation_residual.yaml`
- eval: `python -m src.eval --config configs/ablation_residual.yaml --run_dir experiments/runs/poisson_residual_smoke`
- plot: `python -m src.plot --config configs/ablation_residual.yaml --run_dir experiments/runs/poisson_residual_smoke`

2. hybrid 实验
- train: `python -m src.train --config configs/ablation_hybrid.yaml`
- eval: `python -m src.eval --config configs/ablation_hybrid.yaml --run_dir experiments/runs/poisson_hybrid_smoke`
- plot: `python -m src.plot --config configs/ablation_hybrid.yaml --run_dir experiments/runs/poisson_hybrid_smoke`

### 产物核验
- `poisson_residual_smoke` 与 `poisson_hybrid_smoke` 均已确认存在：
  - `metrics.json`
  - `config_snapshot.yaml`
  - `train_log.csv`
  - `figures/` 图像文件

### 指标快照
- residual:
  - relative_l2_error: 0.0034326973836869
  - boundary_error: 0.001695488695986569
  - residual_mse: 0.0016269678017124534
- hybrid_rb:
  - relative_l2_error: 0.005673658102750778
  - boundary_error: 0.0034056073054671288
  - residual_mse: 0.001415724167600274

### uniform 是否重跑
- 未重跑 uniform。
- 理由：uniform 分支的采样协议（均匀 interior + 边界点）与损失定义未改变，本轮仅扩展 sampler 选择分支。

### 风险与限制
1. 本轮仍为 smoke 级比较，尚未进入多 seed 统计，结论仅用于链路验证。
2. 训练/评估中仍出现一次性 CUDA context 警告（非阻塞）。

## Stage K - 全面问题修复与链路加固
- 时间: 2026-03-31T21:10+08:00 (approx)
- 状态: 已完成并验证
- 目标: 解决空壳脚本/模块、补齐自动化链路、执行多 seed 与多 PDE smoke 验证

### 已修复问题
1. 空壳实现已补齐：
- `src/aggregate_results.py`
- `scripts/run_single.sh`
- `scripts/run_multiseed.sh`
- `scripts/run_batch.sh`
- `scripts/sanity_check.sh`
- `scripts/make_paper_assets.sh`
- `configs/ablation_uniform.yaml`
- `configs/burgers.yaml`
- `configs/helmholtz.yaml`
- `paper/*` 与 `submission/*` 初稿骨架
- `sakana/templates/pinn_camwa/*` 受控模板文档/脚本

2. 训练入口能力扩展：
- `train/eval/plot` 从 Poisson-only 扩展到 1D `poisson_1d / burgers_1d_steady / helmholtz_1d`。
- 保持采样切换：`uniform / residual / hybrid_rb`。

3. 汇总统计修复：
- `aggregate_results.py` 新增 `analysis_mode=seed_only|all`；默认 `seed_only`，避免将 sanity 与无 seed 试验混入正式比较统计。

### 真实执行与验证
1. 项目 sanity：
- `bash scripts/sanity_check.sh` 通过。

2. Poisson 三采样多 seed（真实运行）：
- seeds: 42/43/44
- sampler: uniform/residual/hybrid_rb
- 目录存在性已核验：`metrics.json / config_snapshot.yaml / train_log.csv / figures/*.png`

3. 多 PDE smoke（真实运行）：
- `burgers_uniform_smoke` 已 train/eval/plot 完成
- `helmholtz_uniform_smoke` 已 train/eval/plot 完成

4. 自动汇总与论文资产：
- `python -m src.aggregate_results` 执行成功
- `bash scripts/make_paper_assets.sh` 执行成功
- 产物存在：
  - `experiments/registry.csv`
  - `experiments/summaries/main_results.csv`
  - `reports/tables/{main_results,ablation_results,wall_clock_cost}.csv`
  - `reports/figures/{poisson_relative_l2_bar,poisson_wall_clock_bar,poisson_convergence_curves}.png`

### 指标摘要（Poisson, seed-only统计）
- uniform (n=3): relL2 mean=1.2619e-02, wall-clock mean=1.4095s
- residual (n=3): relL2 mean=3.1142e-03, wall-clock mean=2.1727s
- hybrid_rb (n=3): relL2 mean=5.1864e-03, wall-clock mean=2.1346s

### 当前风险与限制
1. Burgers/Helmholtz 当前仅完成 uniform smoke；结果误差较高（仍属真实输出）。
2. Burgers/Helmholtz 的 residual/hybrid 及多 seed 尚未执行。
3. 论文 LaTeX 为 draft 骨架，尚未进行正式编译与投稿级润色。

## Post-Audit Rebaseline
- 时间: 2026-04-01
- 状态: 已冻结并重基线
- 决策: 接受当前已完成内容（包括越界内容），不回滚，以当前仓库状态作为新阶段基线。

### 已真实完成（审计已证实）
1. Poisson 三采样（uniform/residual/hybrid_rb）已形成可运行链路，并有真实产物与指标。
2. `train/eval/plot/aggregate` 与核心脚本可执行，`registry/tables/figures` 已生成。
3. `paper/`、`submission/`、`sakana/templates/pinn_camwa/` 非空，具备 draft 级结构化内容。
4. `burgers_uniform_smoke` 与 `helmholtz_uniform_smoke` 目录及产物完整存在。

### 已完成但越界（相对先前阶段边界）
1. 在“仅 Poisson 扩展”之后，提前执行了多 seed 运行。
2. 提前执行了 Burgers/Helmholtz 的 smoke 运行。
3. 提前落地了论文/投稿/Sakana 模板资产。

### 当前处理原则
1. 不回滚、不否认既有真实产物。
2. 从本节起按“受控分阶段推进”恢复执行纪律。
3. 后续任何协议级调整必须先写入 `DECISIONS.md` 再执行。

## Stage L - Poisson 主结果核验与定版
- 时间: 2026-04-02
- 状态: 已完成并验证
- 范围限制: 仅核验现有 Poisson 结果证据链；未新增实验、未改代码。

### 核验动作
1. 审计全部 Poisson 运行目录并确认产物完整性。
2. 对 `seed42/43/44` 的 9 个 Poisson 运行执行协议一致性检查（网络结构与训练预算字段）。
3. 复算 registry 的 Poisson seed 子集统计并对照 `reports/tables/main_results.csv`。
4. 核对 `reports/figures/poisson_*` 文件存在与非空。
5. 输出审计记录：`reports/notes/poisson_main_result_audit.md`。

### 核验结论
1. Poisson 主比较协议一致，预算公平，未发现必须重跑的问题。
2. 当前主结果基线固定为 9-run 子集：
   - `poisson_{uniform,residual,hybrid_rb}_smoke_seed{42,43,44}`。
3. `poisson_uniform_sanity` 与非 seed 的 `poisson_*_smoke` 仅保留为 smoke/辅助证据，不纳入主结果统计。
4. 当前证据足以支撑 Poisson 主结果段（draft）。

## Stage M - Controlled Expansion Tier 0/1 (Burgers formal auxiliary result)
- 时间: 2026-04-02
- 状态: Tier 0 + Tier 1 已完成并验证
- 范围: 在冻结基线基础上，先审计链路，再补齐 Burgers 三采样 3-seed 正式辅结果。

### Tier 0（先审计）
1. 已确认 `train/eval/plot` 支持按配置切换 `pde` 与 `sampler`。
2. 已确认 `run_multiseed.sh`、`aggregate_results.py`、registry/table 链路可覆盖新增 run。
3. 发现并修复最小阻塞：聚合脚本原先只生成 Poisson 汇总图；已最小修改为按 PDE 自动生成汇总图。

### Tier 1（Burgers 正式小规模对比）
1. 新增配置：
- `configs/burgers_ablation_uniform.yaml`
- `configs/burgers_ablation_residual.yaml`
- `configs/burgers_ablation_hybrid.yaml`

2. 真实运行（已完成）：
- `bash scripts/run_multiseed.sh configs/burgers_ablation_uniform.yaml "42 43 44" burgers_uniform_main`
- `bash scripts/run_multiseed.sh configs/burgers_ablation_residual.yaml "42 43 44" burgers_residual_main`
- `bash scripts/run_multiseed.sh configs/burgers_ablation_hybrid.yaml "42 43 44" burgers_hybrid_main`

3. 产物核验（9/9 通过）：
- `metrics.json`
- `config_snapshot.yaml`
- `train_log.csv`
- `figures/*.png`

4. 聚合与资产更新：
- `python -m src.aggregate_results --analysis_mode seed_only`
- 已生成 Burgers 图：
  - `reports/figures/burgers_relative_l2_bar.png`
  - `reports/figures/burgers_wall_clock_bar.png`
  - `reports/figures/burgers_convergence_curves.png`
- `reports/tables/main_results.csv` 已包含 Burgers 3 行（uniform/residual/hybrid_rb，n_runs=3）。

5. 审计文档：
- `reports/notes/burgers_main_result_audit.md`（已写入）

### 当前结果结论（受控表述）
1. Burgers 已从 smoke 升级为“正式辅结果（3 sampler x 3 seed）”。
2. 该协议下 residual 的相对 L2 均值低于 uniform，但方差更高；hybrid_rb 未显示优于 residual。
3. Burgers 整体误差水平仍偏高，需在 Discussion 中作为局限性而非泛化结论。

## Stage N - Tier 2 Helmholtz extension decision and execution
- 时间: 2026-04-02
- 状态: 已完成并验证
- 范围: 先单 seed 预检查，再按规则决定是否升级为正式 3-seed。

### Tier 2 gate precheck
1. 已执行：
- `helmholtz_uniform_precheck_s42`
- `helmholtz_residual_precheck_s42`
- `helmholtz_hybrid_precheck_s42`
2. 三者均成功，且产物完整（metrics/config/train_log/figures）。

### Tier 2 formal execution
1. 已执行 3 sampler x 3 seed：
- `helmholtz_uniform_main_seed{42,43,44}`
- `helmholtz_residual_main_seed{42,43,44}`
- `helmholtz_hybrid_main_seed{42,43,44}`
2. 9/9 run 产物完整，聚合后进入 `registry/tables/figures`。

### 关键修正
1. 发现预检查 run 名带 `_seed42` 会误入 `seed_only` 主统计。
2. 已将预检查目录重命名为 `_s42` 后缀，并重新聚合，恢复 Helmholtz 主表 `n_runs=3`。

### 当前结论（受控）
1. Helmholtz 可作为正式辅结果（流程稳定，产物完整）。
2. 当前协议下 Helmholtz 三采样绝对误差均偏高，采样器间优势不明显。
3. 该结果同时作为 limitation evidence，在 Discussion 中需谨慎表述。

## Stage O - Tier 3 small enhancements (2/2 done)
- 时间: 2026-04-02
- 状态: 已完成并验证
- 范围: 不新增训练，只做小而有价值的证据增强。

### 增强项 1: failure case
1. 选取失败案例：`burgers_hybrid_main_seed42`（当前 seed 结果中相对误差最高）。
2. 产出：
- `reports/failure_cases/burgers_hybrid_main_seed42_solution_error.png`
- `reports/failure_cases/burgers_hybrid_main_seed42_loss_curve.png`
- `reports/notes/tier3_failure_case_note.md`

### 增强项 2: wall-clock 稳定性汇总
1. 基于 seed-only 运行统计每个 `pde-sampler` 的 mean/std/CV。
2. 产出：
- `reports/tables/wall_clock_stability_summary.csv`
- `reports/notes/tier3_wall_clock_stability.md`

### 停止判定
- 已满足停止条件：
  1) Poisson + Burgers 已形成双 PDE 正式结果；
  2) Helmholtz 已形成正式辅结果并给出 limitation 定位；
  3) Tier 3 已完成 2 个小规模增强。
- 从本点起应停止新增实验，转入结果整理与文稿对齐。

## Stage L - Task 1 Hybrid 组件消融（最小高价值补实验）
- 时间: 2026-04-03
- 状态: 已完成并验证
- 执行环境说明:
  - 目标路径 `/data/pinn_camwa_sakana` 在当前会话不可达（本机无该目录，SSH key 登录失败）。
  - 本轮在本机镜像仓库执行。

### 目标
- 验证 `hybrid_rb` 的 boundary-aware allocation 是否有独立贡献，而非 residual 波动。

### 本轮新增运行目录
- Poisson:
  - `experiments/runs/poisson_hybrid_ablation_bf0_s42`
  - `experiments/runs/poisson_hybrid_ablation_bf10_s42`
  - `experiments/runs/poisson_hybrid_ablation_bf30_s42`
  - `experiments/runs/poisson_hybrid_ablation_bf50_s42`
- Burgers (single-seed precheck):
  - `experiments/runs/burgers_hybrid_ablation_bf0_s42`
  - `experiments/runs/burgers_hybrid_ablation_bf30_s42`
  - `experiments/runs/burgers_hybrid_ablation_bf50_s42`

### 产物验证
- 每个新增 run 均已验证存在：
  - `metrics.json`
  - `config_snapshot.yaml`
  - `train_log.csv`
  - `figures/loss_curve.png`, `figures/solution_error.png`

### 新增汇总与图表
- `reports/tables/hybrid_component_ablation_summary.csv`
- `reports/figures/hybrid_ablation_poisson.png`
- `reports/figures/hybrid_ablation_burgers.png`
- `reports/notes/hybrid_component_ablation.md`

### 关键结果（seed42）
- Poisson:
  - residual baseline: relative_l2=0.003433
  - hybrid bf=0.0: 0.003386
  - hybrid bf=0.1: 0.001218 (best)
  - hybrid bf=0.3: 0.003675
  - hybrid bf=0.5: 0.005316
- Burgers:
  - residual baseline: relative_l2=1.012792
  - hybrid bf=0.0/0.3/0.5: 1.980274 / 1.982450 / 1.983876

### 解释边界
- Poisson 单 seed 证据支持 boundary-aware 组件有可观测贡献。
- Burgers 单 seed 预检查不支持该组件在当前设置下带来稳定增益。
- 该结论已写入审计说明，不做正向包装。

### 审计与主结果隔离
- 为避免污染 `seed_only` 主统计，本轮新增目录采用 `_s42` 后缀，不使用 `_seed42`。
- 已执行 `python -m src.aggregate_results --analysis_mode seed_only`：
  - `experiments/registry.csv` 已纳入新 runs；
  - `reports/tables/main_results.csv` 主结果行数与均值保持不变。

### 下一步
- 进入 Task 2（Burgers 参数敏感性 staged search）：
  1) 以当前边界分数扫结果为 Stage-1；
  2) 做 band_width_fraction 小规模二阶段筛选；
  3) 对最有代表性的 1–2 配置补 3 seeds。

## Stage L-2 - Task 2 Burgers 参数敏感性（受控 staged search）
- 时间: 2026-04-03
- 状态: 已完成并验证
- 执行环境说明:
  - 本轮在本机镜像仓库执行。

### 目标
- 回答 Burgers 上 `hybrid_rb` 未稳定占优是否由参数设置不合理导致。

### 执行内容
1. Stage-1（single-seed）：`boundary_fraction` 扫描
- 已有输入 + 新增对照表：`reports/tables/burgers_sensitivity_stage1_boundary_fraction.csv`
2. Stage-2（single-seed）：`band_width_fraction` 扫描
- `reports/tables/burgers_sensitivity_stage2_band_width.csv`
3. 代表性 3-seed 对比（s42/s43/s44）
- `residual_sensitivity`
- `hybrid_tuned_bf0`
- `hybrid_default_bf30`
- 汇总：`reports/tables/burgers_tuned_vs_default_comparison.csv`

### 新增运行目录（本任务）
- `experiments/runs/burgers_residual_sensitivity_s42`
- `experiments/runs/burgers_residual_sensitivity_s43`
- `experiments/runs/burgers_residual_sensitivity_s44`
- `experiments/runs/burgers_hybrid_sensitivity_bw005_s42`
- `experiments/runs/burgers_hybrid_sensitivity_bw020_s42`
- `experiments/runs/burgers_hybrid_ablation_bf0_s43`
- `experiments/runs/burgers_hybrid_ablation_bf0_s44`
- `experiments/runs/burgers_hybrid_ablation_bf30_s43`
- `experiments/runs/burgers_hybrid_ablation_bf30_s44`

### 产物
- 审计说明：`reports/notes/burgers_sensitivity_study.md`
- 图：
  - `reports/figures/burgers_sensitivity_boundary_fraction.png`
  - `reports/figures/burgers_sensitivity_band_width_fraction.png`
- 表：
  - `reports/tables/burgers_sensitivity_stage1_boundary_fraction.csv`
  - `reports/tables/burgers_sensitivity_stage2_band_width.csv`
  - `reports/tables/burgers_tuned_vs_default_runs.csv`
  - `reports/tables/burgers_tuned_vs_default_comparison.csv`

### 关键结果（3-seed 代表性比较）
- `hybrid_default_bf30`: relative_l2 = 1.985067 ± 0.002052
- `hybrid_tuned_bf0`: relative_l2 = 0.999927 ± 0.806831
- `residual_sensitivity`: relative_l2 = 1.002963 ± 0.811211

### 受控结论
1. 未找到“稳定且明显优于 residual”的 Burgers-tuned hybrid 配置。
2. `bf0` 可改善均值但方差极高，稳定性不足；`bf30` 稳定但误差持续偏高。
3. 本任务结论应作为 limitation evidence，而非正向性能宣传。

### 聚合与审计状态
- 已执行 `python3 -m src.aggregate_results --analysis_mode seed_only`。
- `experiments/registry.csv` 已纳入本任务新运行。
- `reports/tables/main_results.csv` 主比较集合未被本任务 `_sN` 运行污染。

## Stage L-3 - Task 3 Helmholtz failure mechanism 可视化
- 时间: 2026-04-03
- 状态: 已完成并验证
- 执行策略: 不做大规模新训练，基于已有 Helmholtz 正式结果提取机制证据。

### 目标
- 将 Helmholtz “无明显分离”的负结果升级为可解释的 limitation evidence。

### 新增资产
- 审计说明：`reports/notes/helmholtz_failure_mechanism.md`
- 图：
  - `reports/figures/helmholtz_sampler_signed_error_comparison.png`
  - `reports/figures/helmholtz_failure_mechanism_visualization.png`
  - `reports/figures/helmholtz_residual_vs_error_mismatch.png`
- 表：
  - `reports/tables/helmholtz_failure_mechanism_stats.csv`

### 关键证据
1. Formal 3-seed 主表显示 Helmholtz 三采样器 `relative_l2` 接近，未出现明显分离。
2. seed42 的 signed error 空间形态在三采样器间结构相近。
3. residual 与 error 的空间关联在 residual/hybrid 上较高，但这并未转化为最终误差分离，提示“采样再分配不足以改变主导误差模式”。

### 受控结论
- Helmholtz 结果应作为 PDE-dependent limitation evidence 保留，而不是被忽略或包装成正向泛化结论。

### 下一步建议
- 本轮三项必须任务已完成；可选 Task 4/5 暂不执行，先转入结果整理与文稿证据链更新。

## Stage L-4 - Task 4 更难 benchmark（convection-dominated）
- 时间: 2026-04-03
- 状态: 已完成并验证
- 目标: 在不引入新方法的前提下，补一个更难案例验证方法边界。

### 设计与边界
- 选择方向: convection-dominated（Burgers 更难设置）
- PDE 仍为 `burgers_1d_steady`，仅调整 `nu: 0.01 -> 0.001`
- Sampler: `uniform/residual/hybrid_rb`
- 预算保持不变: MLP+tanh, epochs=400, lr=1e-3, n_interior=128, n_boundary=32

### 执行
1. 先完成单 seed 预检查（s42）
- `burgers_hardconv_uniform_s42`
- `burgers_hardconv_residual_s42`
- `burgers_hardconv_hybrid_s42`
2. 预检查可运行后，补到 3-seed（s42/s43/s44）
- `burgers_hardconv_uniform_s43/s44`
- `burgers_hardconv_residual_s43/s44`
- `burgers_hardconv_hybrid_s43/s44`

### 产物
- 表:
  - `reports/tables/task4_hardconv_runs.csv`
  - `reports/tables/task4_hardconv_summary.csv`
- 图:
  - `reports/figures/task4_hardconv_relative_l2_bar.png`
  - `reports/figures/task4_hardconv_wallclock_bar.png`
  - `reports/figures/task4_hardconv_convergence_seed42.png`
- 审计说明:
  - `reports/notes/task4_hard_benchmark.md`

### 关键结果（3-seed mean ± std）
- uniform: relative_l2 = 0.710442 ± 0.500079
- residual: relative_l2 = 0.668416 ± 0.571028
- hybrid_rb: relative_l2 = 1.024463 ± 0.834269

### 受控结论
1. 更难 benchmark 显示显著 seed 敏感性。
2. `hybrid_rb` 在该设置下均值与稳定性均不占优。
3. Task 4 结果应作为 limitation evidence，而非方法泛化优势证据。

## Stage L-5 - Task 5 关键结果 seed 扩展（3 -> 5）
- 时间: 2026-04-03
- 状态: 已完成并验证
- 目标: 提升 Poisson 主结果统计稳健性。

### 执行范围
- 仅扩展 Poisson 主比较集合，不扩其他 PDE。
- 新增 seed: 45, 46；保留原 42,43,44。

### 新增运行目录
- `poisson_uniform_smoke_seed45`
- `poisson_uniform_smoke_seed46`
- `poisson_residual_smoke_seed45`
- `poisson_residual_smoke_seed46`
- `poisson_hybrid_smoke_seed45`
- `poisson_hybrid_smoke_seed46`

### 聚合与资产
- 已执行 `python3 -m src.aggregate_results --analysis_mode seed_only`
- `reports/tables/main_results.csv` 中 Poisson 三行均更新为 `n_runs=5`
- 新增:
  - `reports/tables/task5_poisson_seed_extension_comparison.csv`
  - `reports/figures/task5_poisson_seed_extension_relative_l2.png`
  - `reports/figures/task5_poisson_seed_extension_wallclock.png`
  - `reports/notes/task5_seed_extension.md`

### 关键结果（Poisson, 5-seed）
- uniform: relative_l2_mean=0.008381, std=0.006878
- residual: relative_l2_mean=0.004004, std=0.002719
- hybrid_rb: relative_l2_mean=0.007256, std=0.006177

### 受控结论
1. Poisson 的主排序在 5-seed 下维持为 residual < hybrid_rb < uniform（按 relative_l2 mean）。
2. 方差估计相较 3-seed 更充分，提升了主结果稳健性表述基础。

### 下一步
- 停止新增实验，转入“文稿证据链对齐”。

## Stage L-6 - Task4/Task5 后文稿对齐
- 时间: 2026-04-03
- 状态: 已完成（内容对齐已完成，编译受环境依赖限制）
- 目标: 将论文实验/结果口径对齐到 Task4/Task5 后的真实证据链。

### 已完成
1. 更新文件：
- `paper/sections/03_experiments.tex`
- `paper/sections/04_results.tex`
2. 对齐动作：
- Poisson 主结果口径从 3-seed 更新为 5-seed。
- Results 表格与正文数值对齐 `reports/tables/main_results.csv`。
- 明确区分 main / auxiliary formal / limitation evidence。
- Poisson 图注从 3-seed aggregate 更新为 5-seed aggregate。
3. 新增核验记录：
- `reports/notes/task45_alignment_check.md`

### 编译检查
- 已执行：`cd paper && latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex`
- 结果：失败（`elsarticle.cls not found`）。
- 判定：环境依赖缺失，不属于本次对齐内容错误。

### 下一步
- 如需在本机完成 LaTeX 编译，需补齐 `elsarticle` 模板依赖；否则可在具备该模板的环境进行最终编译。
