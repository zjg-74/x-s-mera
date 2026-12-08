# -*- coding: utf-8 -*-
"""
S08 —— 张力与净增益：支架的净贡献可以变号
==========================================
承接 S04（`gain_max(b) = (1−b)(1+b)²/4`，峰 8/27 @ b=1/3）与 S07
（同一元素集下 945 种分块画法，作用误差率 mis 从 0 铺到 0.5，平均 4/9）。

问题
----
S04 的 gain 恒非负：b∈[0,1] 上 gain(b) ≥ 0。故 S04 无法表达一件显然的事——
**支架自身有结构张力，会让它的净贡献变成负的**。

本实验只做一件事：把净贡献写成

    ΔG(b; λ, τ) = gain(b) − λ·τ,   τ ≥ 0

其中 τ 是支架自身的结构张力（本实验取 S07 的作用误差率作为其代理量：
块内被迫均摊，正是内部异质被强行合并），λ 是张力到效率损耗的换算系数。
然后在 (b, τ) 平面上求出 ΔG=0 的等值线，即"净贡献符号面"。

λ 的处理
--------
λ **不是导出量**，是从 A、B、S 都给不出来的换算系数。本实验因此不取定 λ，
而是把它当参数扫描：λ ∈ {0, 0.25, 0.5, 2/3, 1, 1.5, 2}，并给出每档 τ 的临界
λ*(τ) = (8/27)/τ。λ=1（同尺度最简假设）作为特例单独列出。任何"净贡献为负"
的结论都必须连同 λ 的取值一起读，不可单独引用。

τ 的来源
--------
τ 五档（0, 0.2, 0.3, 0.4, 0.5）及其配置计数直接取自 S07 的 945 个配置，
由 `s07_scaffold_to_interface.run()` 现场取回，不硬编码，避免两处数字漂移。

三条解析事实（不依赖数值）
--------------------------
1. ∂ΔG/∂b = ∂gain/∂b ⟹ **张力不改变最优重叠位置，argmax 恒在 b=1/3**；
   张力只改变符号，不改变形状。
2. 因 gain 峰值为 8/27，对给定 τ 存在临界 λ*(τ) = (8/27)/τ：
   λ ≥ λ*(τ) 时 ΔG ≤ 0 对**全部** b 成立。
3. 平均情形 E[ΔG] = gain(b) − λ·E[τ]；取 E[τ]=4/9 得 λ* = (8/27)/(4/9) = 2/3。

诚实边界
--------
* λ 不可辨识：gain 与 τ 直接相减用的是同尺度假设，此换算非从 A、B、S 导出。
* τ 以 mis 代理结构张力，是建模选择；S07 的 mis 只在等大设定（100 状态／
  10 半类／5 核心区分）下确切，换比例会变。
* "个体交互常 b>0.5"是经验观察，本实验不验证它，只指示在此区间上 τ* 更小。
* 本实验不重算 S04 的 gain、不改 S07 的 mis 分布、不引入新数据。

用法：python s08_tension_gain_net.py
输出：stdout + s08_results.json
"""
import json
import os
import sys
from fractions import Fraction

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "s07_scaffold_to_interface"))
import s07_scaffold_to_interface as S07  # noqa: E402

PEAK = 8.0 / 27.0          # gain 的最大值
GAIN_AT_ZERO = 0.25        # gain(0)
B_PEAK = 1.0 / 3.0

LAMBDAS = [0.0, 0.25, 0.5, PEAK / (4.0 / 9.0), 1.0, 1.5, 2.0]   # 含 2/3 临界值
TAUS = [0.0, 0.2, 0.3, 0.4, 0.5]


def gain(b: float) -> float:
    return (1.0 - b) * (1.0 + b) ** 2 / 4.0


def net(b: float, lam: float, tau: float) -> float:
    return gain(b) - lam * tau


def _bisect(f, lo: float, hi: float, tol: float = 1e-14) -> float:
    flo = f(lo)
    for _ in range(300):
        mid = (lo + hi) / 2.0
        fm = f(mid)
        if abs(fm) < tol or (hi - lo) < tol:
            return mid
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return (lo + hi) / 2.0


def roots_of_gain(level: float):
    """解 gain(b)=level, b∈[0,1]。返回 (根列表, 正区区间或 None)。

    gain 在 [0,1/3] 单增、[1/3,1] 单减，gain(0)=1/4，gain(1/3)=8/27，gain(1)=0。
    """
    if level <= 0:
        return [], (0.0, 1.0)
    if level > PEAK + 1e-15:
        return [], None
    if abs(level - PEAK) <= 1e-12:
        return [B_PEAK], (B_PEAK, B_PEAK)
    f = lambda b: gain(b) - level
    r = _bisect(f, B_PEAK, 1.0)
    if level < GAIN_AT_ZERO - 1e-15:
        # gain(0) > level，左半支无根 ⟹ 正区自 b=0 起
        return [r], (0.0, r)
    if abs(level - GAIN_AT_ZERO) <= 1e-15:
        return [0.0, r], (0.0, r)
    l = _bisect(f, 0.0, B_PEAK)
    return [l, r], (l, r)


def run() -> dict:
    s07 = S07.run()
    tau_dist = s07["distribution"]          # [{mis, count, share, split}]
    basis = {round(r["mis"], 6): r for r in tau_dist}
    n_s07 = s07["setting"]["configs"]
    # 用分数精确算 E[τ]，避免 0.2/0.3/0.4 的二进制误差进入"恰为零"的判据
    e_tau_f = (sum(Fraction(str(round(r["mis"], 6))) * r["count"]
                   for r in tau_dist) / n_s07)
    e_tau = float(e_tau_f)

    # 网格上的 argmax 检查（解析结论是恒在 1/3）
    grid = [i / 4000.0 for i in range(4001)]
    argmax_ok = True
    for lam in LAMBDAS:
        for tau in TAUS:
            bmax = max(grid, key=lambda b: net(b, lam, tau))
            if abs(bmax - B_PEAK) > 2e-3:
                argmax_ok = False

    # 符号面
    surface = []
    for lam in LAMBDAS:
        row = {"lambda": lam}
        for tau in TAUS:
            _, interval = roots_of_gain(lam * tau)
            if interval is None:
                sign = "neg"
                span = 0.0
            elif interval[0] == interval[1]:
                sign = "zero_at_peak"
                span = 0.0
            elif interval[0] == 0.0 and interval[1] >= 1.0 - 1e-12:
                sign = "pos_all"
                span = 1.0
            else:
                sign = "pos_partial"
                span = interval[1] - interval[0]
            row[f"tau={tau}"] = {
                "sign": sign,
                "pos_interval": (None if interval is None
                                 else [round(interval[0], 6), round(interval[1], 6)]),
                "pos_span": round(span, 6),
                "max_net": round(net(B_PEAK, lam, tau), 6),
            }
        surface.append(row)

    # 每档 tau 的临界 lambda
    lambda_star = []
    for tau in TAUS:
        if tau <= 0:
            lambda_star.append({"tau": tau, "lambda_star": None,
                                "note": "τ=0 时净贡献恒非负，无临界 λ"})
            continue
        ls = PEAK / tau
        lambda_star.append({
            "tau": tau,
            "lambda_star": ls,
            "at_star_max_net": round(net(B_PEAK, 1.0 * ls, tau), 12),
        })

    # 平均情形：按 S07 的 τ 分布加权
    mean_rows = []
    for lam in LAMBDAS:
        e_net_at_peak = PEAK - lam * e_tau
        # 在多少个 S07 配置上净贡献为正（取 b=1/3 处，最有利的重叠位置）
        n_pos = 0
        for mis, r in basis.items():
            if net(B_PEAK, lam, r["mis"]) > 0:
                n_pos += r["count"]
        mean_rows.append({
            "lambda": lam,
            "mean_net_at_b_peak": round(e_net_at_peak, 12),
            "sign": "pos" if e_net_at_peak > 1e-12 else
                    ("zero" if abs(e_net_at_peak) <= 1e-12 else "neg"),
            "positive_configs": n_pos,
            "positive_share": round(n_pos / n_s07, 6),
        })

    lambda_star_mean = PEAK / e_tau

    pred = {
        # 解析点 + 逐点上界：不能用网格最大值，1/3 不在 1/4000 网格上
        "P1_gain_peak_is_8_27_at_third": abs(gain(B_PEAK) - PEAK) < 1e-15
                                        and all(gain(b) <= PEAK + 1e-15 for b in grid),
        "P2_argmax_invariant_under_tension": argmax_ok,
        "P3_lambda_star_per_tau": all(
            abs(net(B_PEAK, PEAK / t["tau"], t["tau"])) < 1e-9
            for t in lambda_star if t["tau"] > 0
        ),
        "P4_lambda1_only_tau_below_peak_positive": all(
            row[f"tau={tau}"]["sign"] == "neg" or tau == 0.0
            for row in surface if abs(row["lambda"] - 1.0) < 1e-12
            for tau in TAUS if tau >= 0.3 - 1e-12
        ),
        "P5_mean_net_negative_at_lambda1": all(
            m["sign"] == "neg" for m in mean_rows if abs(m["lambda"] - 1.0) < 1e-12
        ),
        "P6_positive_span_monotone_in_level": _span_monotone(surface),
    }

    return {
        "method": "S08：ΔG(b;λ,τ)=gain(b)−λ·τ 的符号面；τ 取自 S07 的 945 个配置",
        "formula": "ΔG = (1−b)(1+b)²/4 − λ·τ",
        "lambda_note": (
            "λ 不是导出量，是从 A、B、S 给不出的换算系数；本实验按参数扫描，"
            "不取定值。凡'净贡献为负'的结论必须连同 λ 一起读"
        ),
        "tau_source": {
            "from": "S07（experiments/s07_scaffold_to_interface）",
            "levels": sorted(basis),
            "counts": {str(k): basis[k]["count"] for k in sorted(basis)},
            "configs": n_s07,
            "mean_tau": e_tau,
            "mean_tau_fraction": str(Fraction(e_tau_f).limit_denominator(1000)),
        },
        "analytic": {
            "peak_gain": PEAK,
            "argmax_b": B_PEAK,
            "argmax_invariant": "∂ΔG/∂b = ∂gain/∂b ⟹ 张力只改符号，不改最优位置",
            "lambda_star_mean": round(lambda_star_mean, 6),
            "lambda_star_mean_note": "E[ΔG]=0 的临界 λ；λ 低于此值平均净贡献才可能为正",
            "tau_compression_needed": "λ=1 时 τ 须压到 8/27≈0.2963 以下；E[τ]=4/9⟹需压缩至其 2/3",
        },
        "surface": surface,
        "lambda_star": lambda_star,
        "mean_case": mean_rows,
        "predicates": pred,
        "honest_note": (
            "λ 不可辨识（同尺度相减为建模选择）；τ 以 S07 的 mis 代理结构张力，"
            "只在等大设定下确切；b>0.5 为经验观察，本实验不验证；"
            "不改 S04 的 gain、不改 S07 的 mis 分布、不引入新数据"
        ),
    }


def _span_monotone(surface) -> bool:
    """同一 λ 下，正区跨度随 τ 单调不增。"""
    for row in surface:
        spans = [row[f"tau={t}"]["pos_span"] for t in TAUS]
        if any(spans[i + 1] > spans[i] + 1e-12 for i in range(len(spans) - 1)):
            return False
    return True


def main():
    res = run()
    print(json.dumps({k: v for k, v in res.items()
                      if k not in ("surface",)}, ensure_ascii=False, indent=2))

    print("\n符号面（+ 正 / − 负 / 0 仅峰点为零）：")
    head = "λ      " + "".join(f"τ={t:<6} " for t in TAUS)
    print(head)
    for row in res["surface"]:
        cells = []
        for t in TAUS:
            c = row[f"tau={t}"]
            mark = {"pos_all": "+全", "pos_partial": "+", "neg": "−",
                    "zero_at_peak": "0"}[c["sign"]]
            cells.append(f"{mark:<8}")
        print(f"{row['lambda']:<6.4f} " + "".join(cells))

    print("\n各档 τ 的临界 λ*（λ≥λ* 时对全部 b 为负）：")
    for t in res["lambda_star"]:
        ls = t["lambda_star"]
        print(f"  τ={t['tau']}: " + ("无（恒非负）" if ls is None else f"λ*={ls:.4f}"))

    print("\nλ=1 特例：按 S07 分布，净贡献为正的配置占比")
    for m in res["mean_case"]:
        if abs(m["lambda"] - 1.0) < 1e-12:
            print(f"  {m['positive_configs']}/{res['tau_source']['configs']} "
                  f"= {m['positive_share']*100:.1f}%"
                  f"（最有利重叠 b=1/3 处，平均净贡献 {m['mean_net_at_b_peak']:+.4f}）")
    return res


if __name__ == "__main__":
    result = main()
    out = os.path.join(_HERE, "s08_results.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print("saved: s08_results.json")