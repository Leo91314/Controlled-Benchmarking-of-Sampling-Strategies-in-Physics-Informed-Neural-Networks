# DECISIONS

## D-0001: 研究边界锁定
- Date: 2026-03-31
- Status: Accepted
- Decision:
  - PDE 仅限 Poisson / Burgers / Helmholtz。
  - 模型仅使用标准 MLP PINN。
  - 采样策略仅比较 uniform / residual / hybrid_rb。
  - 指标固定为 relative L2 error, boundary error, residual MSE, wall-clock time, epochs-to-threshold。
- Rationale:
  - 与 CAMWA 风格数值方法论文目标对齐，避免研究范围漂移。
  - 保证公平对比、可审计和可复现。
- Consequences:
  - 禁止引入 DeepONet/FNO/Transformer/operator learning 等新路线。
  - 若需改核心协议，必须先在本文件新增决策再执行。

## D-0002: 工程路径优先级
- Date: 2026-03-31
- Status: Accepted
- Decision:
  - 先完成最小可运行闭环，再扩展多 PDE/多 seed。
  - 优先保证环境可运行与日志完备，不追求过早复杂化。
- Rationale:
  - 降低集成失败风险，确保阶段验收可重复。

## D-0003: Stage C 采用 conda 前缀环境（项目内）
- Date: 2026-03-31
- Status: Accepted
- Decision:
  - 主方案使用 conda，并固定环境前缀为 `/data/pinn_camwa_sakana/.conda/envs/pinn311`。
  - 不修改系统级 Python 3.13，不在 `/home` 扩展新项目环境。
- Rationale:
  - `/data` 空间充足且与项目目录一致，便于审计与迁移。
  - 项目内前缀环境可降低系统污染风险。

## D-0004: PyTorch 选择与 CUDA 兼容策略
- Date: 2026-03-31
- Status: Accepted
- Decision:
  - 采用 `pytorch 2.4.* + pytorch-cuda=12.1`。
  - 科学计算依赖采用稳定常见版本区间（numpy/scipy/matplotlib/pandas/pyyaml/tqdm/scikit-learn）。
- Rationale:
  - 服务器实测 `torch.cuda.is_available() == True`，可用性已验证。
  - 较保守版本约束有助于减少后续训练链条的不可预期漂移。
- Notes:
  - conda 求解可能在补丁版本内浮动（例如 pandas 2.2.3、tqdm 4.66.6），属于区间内正常现象。

## D-0005: Stage D 最小闭环范围锁定
- Date: 2026-03-31
- Status: Accepted
- Decision:
  - 本轮仅实现 Poisson + uniform 的最小闭环。
  - 不实现 Burgers/Helmholtz，不实现 residual/hybrid_rb，不进入 E 及之后。
- Rationale:
  - 符合“先最小可运行闭环，再扩展”的工程原则。
  - 降低本轮失败面，优先产出可审计真实运行结果。

## D-0006: Poisson smoke 问题定义与网络简化
- Date: 2026-03-31
- Status: Accepted
- Decision:
  - 采用 1D Poisson 标准可解析问题：`u'' + pi^2 sin(pi x)=0`, `x∈[0,1]`, `u(0)=u(1)=0`。
  - 采用 tanh MLP（宽度 64、深度 3）作为 PINN 主干，训练轮数设置为 smoke 级（400 epochs）。
- Rationale:
  - 解析解明确，便于验证训练/评估/作图链条真值一致性。
  - 结构简单，适合最小闭环快速稳定落地。

## D-0007: Poisson 采样扩展实现策略（residual + hybrid_rb）
- Date: 2026-03-31
- Status: Accepted
- Decision:
  - residual 采用“候选点残差加权抽样 + 少量 uniform 混合”的最小可运行方案。
  - hybrid_rb 采用“residual 抽样 + 边界带（boundary band）加样”方案。
- Rationale:
  - 满足真实可运行与最小实现复杂度的平衡。
  - 能清晰体现 residual 与 boundary-aware 的差异机制。

## D-0008: 本轮不重跑 uniform 基线
- Date: 2026-03-31
- Status: Accepted
- Decision:
  - 不重跑 `poisson_uniform_smoke`。
- Rationale:
  - uniform 协议未改（仍为均匀 interior + 边界点 + 相同损失定义），本轮仅新增 sampler 分支并补做缺失实验目录。
- Risk:
  - 当前比较仍为 smoke 级单次运行，后续需要多 seed 才能用于稳定结论。

## D-0009: 汇总统计默认使用 seed_only
- Date: 2026-03-31
- Status: Accepted
- Decision:
  - `aggregate_results.py` 默认 `analysis_mode=seed_only`，仅将命名匹配 `_seedN` 的运行纳入主比较统计。
- Rationale:
  - 避免 sanity run 与非对齐实验污染主结果均值/方差。

## D-0010: Stage D 扩展到三类 1D PDE 统一入口
- Date: 2026-03-31
- Status: Accepted
- Decision:
  - `train/eval/plot` 统一支持 `poisson_1d`、`burgers_1d_steady`、`helmholtz_1d`。
  - Burgers 采用 steady 1D 制造解形式，优先保证统一接口与可运行性。
- Rationale:
  - 在最小工程复杂度下完成多 PDE 可执行闭环并保持可审计。
- Risk:
  - 当前 Burgers/Helmholtz 配置尚未调优，误差较高，仅可用于链路验证。

## D-0011: 审计后重基线（接受越界现状，不回滚）
- Date: 2026-04-01
- Status: Accepted
- Decision:
  - 接受当前仓库中已真实完成但超出先前阶段边界的内容，作为新的工程基线。
  - 不执行回滚操作，避免破坏已验证产物与可审计链路。
  - 自本决策起恢复严格受控分阶段推进，禁止未经记录的范围扩张。
- Rationale:
  - 现有越界内容已形成真实产物（实验目录、图表、汇总表、状态记录），具备审计价值。
  - 回滚会引入额外风险（产物丢失/记录割裂/重复执行成本），不利于可追溯性。
  - 以“冻结+重基线”方式可同时保留事实与恢复流程纪律。
- Guardrails:
  - 不新增研究主题，不扩展 PDE/模型路线。
  - 不在未立项阶段执行额外实验批次。
  - 不把 smoke 结果表述为最终结论。

## D-0012: Poisson 主结果基线定版（seed42/43/44）
- Date: 2026-04-02
- Status: Accepted
- Decision:
  - 将 Poisson 主结果比较集合固定为 9 个 seed 运行：
    - `poisson_uniform_smoke_seed{42,43,44}`
    - `poisson_residual_smoke_seed{42,43,44}`
    - `poisson_hybrid_smoke_seed{42,43,44}`
  - 将 `poisson_uniform_sanity` 与非 seed 的 `poisson_*_smoke` 标记为 smoke/辅助，不纳入主统计。
  - 在协议无变更前，不进行 Poisson 最小重跑。
- Rationale:
  - 协议一致性审计通过（模型结构与训练预算字段一致）。
  - registry/table/figure 三者一致性审计通过。
  - 现有证据链已满足 Poisson 主结果段的可审计需求。
- Guardrail:
  - 后续若改动 Poisson 训练预算或模型结构，必须先登记新决策并重新生成主结果资产。

## D-0013: Tier 1 接受 Burgers 作为正式辅结果（3 sampler x 3 seed）
- Date: 2026-04-02
- Status: Accepted
- Decision:
  - 在冻结基线后，优先执行 Burgers 的受控扩展：`uniform/residual/hybrid_rb` x `seed 42/43/44`。
  - 保持 sampler 之外预算一致（MLP+tanh, epochs=400, lr=1e-3, n_interior=128, n_boundary=32, lambda_boundary=20）。
  - 将该批次结果纳入正式辅结果，不提升为“唯一主结果”。
- Rationale:
  - 该扩展规模小、可控、可审计，能显著增强跨 PDE 证据链。
  - 产物完整并已通过 registry/table/figure 一致性核验。
- Caveat:
  - Burgers 当前误差水平仍偏高，结论需保持谨慎，并在局限性章节中说明。

## D-0014: 聚合图生成从 Poisson-only 扩展为按 PDE 自动生成
- Date: 2026-04-02
- Status: Accepted
- Decision:
  - 对 `src/aggregate_results.py` 做最小修复：按 `pde` 自动产出
    - `<pde_slug>_relative_l2_bar.png`
    - `<pde_slug>_wall_clock_bar.png`
    - `<pde_slug>_convergence_curves.png`
- Rationale:
  - Tier 1 要求新增正式结果同时更新图证据链；Poisson-only 作图会导致 Burgers 正式结果图缺失。
  - 该改动不改变训练/评估协议，仅增强可视化落盘的一致性。
- Guardrail:
  - 不改变任何实验数值与评估逻辑；仅增加按 PDE 输出图像能力。

## D-0015: Helmholtz 预检查命名不纳入 seed-only 主统计
- Date: 2026-04-02
- Status: Accepted
- Decision:
  - Helmholtz 预检查目录统一使用 `_s42` 后缀，不使用 `_seed42`。
  - 对已生成目录执行重命名：
    - `helmholtz_uniform_precheck_seed42 -> helmholtz_uniform_precheck_s42`
    - `helmholtz_residual_precheck_seed42 -> helmholtz_residual_precheck_s42`
    - `helmholtz_hybrid_precheck_seed42 -> helmholtz_hybrid_precheck_s42`
- Rationale:
  - `aggregate_results --analysis_mode seed_only` 以 `_seedN` 匹配主统计集合。
  - 若预检查也使用 `_seedN`，会污染正式比较样本数（出现 `n_runs=4`）。
- Consequence:
  - 预检查与正式比较集合边界清晰，可审计可追溯。

## D-0016: Helmholtz 纳入正式辅结果，同时作为 limitation evidence
- Date: 2026-04-02
- Status: Accepted
- Decision:
  - 在 Tier 2 预检查稳定通过后，执行 Helmholtz 的 3 sampler x 3 seed 正式辅结果。
  - 结果纳入 `registry/main_results/figures`，并在 `reports/notes/helmholtz_extension_decision.md` 记录解释边界。
- Rationale:
  - 流程稳定、产物完整，满足正式辅结果的工程与审计要求。
  - 绝对误差偏高且采样器间分离不明显，需要同时作为限制性证据。
- Guardrail:
  - 不将 Helmholtz 当前结果表述为采样方法在该 PDE 上的确定性优势结论。

## D-0017: Task 1 运行上下文切换到本机镜像仓库
- Date: 2026-04-03
- Status: Accepted
- Decision:
  - 在本轮会话中，因标准远端工作目录不可访问且非交互式 SSH 登录失败，Task 1 改为在本机镜像仓库执行。
- Rationale:
  - 需要继续受控执行最小补实验，避免阻塞。
  - 全部新增结果均在 notes 中标注执行上下文，保持可审计。
- Risk:
  - 本机环境（CPU + torch 2.8）与历史远端环境存在差异，跨环境直接数值比较需谨慎。

## D-0018: 新增补实验命名采用 `_sN` 以隔离主统计
- Date: 2026-04-03
- Status: Accepted
- Decision:
  - Task 1 新增 run 使用 `_s42` 后缀而非 `_seed42`，例如 `poisson_hybrid_ablation_bf10_s42`。
- Rationale:
  - `aggregate_results --analysis_mode seed_only` 以 `_seedN` 识别主统计样本。
  - 使用 `_sN` 可将 ablation/sensitivity runs 纳入 registry 而不污染主结果 `main_results.csv`。

## D-0019: Burgers sensitivity 采用 staged search 并接受负结果
- Date: 2026-04-03
- Status: Accepted
- Decision:
  - Task 2 采用三阶段小规模敏感性流程（boundary_fraction -> band_width_fraction -> 仅在必要时 mix_uniform）。
  - 在 Stage-1/2 未出现明确潜力时，不继续扩到大规模 sweep。
  - 对代表性配置补 3 seeds 后，结论按证据记录为“未找到稳定优于 residual 的 Burgers-tuned hybrid”。
- Rationale:
  - 控制计算开销与实验发散风险，符合“最小但高价值补实验”约束。
  - 3-seed 结果显示 tuned 方案存在高方差，不能支撑稳定优势结论。
- Consequence:
  - Burgers 调参结果作为 limitation evidence 使用，不写成正向主张。

## D-0020: Helmholtz failure mechanism 以“机制证据提取”替代新增训练
- Date: 2026-04-03
- Status: Accepted
- Decision:
  - Task 3 不做大规模新训练；基于已有 Helmholtz formal runs 生成机制可视化与统计证据。
  - 新增资产包括 sampler-wise signed error 对比、failure mechanism 可视化、residual-vs-error 关系图及统计表。
- Rationale:
  - 当前关键缺口是“负结果可解释性”，不是样本量不足。
  - 机制可视化能在不扩张训练规模的前提下提升论文说服力。
- Consequence:
  - Helmholtz 在论文中明确定位为 PDE-dependent limitation evidence。

## D-0021: 本轮停止在任务 1/2/3，不进入可选任务 4/5
- Date: 2026-04-03
- Status: Accepted
- Decision:
  - 在 Task 1/2/3 完成并落盘后，暂停新增实验，不进入更难 benchmark 或 5-seed 扩展。
- Rationale:
  - 本轮目标为“最小补证据闭环”已达成；继续扩展会提高失控风险并延后文稿整合。
- Consequence:
  - 下一步转入文稿证据链对齐与叙述收敛，不再新增实验负担。

## D-0022: Task4 采用单一更难 convection-dominated benchmark 并升级到 3-seed
- Date: 2026-04-03
- Status: Accepted
- Decision:
  - 更难 benchmark 选择 Burgers 更强对流设置（`nu=0.001`），不引入新 PDE 路线。
  - 执行顺序为 single-seed precheck 后升级到 3-seed（s42/s43/s44）。
  - 运行命名采用 `_sN`，与正式 `_seedN` 主统计隔离。
- Rationale:
  - 满足“只做一个更难 benchmark”的受控扩展要求。
  - 在最小改动下测试方法在更困难条件下的稳定性边界。
- Consequence:
  - Task4 结果定位为 limitation evidence，不纳入主结果统计均值。

## D-0023: Task5 将 Poisson 主比较从 3-seed 扩展到 5-seed
- Date: 2026-04-03
- Status: Accepted
- Decision:
  - 在不改变 Poisson 主协议的前提下新增 seed 45/46。
  - Poisson 主结果统计由 3-seed 更新为 5-seed。
- Rationale:
  - 提升主结论的统计稳健性，降低单批 seed 偶然性风险。
- Consequence:
  - `reports/tables/main_results.csv` 中 Poisson 三采样 `n_runs=5`。
  - 文稿主结果应引用 5-seed 数据，不再沿用旧 3-seed 数字。

## D-0024: Task4/Task5 后停止实验扩展，转入文稿证据链对齐
- Date: 2026-04-03
- Status: Accepted
- Decision:
  - 本轮完成 Task4/Task5 后，不继续新增实验。
  - 下一步仅做 Results/Discussion 的证据对齐与边界标注。
- Rationale:
  - 当前证据链已覆盖主结果、辅结果与关键 limitation；继续扩展收益递减且提高失控风险。

## D-0025: Task4/Task5 完成后，主文结果口径切换为 Poisson 5-seed
- Date: 2026-04-03
- Status: Accepted
- Decision:
  - `paper/sections/03_experiments.tex` 与 `paper/sections/04_results.tex` 按 5-seed Poisson 主结果重写口径。
  - 明确分层：Poisson 为 main；Burgers/Helmholtz 为 auxiliary formal；Task2/3/4 为 limitation evidence。
- Rationale:
  - Task5 已把 Poisson 主比较扩展到 5 seeds，继续使用 3-seed口径会与真实表格不一致。
- Consequence:
  - 后续论文叙述必须引用 5-seed 数字，不得回退到旧 3-seed 数值。
