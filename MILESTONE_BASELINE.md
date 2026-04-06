# MILESTONE_BASELINE

## 版本标识
- Date: 2026-04-01
- Mode: Freeze & Rebaseline
- Scope: 接受当前真实产物，不回滚；从此恢复受控推进

## 当前已验证能力
1. 环境可用：项目内 Python 3.11 环境可导入并运行 PINN 所需依赖。
2. Poisson 链路可用：uniform/residual/hybrid_rb 已有真实 train/eval/plot 产物。
3. 汇总链路可用：`experiments/registry.csv`、`reports/tables/*.csv`、`reports/figures/*.png` 可生成。
4. 多 PDE 基础可用：`burgers_uniform_smoke` 与 `helmholtz_uniform_smoke` 已完成并产生产物。
5. 文稿资产可用：`paper/`、`submission/`、`sakana/templates/pinn_camwa/` 已具备 draft 结构。

## 当前尚未完成的研究项
1. Burgers/Helmholtz 的 residual/hybrid_rb 采样对齐实验。
2. Burgers/Helmholtz 的多 seed 统计与稳定性评估。
3. failure cases 的系统化记录与对应解释。
4. 投稿前的 LaTeX 编译校验与结果叙述一致性检查。

## 后续不允许的越界行为
1. 未经 `DECISIONS.md` 记录，不得新增实验范围或改主协议。
2. 未到对应阶段，不得提前执行大规模多 seed 或跨 PDE 批量扩展。
3. 不得把 smoke 结果当作最终结论写入论文主文。
4. 不得在主线引入新模型路线（如 operator learning / FNO / Transformer）。
5. 不得修改核心指标定义与 baseline 公平预算而不留审计记录。

## 新基线定义
- 以当前仓库状态、当前 registry、当前 reports 资产作为后续阶段起点。
- 下一阶段仅做“最小必要补齐”，不再重复已验证链路。
