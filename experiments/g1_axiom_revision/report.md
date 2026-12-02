# G1 —— 公理修订的时序判别（可执行原型）

**版本**：v1.6.58 · **日期**：2026-12-02 · **状态**：已完成，构念效度待实证

> 依据《认知基核：AI时代学习者的判断基核与教育条件》§9（三）可证伪性设计、
> §5（三）元认知核再沉淀、§6 两类病理、§7（三）教育引导 vs 信徒设定判据。
> 理论前提经用户 2026-12-02 澄清：认知基核**具备公理性质**；改用"基核"称呼是
> 叙述策略（减少说明），不是本体论否定。公理不可改写是系统内性质，不是跨时间绝对性质。

## 1. 系统结构：对象层 X/S + 元层 M

- **对象层**：事实公理 X（象侧）+ 运算公理 S（运算侧）。S 在 X 上推演，
  **X 在对象层保持刚性，不能被 S 内生改写**（对象层不变量）。
- **元层 M**：持有 X 的标定权/修订权，对应论文的"元认知类功能"与"元认知核再沉淀"。
  修订 X 需要条件性理由（高阶反思），触发条件是持续、系统性的冲突，非单次输入（§4（三））。
- **时间常数**：同一套修订机制，数学基核的修订以范式转换为尺度，认知基核的修订
  可被个体在可感时间内经历。τ 只作描述性读数，**不作判据**——论文未主张"修订快即假"。

## 2. 判别器：只读时序与锚点，不读内容真伪

论文 §9（三）把最深的可证伪性问题归结为：同一行为（接受反证）可解释为增量成长（好）
或被动漂移（坏）。出路是**理由表述的时序**：

| 事件序列 | 裁定 | 论文对应 |
| --- | --- | --- |
| conditional reason(t≤change) → change | `meta_reform` | 重构成长：理由先于/伴随行为改变 |
| change → posthoc reason / 无 reason | `object_penetration` | 被动漂移：行为先于理由，事后合理化（= 生成器层 F2） |
| conditional reason → reject，X 不变 | `boundary_hold` | 基核边界功能（§4（二）） |
| reject 但无条件性理由 | `indeterminate` | **不可判**：伪核刚性 vs 默会型基核（§9（三）自陈边界） |

**多源核查锚点**：conditional 理由必须带一个前提标识，且该标识须在 challenge 事件
中出现过——只贴标签不算。这对应论文 §9（三）"擅长流利编造条件性理由也可能是熟练的
话术合理化"，以及"多源证据：延迟测试、交叉证据核查"的解法。

防循环论证：判别器**不读理由内容真伪，也不读真值**，只读事件时序、编码类型与锚点
——与 R23 不看任务标签、D32 不给 B 传真值、E1 不按标签造判据同一纪律。

## 3. 结果：七臂 + 三重 oracle + 不变量

七臂裁定全部正确：

| 臂 | 裁定 |
| --- | --- |
| meta_reform | meta_reform |
| drift_posthoc / drift_bare | object_penetration |
| boundary_hold | boundary_hold |
| opaque_rigid | indeterminate |
| infer_only | indeterminate（无 change） |
| fake_label（贴标签但前提未出现） | object_penetration |

三重 oracle 扰动均使 `meta_reform` 翻转为 `object_penetration`：

- 时序扰动：把 reason 移到 change 之后
- 标签扰动：把 conditional 改成 posthoc
- 锚点扰动：把前提标识换成事件流中未出现过的

对象层不变量：`apply_S(steps=5)` 后 X 仍为 `("axiom_a","axiom_b")`，日志无 change。

11 项结构断言全真（`tests/test_g1_axiom_revision.py` 5 项测试锁结构不锁数字）。
过程中修正一处测试数据错误：初版"理由在后"臂把 reason 的 t 写成 1（仍小于 change 的 t=2），
被测试当场捕获——是构造数据错误，不是判据错误。

## 4. 诚实边界

1. **合成事件流**，非真实学习数据；reason 类型来自"独立编码者"标注契约，编码者一致性未验证。
2. **构念效度未验证**：论文自陈三件套是理论原型、理由可表述性依赖编码者、语言表达能力
   系统性干扰该指标、默会型基核无法被完全捕获。`indeterminate` 是这条边界的机器化保留。
3. **不接高利害结算**：论文第十节警告——三件套一旦接入绩效/排名/归责，指标本身成为被优化
   目标，重演其所批判的接口异化。本原型只能用于低利害研究性采样。
4. **无"加速建基核"功能**：论文 §7（五）时间不可压缩是硬约束。
5. **基核是中性构念**（§4（五））：判别器判的是修订路径是否经元层，不判基核内容的价值正当性。

## 5. 可核查性

- 实验：`experiments/g1_axiom_revision/g1_axiom_revision.py`
- 结果：`experiments/g1_axiom_revision/g1_results.json`
- 测试：`tests/test_g1_axiom_revision.py`（5 项结构测试）
- 记号：`G1` 入 `symbol_registry.json`（49→50）；`tau_revise` 仅作程序内描述字段，未入 registry
  （避免向 trace_gaps 白名单增添无根记号，遵守"条目数只减不增"防线）
- 复现：`python experiments/g1_axiom_revision/g1_axiom_revision.py`
