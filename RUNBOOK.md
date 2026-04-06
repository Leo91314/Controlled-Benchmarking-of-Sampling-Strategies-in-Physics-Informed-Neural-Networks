# RUNBOOK

## Stage A: 远程连接与环境探测（已验证）

### 1) 连接策略
1. 先尝试非交互式 key 登录（不保存密码）:
```bash
ssh -o BatchMode=yes -o ConnectTimeout=8 user@<remote-host> 'echo __SSH_KEY_OK__'
```
2. 若失败，改用交互式登录:
```bash
ssh user@<remote-host>
```
3. 在交互提示中输入密码（不写入脚本、文件或环境变量）。

### 2) 环境探测命令
```bash
set -o pipefail
{
  date -Is
  whoami; hostname; pwd; echo "HOME=$HOME"
  cat /etc/os-release
  uname -a
  uptime
  nvidia-smi
  command -v nvcc && nvcc --version || echo 'nvcc not found'
  python --version
  python3 --version
  pip --version
  conda --version
  conda info --envs
  docker --version
  docker info --format '{{.ServerVersion}}'
  git --version
  df -h
} 2>&1 | sed 's/\r$//'
```

### 3) 本机当前探测结论
- 远程系统: Ubuntu 24.04.4 LTS
- GPU: RTX 4090 D，驱动 580.126.09，CUDA Runtime 13.0
- Python: 3.13.5（base conda）
- Conda: 可用（25.7.0）
- Docker: 可用（28.2.2）
- Git: 可用（2.43.0）
- 磁盘: `/` 仅剩 16G；`/data` 可用约 14T

### 4) 推荐后续执行路径
1. 工作目录使用 `/data/pinn_camwa_sakana`。
2. Stage C 在 `/data` 上创建 Python 3.11 conda 环境，避免继续消耗 `/`。
3. PyTorch 优先采用官方 wheel/conda 二进制包，先保证训练链路跑通。
4. `nvcc` 非阻塞项；仅在需要编译 CUDA 扩展时再安装 toolkit。

### 5) 快速健康检查（后续可复用）
```bash
nvidia-smi && python -c "import sys; print(sys.version)"
```

## Stage C: 环境与依赖配置（已验证）

### 0) 执行边界
- 仅执行环境与依赖配置，不实现 PDE/模型/训练逻辑。

### 1) 推荐主路径（conda）
- 环境前缀: `/data/pinn_camwa_sakana/.conda/envs/pinn311`
- 创建/更新命令:
```bash
cd /data/pinn_camwa_sakana
./environment/setup_remote.sh
```

### 2) 幂等性
- `setup_remote.sh` 行为:
  - 若环境不存在：`conda env create --prefix ... --file environment/environment.yml`
  - 若环境已存在：`conda env update --prefix ... --file environment/environment.yml --prune`
- 已验证可重复执行，第二次运行走 update 路径且通过导入测试。

### 3) 手动验证命令（实测通过）
```bash
cd /data/pinn_camwa_sakana
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate /data/pinn_camwa_sakana/.conda/envs/pinn311
python --version
pip --version
python -c "import torch; print(torch.__version__)"
python -c "import numpy, scipy, matplotlib, pandas, yaml, sklearn, tqdm; print('IMPORT_OK')"
python -c "import torch; print(torch.cuda.is_available())"
conda deactivate
```

### 4) Docker 保底路径
- 文件: `environment/Dockerfile`
- 用途: 当 conda 路径不可用时作为后备环境方案（本阶段未执行 build）。

### 5) 本阶段安装选择依据
1. 服务器已有 conda，且支持稳定创建项目前缀环境。
2. Python 3.11 对科学计算与 PyTorch 2.4 路线兼容性更稳健。
3. 选择 `pytorch 2.4 + pytorch-cuda 12.1`，属于常见稳定组合，且 `torch.cuda.is_available()` 实测为 `True`。

## Stage D-min: Poisson + Uniform 最小训练闭环（已验证）

### 0) 边界
- 本节仅覆盖最小闭环：Poisson + uniform + train/eval/plot。
- 不包含 Burgers/Helmholtz 与 residual/hybrid_rb。

### 1) 激活环境
```bash
cd /data/pinn_camwa_sakana
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate /data/pinn_camwa_sakana/.conda/envs/pinn311
```

### 2) 训练
```bash
python -m src.train --config configs/poisson.yaml --run_name poisson_uniform_smoke
```

### 3) 评估
```bash
python -m src.eval --config configs/poisson.yaml --run_dir experiments/runs/poisson_uniform_smoke
```

### 4) 作图
```bash
python -m src.plot --config configs/poisson.yaml --run_dir experiments/runs/poisson_uniform_smoke
```

### 5) 结果核验
```bash
RUN_DIR=experiments/runs/poisson_uniform_smoke
ls -l "$RUN_DIR/metrics.json" "$RUN_DIR/config_snapshot.yaml" "$RUN_DIR/train_log.csv"
ls -l "$RUN_DIR/figures/loss_curve.png" "$RUN_DIR/figures/solution_error.png"
cat "$RUN_DIR/metrics.json"
```

### 6) 模型与 PDE 简化说明
1. PDE 采用 1D 标准 Poisson：`u'' + pi^2 sin(pi x) = 0`，边界 `u(0)=u(1)=0`。
2. 解析解为 `u(x)=sin(pi x)`，便于稳定验证相对误差。
3. 模型采用 tanh MLP，参数规模适中，优先保证可运行与可复现实验产物。

## Stage D-poisson-sampler-extension: residual/hybrid 补做（已验证）

### 1) 运行 residual
```bash
cd /data/pinn_camwa_sakana
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate /data/pinn_camwa_sakana/.conda/envs/pinn311
python -m src.train --config configs/ablation_residual.yaml
python -m src.eval --config configs/ablation_residual.yaml --run_dir experiments/runs/poisson_residual_smoke
python -m src.plot --config configs/ablation_residual.yaml --run_dir experiments/runs/poisson_residual_smoke
```

### 2) 运行 hybrid_rb
```bash
python -m src.train --config configs/ablation_hybrid.yaml
python -m src.eval --config configs/ablation_hybrid.yaml --run_dir experiments/runs/poisson_hybrid_smoke
python -m src.plot --config configs/ablation_hybrid.yaml --run_dir experiments/runs/poisson_hybrid_smoke
```

### 3) 核验命令
```bash
for d in experiments/runs/poisson_residual_smoke experiments/runs/poisson_hybrid_smoke; do
  ls -l "$d/metrics.json" "$d/config_snapshot.yaml" "$d/train_log.csv"
  ls -l "$d/figures"
  cat "$d/metrics.json"
done
```

### 4) 采样器最小实现说明
1. residual: 从均匀候选点中按 PDE 残差幅值做加权采样，并混入少量均匀点防止退化。
2. hybrid_rb: 在 residual 样本基础上额外加入靠近两端边界的 band 采样点（boundary-aware）。

## Stage K: 全链路修复与扩展运行（已验证）

### 1) 一键 sanity
```bash
cd /data/pinn_camwa_sakana
bash scripts/sanity_check.sh
```

### 2) Poisson 三采样单 seed批处理
```bash
bash scripts/run_batch.sh 42
```

### 3) Poisson 多 seed
```bash
bash scripts/run_multiseed.sh configs/ablation_uniform.yaml "42 43 44" poisson_uniform_smoke
bash scripts/run_multiseed.sh configs/ablation_residual.yaml "42 43 44" poisson_residual_smoke
bash scripts/run_multiseed.sh configs/ablation_hybrid.yaml "42 43 44" poisson_hybrid_smoke
```

### 4) 多 PDE uniform smoke
```bash
python -m src.train --config configs/burgers.yaml
python -m src.eval --config configs/burgers.yaml --run_dir experiments/runs/burgers_uniform_smoke
python -m src.plot --config configs/burgers.yaml --run_dir experiments/runs/burgers_uniform_smoke

python -m src.train --config configs/helmholtz.yaml
python -m src.eval --config configs/helmholtz.yaml --run_dir experiments/runs/helmholtz_uniform_smoke
python -m src.plot --config configs/helmholtz.yaml --run_dir experiments/runs/helmholtz_uniform_smoke
```

### 5) 汇总与论文资产
```bash
python -m src.aggregate_results                    # 默认 analysis_mode=seed_only
python -m src.aggregate_results --analysis_mode all
bash scripts/make_paper_assets.sh
```

### 6) 核验关键产物
```bash
ls -l experiments/registry.csv
ls -l reports/tables/main_results.csv reports/tables/ablation_results.csv reports/tables/wall_clock_cost.csv
ls -l reports/figures/poisson_relative_l2_bar.png reports/figures/poisson_wall_clock_bar.png reports/figures/poisson_convergence_curves.png
```

## Rebaseline Snapshot (2026-04-01)

### 1) 当前仓库可运行能力总览
1. 环境: 项目内 Python 3.11 (`.conda/envs/pinn311`) 可运行 PINN 链路。
2. 训练链: `src.train` 支持 1D Poisson/Burgers/Helmholtz（当前以 smoke 级验证为主）。
3. 采样: uniform/residual/hybrid_rb 可按配置切换（Poisson 已形成可比样例）。
4. 汇总链: `src.aggregate_results` 可更新 registry、tables、figures。

### 2) 已验证命令清单（历史实测）
```bash
bash scripts/sanity_check.sh
bash scripts/run_batch.sh 42
bash scripts/run_multiseed.sh configs/ablation_uniform.yaml "42 43 44" poisson_uniform_smoke
bash scripts/run_multiseed.sh configs/ablation_residual.yaml "42 43 44" poisson_residual_smoke
bash scripts/run_multiseed.sh configs/ablation_hybrid.yaml "42 43 44" poisson_hybrid_smoke
python -m src.train --config configs/burgers.yaml
python -m src.eval --config configs/burgers.yaml --run_dir experiments/runs/burgers_uniform_smoke
python -m src.plot --config configs/burgers.yaml --run_dir experiments/runs/burgers_uniform_smoke
python -m src.train --config configs/helmholtz.yaml
python -m src.eval --config configs/helmholtz.yaml --run_dir experiments/runs/helmholtz_uniform_smoke
python -m src.plot --config configs/helmholtz.yaml --run_dir experiments/runs/helmholtz_uniform_smoke
python -m src.aggregate_results
bash scripts/make_paper_assets.sh
```

### 3) 结果分层说明
1. smoke 级: `poisson_uniform_sanity`、`burgers_uniform_smoke`、`helmholtz_uniform_smoke`。
2. 相对可比（当前仅 Poisson）: `poisson_{uniform,residual,hybrid_rb}_smoke_seed42/43/44`。
3. 文稿规则: 所有自动生成叙述保持 draft，不可提前写确定性结论。

## Stage M: Tier 1 Burgers formal auxiliary comparison (completed)

### 1) Burgers 3x3 run commands
```bash
cd /data/pinn_camwa_sakana
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate /data/pinn_camwa_sakana/.conda/envs/pinn311

bash scripts/run_multiseed.sh configs/burgers_ablation_uniform.yaml "42 43 44" burgers_uniform_main
bash scripts/run_multiseed.sh configs/burgers_ablation_residual.yaml "42 43 44" burgers_residual_main
bash scripts/run_multiseed.sh configs/burgers_ablation_hybrid.yaml "42 43 44" burgers_hybrid_main
```

### 2) Tier 1 mandatory checks
```bash
cd /data/pinn_camwa_sakana
for d in burgers_uniform_main_seed42 burgers_uniform_main_seed43 burgers_uniform_main_seed44 \
         burgers_residual_main_seed42 burgers_residual_main_seed43 burgers_residual_main_seed44 \
         burgers_hybrid_main_seed42 burgers_hybrid_main_seed43 burgers_hybrid_main_seed44; do
  test -f experiments/runs/$d/metrics.json || echo "MISSING metrics: $d"
  test -f experiments/runs/$d/config_snapshot.yaml || echo "MISSING cfg: $d"
  test -f experiments/runs/$d/train_log.csv || echo "MISSING train_log: $d"
  [ -d experiments/runs/$d/figures ] && [ "$(ls -A experiments/runs/$d/figures)" ] || echo "MISSING figures: $d"
done
```

### 3) Re-aggregate and verify
```bash
python -m src.aggregate_results --analysis_mode seed_only
ls -1 reports/figures | grep -E '^(poisson|burgers)_'
python - <<'PY'
import pandas as pd
m = pd.read_csv('reports/tables/main_results.csv')
print(m[m['pde'].isin(['poisson_1d','burgers_1d_steady'])].sort_values(['pde','sampler']).to_string(index=False))
PY
```

### 4) Notes
1. Burgers formal comparison is accepted as auxiliary formal evidence, not replacing Poisson main baseline.
2. If extending to Helmholtz, follow Tier 2 gate: single-seed precheck first, then decide whether to run 3 seeds.

## Stage N: Helmholtz Tier 2 extension (completed)

### 1) Single-seed gate precheck
```bash
cd /data/pinn_camwa_sakana
bash scripts/run_single.sh configs/helmholtz_ablation_uniform.yaml helmholtz_uniform_precheck_s42 42
bash scripts/run_single.sh configs/helmholtz_ablation_residual.yaml helmholtz_residual_precheck_s42 42
bash scripts/run_single.sh configs/helmholtz_ablation_hybrid.yaml helmholtz_hybrid_precheck_s42 42
```

### 2) Formal 3-seed runs
```bash
bash scripts/run_multiseed.sh configs/helmholtz_ablation_uniform.yaml "42 43 44" helmholtz_uniform_main
bash scripts/run_multiseed.sh configs/helmholtz_ablation_residual.yaml "42 43 44" helmholtz_residual_main
bash scripts/run_multiseed.sh configs/helmholtz_ablation_hybrid.yaml "42 43 44" helmholtz_hybrid_main
```

### 3) Integrity checks
```bash
for d in helmholtz_uniform_main_seed42 helmholtz_uniform_main_seed43 helmholtz_uniform_main_seed44 \
         helmholtz_residual_main_seed42 helmholtz_residual_main_seed43 helmholtz_residual_main_seed44 \
         helmholtz_hybrid_main_seed42 helmholtz_hybrid_main_seed43 helmholtz_hybrid_main_seed44; do
  test -f experiments/runs/$d/metrics.json
  test -f experiments/runs/$d/config_snapshot.yaml
  test -f experiments/runs/$d/train_log.csv
  [ -d experiments/runs/$d/figures ] && [ "$(ls -A experiments/runs/$d/figures)" ]
done
```

### 4) Seed-only aggregation hygiene
- Precheck directories should not end with `_seedN`.
- If needed, rename precheck dirs and re-aggregate:
```bash
python -m src.aggregate_results --analysis_mode seed_only
```

## Stage O: Tier 3 small enhancements (completed)

### 1) Failure case packaging (no retraining)
```bash
mkdir -p reports/failure_cases
cp experiments/runs/burgers_hybrid_main_seed42/figures/solution_error.png reports/failure_cases/burgers_hybrid_main_seed42_solution_error.png
cp experiments/runs/burgers_hybrid_main_seed42/figures/loss_curve.png reports/failure_cases/burgers_hybrid_main_seed42_loss_curve.png
```

### 2) Wall-clock stability summary
```bash
python - <<'PY'
import pandas as pd
reg = pd.read_csv('experiments/registry.csv')
seed = reg[(reg['status']=='completed') & (reg['exp_id'].astype(str).str.contains(r'_seed\\d+$', regex=True, na=False))].copy()
rows=[]
for (pde,sampler),g in seed.groupby(['pde','sampler']):
    wc = pd.to_numeric(g['wall_clock_sec'], errors='coerce').dropna()
    mean=float(wc.mean()) if len(wc)>0 else float('nan')
    std=float(wc.std(ddof=0)) if len(wc)>0 else float('nan')
    cv=(std/mean) if mean>0 else float('nan')
    rows.append({'pde':pde,'sampler':sampler,'n_runs':len(g),'wall_clock_mean_sec':mean,'wall_clock_std_sec':std,'wall_clock_cv':cv})
pd.DataFrame(rows).sort_values(['pde','sampler']).to_csv('reports/tables/wall_clock_stability_summary.csv', index=False)
PY
```

## Task 1: Hybrid 组件消融（2026-04-03）

### 1) 配置文件
目录：`configs/targeted_ablation/`
- `poisson_hybrid_ablation_bf0.yaml`
- `poisson_hybrid_ablation_bf10.yaml`
- `poisson_hybrid_ablation_bf30.yaml`
- `poisson_hybrid_ablation_bf50.yaml`
- `burgers_hybrid_ablation_bf0.yaml`
- `burgers_hybrid_ablation_bf30.yaml`
- `burgers_hybrid_ablation_bf50.yaml`

### 2) 运行命令模板
```bash
python3 -m src.train --config <config_yaml> --run_name <run_name> --seed 42 --device cpu
python3 -m src.eval --config <config_yaml> --run_dir experiments/runs/<run_name> --device cpu
python3 -m src.plot --config <config_yaml> --run_dir experiments/runs/<run_name> --device cpu
```

### 3) 本轮运行名（已完成）
- `poisson_hybrid_ablation_bf0_s42`
- `poisson_hybrid_ablation_bf10_s42`
- `poisson_hybrid_ablation_bf30_s42`
- `poisson_hybrid_ablation_bf50_s42`
- `burgers_hybrid_ablation_bf0_s42`
- `burgers_hybrid_ablation_bf30_s42`
- `burgers_hybrid_ablation_bf50_s42`

### 4) 汇总与核验
```bash
python3 -m src.aggregate_results --analysis_mode seed_only
```
核验点：
- `experiments/registry.csv` 包含 `*_hybrid_ablation_*_s42` 行。
- `reports/tables/main_results.csv` 保持主结果不变（不应包含 ablation 混入）。
- `reports/tables/hybrid_component_ablation_summary.csv` 存在。
- `reports/figures/hybrid_ablation_poisson.png`、`reports/figures/hybrid_ablation_burgers.png` 存在。

### 5) 审计文档
- `reports/notes/hybrid_component_ablation.md`

## Task 2: Burgers sensitivity staged search (2026-04-03)

### 1) Stage-1 boundary_fraction sweep (single-seed)
```bash
python3 -m src.train --config configs/targeted_ablation/burgers_hybrid_ablation_bf0.yaml --run_name burgers_hybrid_ablation_bf0_s42 --seed 42 --device cpu
python3 -m src.eval --config configs/targeted_ablation/burgers_hybrid_ablation_bf0.yaml --run_dir experiments/runs/burgers_hybrid_ablation_bf0_s42 --device cpu
python3 -m src.plot --config configs/targeted_ablation/burgers_hybrid_ablation_bf0.yaml --run_dir experiments/runs/burgers_hybrid_ablation_bf0_s42 --device cpu

python3 -m src.train --config configs/targeted_ablation/burgers_hybrid_ablation_bf30.yaml --run_name burgers_hybrid_ablation_bf30_s42 --seed 42 --device cpu
python3 -m src.eval --config configs/targeted_ablation/burgers_hybrid_ablation_bf30.yaml --run_dir experiments/runs/burgers_hybrid_ablation_bf30_s42 --device cpu
python3 -m src.plot --config configs/targeted_ablation/burgers_hybrid_ablation_bf30.yaml --run_dir experiments/runs/burgers_hybrid_ablation_bf30_s42 --device cpu

python3 -m src.train --config configs/targeted_ablation/burgers_hybrid_ablation_bf50.yaml --run_name burgers_hybrid_ablation_bf50_s42 --seed 42 --device cpu
python3 -m src.eval --config configs/targeted_ablation/burgers_hybrid_ablation_bf50.yaml --run_dir experiments/runs/burgers_hybrid_ablation_bf50_s42 --device cpu
python3 -m src.plot --config configs/targeted_ablation/burgers_hybrid_ablation_bf50.yaml --run_dir experiments/runs/burgers_hybrid_ablation_bf50_s42 --device cpu
```

### 2) Stage-2 band_width_fraction sweep (single-seed)
```bash
python3 -m src.train --config configs/targeted_ablation/burgers_hybrid_sensitivity_bw005.yaml --run_name burgers_hybrid_sensitivity_bw005_s42 --seed 42 --device cpu
python3 -m src.eval --config configs/targeted_ablation/burgers_hybrid_sensitivity_bw005.yaml --run_dir experiments/runs/burgers_hybrid_sensitivity_bw005_s42 --device cpu
python3 -m src.plot --config configs/targeted_ablation/burgers_hybrid_sensitivity_bw005.yaml --run_dir experiments/runs/burgers_hybrid_sensitivity_bw005_s42 --device cpu

python3 -m src.train --config configs/targeted_ablation/burgers_hybrid_sensitivity_bw020.yaml --run_name burgers_hybrid_sensitivity_bw020_s42 --seed 42 --device cpu
python3 -m src.eval --config configs/targeted_ablation/burgers_hybrid_sensitivity_bw020.yaml --run_dir experiments/runs/burgers_hybrid_sensitivity_bw020_s42 --device cpu
python3 -m src.plot --config configs/targeted_ablation/burgers_hybrid_sensitivity_bw020.yaml --run_dir experiments/runs/burgers_hybrid_sensitivity_bw020_s42 --device cpu
```

### 3) Representative 3-seed follow-up
```bash
# residual_sensitivity
python3 -m src.train --config configs/targeted_ablation/burgers_residual_sensitivity.yaml --run_name burgers_residual_sensitivity_s43 --seed 43 --device cpu
python3 -m src.eval --config configs/targeted_ablation/burgers_residual_sensitivity.yaml --run_dir experiments/runs/burgers_residual_sensitivity_s43 --device cpu
python3 -m src.plot --config configs/targeted_ablation/burgers_residual_sensitivity.yaml --run_dir experiments/runs/burgers_residual_sensitivity_s43 --device cpu

python3 -m src.train --config configs/targeted_ablation/burgers_residual_sensitivity.yaml --run_name burgers_residual_sensitivity_s44 --seed 44 --device cpu
python3 -m src.eval --config configs/targeted_ablation/burgers_residual_sensitivity.yaml --run_dir experiments/runs/burgers_residual_sensitivity_s44 --device cpu
python3 -m src.plot --config configs/targeted_ablation/burgers_residual_sensitivity.yaml --run_dir experiments/runs/burgers_residual_sensitivity_s44 --device cpu

# hybrid bf0
python3 -m src.train --config configs/targeted_ablation/burgers_hybrid_ablation_bf0.yaml --run_name burgers_hybrid_ablation_bf0_s43 --seed 43 --device cpu
python3 -m src.eval --config configs/targeted_ablation/burgers_hybrid_ablation_bf0.yaml --run_dir experiments/runs/burgers_hybrid_ablation_bf0_s43 --device cpu
python3 -m src.plot --config configs/targeted_ablation/burgers_hybrid_ablation_bf0.yaml --run_dir experiments/runs/burgers_hybrid_ablation_bf0_s43 --device cpu

python3 -m src.train --config configs/targeted_ablation/burgers_hybrid_ablation_bf0.yaml --run_name burgers_hybrid_ablation_bf0_s44 --seed 44 --device cpu
python3 -m src.eval --config configs/targeted_ablation/burgers_hybrid_ablation_bf0.yaml --run_dir experiments/runs/burgers_hybrid_ablation_bf0_s44 --device cpu
python3 -m src.plot --config configs/targeted_ablation/burgers_hybrid_ablation_bf0.yaml --run_dir experiments/runs/burgers_hybrid_ablation_bf0_s44 --device cpu

# hybrid bf30
python3 -m src.train --config configs/targeted_ablation/burgers_hybrid_ablation_bf30.yaml --run_name burgers_hybrid_ablation_bf30_s43 --seed 43 --device cpu
python3 -m src.eval --config configs/targeted_ablation/burgers_hybrid_ablation_bf30.yaml --run_dir experiments/runs/burgers_hybrid_ablation_bf30_s43 --device cpu
python3 -m src.plot --config configs/targeted_ablation/burgers_hybrid_ablation_bf30.yaml --run_dir experiments/runs/burgers_hybrid_ablation_bf30_s43 --device cpu

python3 -m src.train --config configs/targeted_ablation/burgers_hybrid_ablation_bf30.yaml --run_name burgers_hybrid_ablation_bf30_s44 --seed 44 --device cpu
python3 -m src.eval --config configs/targeted_ablation/burgers_hybrid_ablation_bf30.yaml --run_dir experiments/runs/burgers_hybrid_ablation_bf30_s44 --device cpu
python3 -m src.plot --config configs/targeted_ablation/burgers_hybrid_ablation_bf30.yaml --run_dir experiments/runs/burgers_hybrid_ablation_bf30_s44 --device cpu
```

### 4) Re-aggregate and verify
```bash
python3 -m src.aggregate_results --analysis_mode seed_only
```
- Task-2 notes: `reports/notes/burgers_sensitivity_study.md`
- Task-2 tables: `reports/tables/burgers_sensitivity_*.csv`, `reports/tables/burgers_tuned_vs_default_*.csv`

## Task 3: Helmholtz failure mechanism (2026-04-03)

### 1) Mechanism figure/stat extraction (no new large training)
```bash
python3 - <<'PY'
# Use formal Helmholtz seed42 runs to generate:
# - reports/figures/helmholtz_sampler_signed_error_comparison.png
# - reports/figures/helmholtz_failure_mechanism_visualization.png
# - reports/figures/helmholtz_residual_vs_error_mismatch.png
# - reports/tables/helmholtz_failure_mechanism_stats.csv
# (see PROJECT_STATUS Stage L-3 for exact generated assets)
PY
```

### 2) Expected outputs
- `reports/notes/helmholtz_failure_mechanism.md`
- `reports/figures/helmholtz_sampler_signed_error_comparison.png`
- `reports/figures/helmholtz_failure_mechanism_visualization.png`
- `reports/figures/helmholtz_residual_vs_error_mismatch.png`
- `reports/tables/helmholtz_failure_mechanism_stats.csv`

### 3) Interpretation guardrail
- Helmholtz evidence is limitation-oriented; do not rewrite as universal positive generalization.

## Task 4: Hard benchmark extension (completed, 2026-04-03)

### 1) Create configs (convection-dominated Burgers)
- `configs/targeted_extension/burgers_hardconv_uniform.yaml`
- `configs/targeted_extension/burgers_hardconv_residual.yaml`
- `configs/targeted_extension/burgers_hardconv_hybrid.yaml`

Key change:
- `pde.nu: 0.001` (baseline was 0.01)

### 2) Single-seed precheck
```bash
python3 -m src.train --config configs/targeted_extension/burgers_hardconv_uniform.yaml --run_name burgers_hardconv_uniform_s42 --seed 42 --device cpu
python3 -m src.eval  --config configs/targeted_extension/burgers_hardconv_uniform.yaml --run_dir experiments/runs/burgers_hardconv_uniform_s42 --device cpu
python3 -m src.plot  --config configs/targeted_extension/burgers_hardconv_uniform.yaml --run_dir experiments/runs/burgers_hardconv_uniform_s42 --device cpu

python3 -m src.train --config configs/targeted_extension/burgers_hardconv_residual.yaml --run_name burgers_hardconv_residual_s42 --seed 42 --device cpu
python3 -m src.eval  --config configs/targeted_extension/burgers_hardconv_residual.yaml --run_dir experiments/runs/burgers_hardconv_residual_s42 --device cpu
python3 -m src.plot  --config configs/targeted_extension/burgers_hardconv_residual.yaml --run_dir experiments/runs/burgers_hardconv_residual_s42 --device cpu

python3 -m src.train --config configs/targeted_extension/burgers_hardconv_hybrid.yaml --run_name burgers_hardconv_hybrid_s42 --seed 42 --device cpu
python3 -m src.eval  --config configs/targeted_extension/burgers_hardconv_hybrid.yaml --run_dir experiments/runs/burgers_hardconv_hybrid_s42 --device cpu
python3 -m src.plot  --config configs/targeted_extension/burgers_hardconv_hybrid.yaml --run_dir experiments/runs/burgers_hardconv_hybrid_s42 --device cpu
```

### 3) Upgrade to 3-seed (s43/s44)
```bash
# Repeat uniform/residual/hybrid runs with run_name suffix _s43 and _s44, seed=43/44.
```

### 4) Summarize hard benchmark
- `reports/tables/task4_hardconv_runs.csv`
- `reports/tables/task4_hardconv_summary.csv`
- `reports/figures/task4_hardconv_relative_l2_bar.png`
- `reports/figures/task4_hardconv_wallclock_bar.png`
- `reports/figures/task4_hardconv_convergence_seed42.png`
- `reports/notes/task4_hard_benchmark.md`

## Task 5: Poisson seed extension 3->5 (completed, 2026-04-03)

### 1) Add new seeds
```bash
python3 -m src.train --config configs/ablation_uniform.yaml  --run_name poisson_uniform_smoke_seed45 --seed 45 --device cpu
python3 -m src.eval  --config configs/ablation_uniform.yaml  --run_dir experiments/runs/poisson_uniform_smoke_seed45 --device cpu
python3 -m src.plot  --config configs/ablation_uniform.yaml  --run_dir experiments/runs/poisson_uniform_smoke_seed45 --device cpu

python3 -m src.train --config configs/ablation_residual.yaml --run_name poisson_residual_smoke_seed45 --seed 45 --device cpu
python3 -m src.eval  --config configs/ablation_residual.yaml --run_dir experiments/runs/poisson_residual_smoke_seed45 --device cpu
python3 -m src.plot  --config configs/ablation_residual.yaml --run_dir experiments/runs/poisson_residual_smoke_seed45 --device cpu

python3 -m src.train --config configs/ablation_hybrid.yaml   --run_name poisson_hybrid_smoke_seed45 --seed 45 --device cpu
python3 -m src.eval  --config configs/ablation_hybrid.yaml   --run_dir experiments/runs/poisson_hybrid_smoke_seed45 --device cpu
python3 -m src.plot  --config configs/ablation_hybrid.yaml   --run_dir experiments/runs/poisson_hybrid_smoke_seed45 --device cpu

# Repeat the same for seed=46 and run_name suffix _seed46
```

### 2) Re-aggregate
```bash
python3 -m src.aggregate_results --analysis_mode seed_only
```

### 3) Expected updates
- `reports/tables/main_results.csv` Poisson rows -> `n_runs=5`
- `reports/tables/task5_poisson_seed_extension_comparison.csv`
- `reports/figures/task5_poisson_seed_extension_relative_l2.png`
- `reports/figures/task5_poisson_seed_extension_wallclock.png`
- `reports/notes/task5_seed_extension.md`
