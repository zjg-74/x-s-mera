# -*- coding: utf-8 -*-
"""
S04 —— 支架增益函数的解析猜想与精确极值
======================================
承接 S03（穷举得 gain_max(base) 倒 U 曲线）、用户猜想（2026-12-08）
"函数关系可以猜想一下吗？"

解析推导（本实验验证）
--------------------------------------------------
S02 模型：eta_base = Jaccard(A,B)，bridge = Jaccard(A,S)×Jaccard(B,S)，
gain = (1 − eta_base) × bridge。

设 |A|=|B|=n、共享 k 个特征，则 base = k/(2n−k)。S03 穷举显示最优支架
恒为 S = A∪B（取满全部特征），此时两个 Jaccard 均 = n/(2n−k)，故

    bridge_max = [n/(2n−k)]²

由 base = k/(2n−k) 解出 2n−k = 2n/(1+base)，代入得

    bridge_max = ((1 + base)/2)²          ← 与 n 无关

于是

    gain_max(base) = (1 − base) × ((1+base)/2)²
                   = (1 − base)(1 + base)² / 4

一阶导：g'(b) = (1+b)(1−3b)/4，唯一内点零点 b = 1/3，
    g(1/3) = (2/3)(4/3)²/4 = 8/27 ≈ 0.296296

二阶：g''(1/3) < 0 ⟹ 极大。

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
        "P1_analytic_fits_all_n": all(f["fits"] for f in fits),
        "P2_derivative_zero_at_third": abs(peak_check["d_at_peak"]) < TOL,
        "P3_second_derivative_negative": peak_check["dd_at_peak"] < 0,
        "P4_peak_value_8_over_27": abs(peak_check["g_at_peak"] - PEAK_GAIN) < TOL,
        "P5_neighbors_lower": (peak_check["g_left"] < peak_check["g_at_peak"]
                               and peak_check["g_right"] < peak_check["g_at_peak"]),
        "P6_discrete_peak_is_nearest_grid": all(g["coincide"] for g in grid),
    }
    return {
        "method": "S04: analytic closed form for scaffold gain curve",
        "formula": "gain_max(b) = (1-b)(1+b)^2/4",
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
    print(json.dumps({"formula": res["formula"], "peak": res["peak"],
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
