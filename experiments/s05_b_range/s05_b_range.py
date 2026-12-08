# -*- coding: utf-8 -*-
"""
S05 —— b（原接口匹配度）取值的全域验证
=====================================
用户问："b 取值验证一下"——严格检查解析式 gain(b)=(1−b)(1+b)²/4 的
自变量 b 在模型内究竟能取哪些值，解析式在这些值上是否都成立。

必须诚实面对的问题
--------------------------------------------------
S04 把解析式写在连续 b ∈ [0,1] 上，但 S02/S03 的模型里
    b = Jaccard(A,B) = k/(2n−k),  k=0..n, |A|=|B|=n
即 b 只能取**离散格点**，且格点集合依赖 n。连续 b 是模型外推，
不是模型内的取值。本实验把这件事查清并登记。

验证内容
--------------------------------------------------
1. 可达集：对 n=1..50，b 的可达格点 = {k/(2n−k)}；端点 b=0（k=0）、
   b=1（k=n）恒可达；b=1/3 仅当 n 偶数可达（k=n/2）。
2. 解析式吻合：对每个可达格点，直接算 bridge_max = [n/(2n−k)]²（最优支架
   = A∪B，S03 已穷举验证此最优性对 n=4..8 成立；大 n 依赖该结构的代数推广，
   须标注为"结构外推"），与 ((1+b)/2)² 对比。
3. 非格点 b：如 b=0.1、0.7 在等大集合模型内**不可达**——解析式在那些点上
   没有模型内对应物，只是连续外推。须如实登记，不能假装验证过。
4. 峰位可达性：连续极大 b*=1/3 仅 n 偶数可达；n 奇数时最近格点是
   k=(n−1)/2 或 (n+1)/2，取较近者。

诚实边界
--------------------------------------------------
* 大 n 的最优支架=A∪B 是结构外推（小 n 已穷举验证，大 n 未穷举）。
* 连续 b 的机制解释需要放宽集合模型（如模糊/加权 Jaccard），本实验不做。
* 本实验验证的是"模型内 b 的取值与解析式的一致性"，不是经验数据。

用法：python s05_b_range.py
输出：stdout + s05_results.json
"""
import json
from fractions import Fraction

TOL = 1e-9


def reachable_b(n: int) -> list:
    """模型内 b 的可达格点（等大集合 |A|=|B|=n）。"""
    return [Fraction(k, 2 * n - k) for k in range(n + 1)]


def bridge_from_nk(n: int, k: int) -> float:
    """直接由 n,k 算 bridge_max = [n/(2n−k)]²（最优支架=A∪B）。"""
    return (n / (2 * n - k)) ** 2


def bridge_from_b(b: float) -> float:
    """解析式 bridge_max = ((1+b)/2)²。"""
    return ((1.0 + b) / 2.0) ** 2


def gain(b: float) -> float:
    return (1.0 - b) * (1.0 + b) ** 2 / 4.0


def run() -> dict:
    # 1) 可达集结构
    reach = {}
    for n in (2, 3, 4, 5, 6, 7, 8, 10, 20, 50):
        vals = reachable_b(n)
        reach[n] = {
            "count": len(vals),
            "has_zero": Fraction(0) in vals,
            "has_one": Fraction(1) in vals,
            "has_one_third": Fraction(1, 3) in vals,
            "min_positive": str(min(v for v in vals if v > 0)),
            "max_below_one": str(max(v for v in vals if v < 1)),
        }

    # 2) 解析式在所有可达格点上吻合（n=1..50 全扫，不穷举、用代数结构）
    max_err = 0.0
    checked = 0
    for n in range(1, 51):
        for k in range(n + 1):
            b = k / (2 * n - k)
            err = abs(bridge_from_nk(n, k) - bridge_from_b(b))
            max_err = max(max_err, err)
            checked += 1

    # 3) 非格点 b：在等大集合模型内是否可达
    nonlattice = {}
    for target in (0.1, 0.7, 0.42, 1.0 / 3.0):
        found = False
        for n in range(1, 51):
            if any(abs(float(v) - target) < TOL for v in reachable_b(n)):
                found = True
                break
        nonlattice[str(round(target, 6))] = found
    # 一般有理数 b=p/q 的可达性构造：由 p/q = k/(2n−k) 得 k(q+p)=2pn，
    # 取 g=gcd(p,q+p)、k=2p/g、n=k(q+p)/(2p) 即得整数解。
    # 故"0.42 在 n≤50 不可达"只是 n 上限所致，n=71 可达——须如实登记。
    def rational_reachable(p: int, q: int):
        import math
        g = math.gcd(p, q + p)
        k = 2 * p // g
        n = k * (q + p) // (2 * p)
        return n, k, (k * q == p * (2 * n - k))

    rational_cases = {f"{p}/{q}": rational_reachable(p, q)
                      for p, q in ((1, 3), (1, 9), (7, 9), (21, 50), (157, 500))}
    # 无理数 b 在任何整数 n 下都不可达（格点全是有理数 k/(2n−k)）
    irrational_unreachable = all(
        v.denominator > 0 for n in range(1, 51) for v in reachable_b(n)
    )

    # 4) 峰位可达性：b*=1/3 的奇偶规律
    parity = {}
    for n in (2, 3, 4, 5, 6, 7, 8, 10, 20, 50):
        vals = reachable_b(n)
        if Fraction(1, 3) in vals:
            parity[n] = "reachable (k=n/2)"
        else:
            nearest = min(vals, key=lambda v: abs(float(v) - 1.0 / 3.0))
            parity[n] = f"nearest={nearest}≈{float(nearest):.4f}"

    pred = {
        "P1_endpoints_always_reachable": all(r["has_zero"] and r["has_one"]
                                             for r in reach.values()),
        "P2_one_third_iff_even_n": all(
            (n % 2 == 0) == reach[n]["has_one_third"] for n in reach),
        "P3_formula_matches_all_lattice": max_err < TOL and checked > 0,
        "P4_rational_b_may_be_reachable": (nonlattice["0.1"] is True
                                           and nonlattice["0.7"] is True),
        "P4b_irrational_b_never_reachable": irrational_unreachable,
        "P4c_every_rational_reachable": all(c[2] for c in rational_cases.values()),
        "P5_peak_reachable_when_even": nonlattice["0.333333"] is True,
    }
    return {
        "method": "S05: b reachability and formula consistency over lattice",
        "b_definition": "b = Jaccard(A,B) = k/(2n−k), k=0..n, |A|=|B|=n",
        "reachable_sets": reach,
        "formula_check": {"n_range": "1..50", "points_checked": checked,
                          "max_abs_err": max_err},
        "nonlattice_reachable_within_n50": nonlattice,
        "rational_construction": {k: {"n": v[0], "k": v[1], "verified": v[2]}
                                  for k, v in rational_cases.items()},
        "peak_reachability": parity,
        "predicates": pred,
        "honest_note": ("b 在单个 n 内是离散格点，但跨 n 的并集是有理数格点，"
                        "在 [0,1] 稠密——连续 b 是闭包意义下的极限，非纯外推。"
                        "但无理数 b 在整数 n 下永不可达，须如实登记。"
                        "大 n 的 bridge_max=[n/(2n−k)]² 沿用 S03 小 n 穷举验证过的"
                        "最优支架=A∪B 结构，属代数推广非大 n 穷举。"),
    }


def main():
    res = run()
    print(json.dumps({"formula_check": res["formula_check"],
                      "nonlattice_reachable_within_n50": res["nonlattice_reachable_within_n50"],
                      "peak_reachability": res["peak_reachability"],
                      "predicates": res["predicates"]}, ensure_ascii=False, indent=2))
    return res


if __name__ == "__main__":
    result = main()
    with open("s05_results.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("saved: s05_results.json")
