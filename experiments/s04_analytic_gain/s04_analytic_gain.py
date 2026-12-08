# -*- coding: utf-8 -*-
"""
S04 —— 支架增益函数的解析猜想与精确极值
======================================
承接 S03（穷举得 gain_max(base) 倒 U 曲线）、用户猜想（2026-12-08）
"函数关系可以猜想一下吗？"

解析推导（v1.6.65 改用交集/并集基数；原 n,k 写法保留为等价注记）
--------------------------------------------------
记号：c = |A∩B|（交集基数），u = |A∪B|（并集基数），等大集合 |A|=|B|=n。

第 0 步（容斥原理，集合恒等式）：
    u = |A| + |B| − |A∩B| = 2n − c                    …(I)
第 1 步（Jaccard 定义 = 交/并）：
    b ≡ base = |A∩B| / |A∪B| = c/u                    …(II)
第 2 步（最优支架 S = A∪B，S03 穷举确认）：
    A∩S = A,  A∪S = S = A∪B
    Jaccard(A,S) = |A∩S|/|A∪S| = n/u       （同理 Jaccard(B,S)=n/u）
    bridge = (n/u)²                                   …(III)
第 3 步（n 消去——关键一步，纯由 (I)(II) 得）：
    由 (I): c = 2n − u；代入 (II): b = (2n−u)/u = 2n/u − 1
    ⟹ n/u = (1+b)/2                                   …(IV)
    注意 (IV) 不含 n——n 消掉是容斥恒等式的必然，不是代数技巧。
第 4 步（合流）：
    bridge_max = (n/u)² = ((1+b)/2)²
    gain_max(b) = (1−b) × bridge_max
                = (1−b)(1+b)²/4                       …(V)

等价的旧写法（保留对照）：设共享 k=c，则 u=2n−k，b=k/(2n−k)，
bridge=[n/(2n−k)]²，由 2n−k=2n/(1+b) 得同式。(V) 只依赖交并比 c/u，
不依赖 n 的具体值——这解释了 S04 早先发现的"与 n 无关"。

一阶导：g'(b) = (1+b)(1−3b)/4，唯一内点零点 b = 1/3，
    g(1/3) = (2/3)(4/3)²/4 = 8/27 ≈ 0.296296

二阶：g''(1/3) < 0 ⟹ 极大。

集合论推理的辖域（必须限定）
--------------------------------------------------
(V) 的推导只用到三步集合事实：容斥原理、Jaccard 定义、支架取 A∪B。
前两步是集合论恒等式，无条件成立；第三步是 S02/S03 的建模选择
（最优支架=全集），换掉它函数形式变。另两套工程交集算法
（a9 的 Σmin(pᵢ,qᵢ)、内核的高斯核 exp(−r²/2σ²)）**不满足 (I)(II) 的
离散基数结构**，本推导不适用于它们——不可把 (V) 外推到那两套 d。

对 S03 的更正（本实验登记）
--------------------------------------------------
S03 曾写"峰位随 n 在 0.25–0.33 漂移（奇偶效应），不固定在 1/3"——
这是**离散采样假象**，不是模型性质。连续函数在 base=1/3 取唯一极大；
离散 k 只能取 base = k/(2n−k) 的格点，取不到 1/3 时取最近点
（n=5 → 0.25、n=7 → 0.273），看似漂移。本实验以解析式更正之。

诚实边界
--------------------------------------------------
* 解析式依赖 S03 的两个建模选择：Jaccard 度量、bridge 取乘积、等大集合、
  最优支架 = A∪B。换任一选择，函数形式变。
* 8/27 是模型内精确上界，非经验常数；真实支架受约束达不到。
* 不等大集合未推导，不外推。

用法：python s04_analytic_gain.py
输出：stdout + s04_results.json
"""
import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "s03_gain_curve"))
import s03_gain_curve as S03  # noqa: E402

TOL = 1e-6
PEAK_BASE = 1.0 / 3.0
PEAK_GAIN = 8.0 / 27.0


# ------------------------------------------------------------ 集合论基元
def union_card(n: int, c: int) -> int:
    """容斥原理：|A∪B| = |A| + |B| − |A∩B| = 2n − c（等大集合）。"""
    return 2 * n - c


def jaccard_from_cu(c: int, u: int) -> float:
    """Jaccard = 交集基数 / 并集基数 = c/u。"""
    return c / u if u else 0.0


def n_over_u_identity(n: int, c: int) -> tuple:
    """验证核心恒等式 (IV)：n/u = (1+b)/2，其中 u=2n−c, b=c/u。"""
    u = union_card(n, c)
    b = jaccard_from_cu(c, u)
    return n / u, (1.0 + b) / 2.0


def set_bridge(n: int, c: int) -> float:
    """由集合基数直接算 bridge：S=A∪B ⟹ bridge=(n/u)²（推导 (III)）。"""
    u = union_card(n, c)
    return (n / u) ** 2


def analytic_gain(base: float) -> float:
    """解析猜想：gain_max(base) = (1−base)(1+base)²/4。"""
    return (1.0 - base) * (1.0 + base) ** 2 / 4.0


def derivative(base: float) -> float:
    """一阶导 g'(b) = (1+b)(1−3b)/4。"""
    return (1.0 + base) * (1.0 - 3.0 * base) / 4.0


def second_derivative(base: float) -> float:
    """二阶导 g''(b) = (1 − 3b) − 3(1+b))/4 = (−2 − 6b)/4。"""
    return (-2.0 - 6.0 * base) / 4.0


def run() -> dict:
    # 0) 集合论恒等式验证：u=2n−c、n/u=(1+b)/2、bridge=(n/u)²，全域扫
    set_checks = []
    for n in range(1, 31):
        for c in range(0, n + 1):
            u = union_card(n, c)
            b = jaccard_from_cu(c, u)
            lhs, rhs = n_over_u_identity(n, c)
            set_checks.append({
                "n": n, "c": c, "u": u,
                "union_ok": (u == 2 * n - c),
                "identity_err": abs(lhs - rhs),
                "bridge_via_cu": set_bridge(n, c),
                "bridge_via_b": ((1.0 + b) / 2.0) ** 2,
            })
    max_identity_err = max(r["identity_err"] for r in set_checks)
    max_bridge_err = max(abs(r["bridge_via_cu"] - r["bridge_via_b"])
                         for r in set_checks)
    all_union_ok = all(r["union_ok"] for r in set_checks)

    # 1) 解析式逐点吻合 S03 穷举（多个 n）
    fits = []
    for n in (4, 5, 6, 7, 8):
        curve = S03.sweep(n)
        max_err = max(abs(r["gain_max"] - analytic_gain(r["base"])) for r in curve)
        fits.append({"n": n, "max_abs_err": max_err, "fits": max_err < TOL})

    # 2) 连续极值：导数零点 + 二阶导为负
    peak_check = {
        "d_at_peak": derivative(PEAK_BASE),
        "dd_at_peak": second_derivative(PEAK_BASE),
        "g_at_peak": analytic_gain(PEAK_BASE),
        "g_left": analytic_gain(PEAK_BASE - 0.01),
        "g_right": analytic_gain(PEAK_BASE + 0.01),
    }

    # 3) 离散格点最近性：每个 n 的最优离散 base 是格点中距 1/3 最近者
    grid = []
    for n in (4, 5, 6, 7, 8):
        curve = S03.sweep(n)
        discrete_peak = max(curve, key=lambda r: r["gain_max"])
        nearest = min(curve, key=lambda r: abs(r["base"] - PEAK_BASE))
        grid.append({"n": n, "discrete_peak_base": round(discrete_peak["base"], 6),
                     "nearest_to_third": round(nearest["base"], 6),
                     "coincide": abs(discrete_peak["base"] - nearest["base"]) < TOL})

    pred = {
        "P0_union_identity_holds": all_union_ok,
        "P0b_n_over_u_identity": max_identity_err < TOL,
        "P0c_bridge_from_cu_equals_bridge_from_b": max_bridge_err < TOL,
        "P1_analytic_fits_all_n": all(f["fits"] for f in fits),
        "P2_derivative_zero_at_third": abs(peak_check["d_at_peak"]) < TOL,
        "P3_second_derivative_negative": peak_check["dd_at_peak"] < 0,
        "P4_peak_value_8_over_27": abs(peak_check["g_at_peak"] - PEAK_GAIN) < TOL,
        "P5_neighbors_lower": (peak_check["g_left"] < peak_check["g_at_peak"]
                               and peak_check["g_right"] < peak_check["g_at_peak"]),
        "P6_discrete_peak_is_nearest_grid": all(g["coincide"] for g in grid),
    }
    return {
        "method": "S04: set-theoretic derivation (c=|A∩B|, u=|A∪B|) of scaffold gain",
        "formula": "gain_max(b) = (1-b)(1+b)^2/4",
        "derivation_chain": [
            "u = |A∪B| = 2n − c  (inclusion-exclusion)",
            "b = c/u  (Jaccard = intersection/union)",
            "S = A∪B ⟹ Jaccard(A,S) = n/u ⟹ bridge = (n/u)²",
            "b = (2n−u)/u ⟹ n/u = (1+b)/2  (n cancels)",
            "gain = (1−b)·bridge = (1−b)(1+b)²/4",
        ],
        "set_theoretic_check": {
            "n_range": "1..30", "points": len(set_checks),
            "max_identity_err": max_identity_err,
            "max_bridge_err": max_bridge_err,
            "union_identity_all_ok": all_union_ok,
        },
        "peak": {"base": PEAK_BASE, "gain": PEAK_GAIN,
                 "gain_str": "8/27"},
        "fits": fits,
        "peak_check": {k: (round(v, 9) if isinstance(v, float) else v)
                       for k, v in peak_check.items()},
        "discrete_grid": grid,
        "predicates": pred,
        "correction_to_S03": ("S03 的'峰位随 n 漂移'是离散采样假象；连续极大恒在 "
                              "base=1/3，离散只取最近格点。本实验更正之。"),
        "honest_note": ("解析式依赖 Jaccard/乘积/等大/最优支架=A∪B 四个建模选择；"
                        "8/27 是模型内上界非经验常数；不等大集合不外推。"),
    }


def main():
    res = run()
    print(json.dumps({"formula": res["formula"],
                      "derivation_chain": res["derivation_chain"],
                      "set_theoretic_check": res["set_theoretic_check"],
                      "peak": res["peak"],
                      "fits": res["fits"], "discrete_grid": res["discrete_grid"],
                      "predicates": res["predicates"],
                      "correction_to_S03": res["correction_to_S03"]},
                     ensure_ascii=False, indent=2))
    return res


if __name__ == "__main__":
    result = main()
    with open("s04_results.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("saved: s04_results.json")
