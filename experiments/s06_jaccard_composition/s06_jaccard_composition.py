# -*- coding: utf-8 -*-
"""
S06 —— 集合 Jaccard 的中继串联复合律
==================================
用户问："能用交集和并集的有关计算进行数学推理吗？"——把 S04/S05 的集合论
方法用到 relay_chain 的复合律上。

工程现状（src/relay_chain.py）
--------------------------------------------------
命题 2′ 中继部分检验：串联传输率 T 服从**调和律** T=1/Σ(1/dᵢ)（电导串联），
而非乘积律 ∏dᵢ。但工程的 d 是高斯核 exp(−r²/2σ²)（le_coupling_kernel），
**不是集合 Jaccard**。本实验问：若把 d 换成集合 Jaccard，复合律是什么？

核心发现（本实验给出）
--------------------------------------------------
1. **Jaccard 串联不唯一**：给定 J(A,M)=p、J(M,B)=q，端到端 J(A,B) 不能
   由 p,q 唯一决定。例：p=q=0.5 时 J(A,B) 可取 0..1 的多个值。
   ⟹ 不存在"串联 Jaccard 闭式"——这是否证结果，不是失败。
2. **调和律既非上界也非下界**（广域扫描证否）：
   p=q=0.5 时调和=0.25，但 J(A,B) 可达 0（<0.25）也可达 1（>0.25）。
   曾误以为调和是下界（小样本采样假象），127/282 组违反后已更正。
3. **集合论能给出的**：给定有限全域大小 |U|，枚举所有 M,B 求 J(A,B) 的
   可达区间 [min,max]——这是**有限域内的精确界**，不是无限域闭式。

为什么这与工程不矛盾
--------------------------------------------------
工程的调和律来自**电导串联物理**（稳态扩散），d 是连续状态重合度；
Jaccard 是离散集合相似度，没有电导语义。二者复合律不同是正确的——
本实验划清辖域，防止把 (V) 或调和律错误外推到集合模型。

诚实边界
--------------------------------------------------
* 可达界依赖有限全域 |U| 与固定 A，不是无限域的普适闭式。
* 枚举法（n=8，2^8 子集）是计算证据，不是解析证明。
* 不修改 relay_chain.py——本实验是独立的辖域澄清，不改工程真值源。

用法：python s06_jaccard_composition.py
输出：stdout + s06_results.json
"""
import json
from itertools import combinations

SEED_U = 8           # 全集大小（2^8=256 子集，枚举可行）


def jaccard(a: frozenset, b: frozenset) -> float:
    u = a | b
    return len(a & b) / len(u) if u else 0.0


def harmonic(p: float, q: float) -> float:
    """工程 relay_chain 的调和复合（两段）：1/(1/p+1/q)。"""
    if p <= 0 or q <= 0:
        return 0.0
    return 1.0 / (1.0 / p + 1.0 / q)


def product(p: float, q: float) -> float:
    return p * q


def all_subsets(U: frozenset):
    elems = sorted(U)
    for r in range(1, len(elems) + 1):
        for c in combinations(elems, r):
            yield frozenset(c)


def reachable_range(A: frozenset, U: frozenset, p: float, q: float,
                    tol: float = 1e-6) -> dict:
    """给定 J(A,M)=p、J(M,B)=q，枚举求 J(A,B) 可达区间。"""
    vals = []
    for M in all_subsets(U):
        if abs(jaccard(A, M) - p) > tol:
            continue
        for B in all_subsets(U):
            if abs(jaccard(M, B) - q) > tol:
                continue
            vals.append(jaccard(A, B))
    if not vals:
        return {"count": 0, "min": None, "max": None}
    return {"count": len(vals), "min": min(vals), "max": max(vals)}


def run(universe_size: int = SEED_U) -> dict:
    U = frozenset(range(universe_size))
    # 固定 A = 全集前半（|A|=n/2）
    A = frozenset(range(universe_size // 2))
    subsets = list(all_subsets(U))

    # 1) 非唯一性：统计同 (p,q) 下 J(A,B) 多值的桶
    buckets = {}
    for M in subsets:
        p = jaccard(A, M)
        if p == 0:
            continue
        for B in subsets:
            q = jaccard(M, B)
            if q == 0:
                continue
            buckets.setdefault((round(p, 6), round(q, 6)), set()).add(
                round(jaccard(A, B), 6))
    multi = {k: sorted(v) for k, v in buckets.items() if len(v) > 1}
    nonunique_frac = len(multi) / len(buckets) if buckets else 0.0

    # 2) 调和律界检验：harmonic 是否 ≤ min 或 ≥ max？
    viol_low, viol_high, ties = 0, 0, 0
    for (p, q), vals in buckets.items():
        h = harmonic(p, q)
        lo, hi = min(vals), max(vals)
        if lo < h - 1e-5:
            viol_low += 1      # 有可达值低于调和 ⟹ 调和不是下界
        if hi > h + 1e-5:
            viol_high += 1     # 有可达值高于调和 ⟹ 调和不是上界
        if abs(lo - h) < 1e-5:
            ties += 1
    # 3) 乘积律同样检验
    prod_viol_low = sum(1 for (p, q), vals in buckets.items()
                        if min(vals) < product(p, q) - 1e-5)

    # 4) 具体反例：p=q=0.5 的可达区间
    half = reachable_range(A, U, 0.5, 0.5)

    pred = {
        "P1_jaccard_not_unique": len(multi) > 0,
        "P2_nonunique_dominant": nonunique_frac > 0.5,
        "P3_harmonic_not_lower_bound": viol_low > 0,
        "P4_harmonic_not_upper_bound": viol_high > 0,
        "P5_product_not_lower_bound": prod_viol_low > 0,
        "P6_concrete_counterexample": (half["count"] > 0
                                       and half["min"] < harmonic(0.5, 0.5)
                                       < half["max"]),
    }
    return {
        "method": "S06: set-theoretic check of Jaccard relay composition",
        "universe_size": universe_size,
        "buckets_total": len(buckets),
        "nonunique_buckets": len(multi),
        "nonunique_fraction": round(nonunique_frac, 4),
        "harmonic_bound_check": {"violates_lower": viol_low,
                                 "violates_upper": viol_high,
                                 "ties_at_lower": ties},
        "product_lower_violations": prod_viol_low,
        "concrete_p_q_0.5": half,
        "harmonic_at_0.5": harmonic(0.5, 0.5),
        "predicates": pred,
        "honest_note": ("Jaccard 串联非唯一 ⟹ 无闭式；调和/乘积均非上下界。"
                        "可达区间依赖有限全域 |U| 与固定 A，非无限域普适闭式；"
                        "枚举是计算证据非解析证明。不改 relay_chain.py——"
                        "其调和律来自电导串联物理，与离散 Jaccard 不同辖域。"),
    }


def main():
    res = run()
    print(json.dumps({k: res[k] for k in (
        "buckets_total", "nonunique_buckets", "nonunique_fraction",
        "harmonic_bound_check", "concrete_p_q_0.5", "harmonic_at_0.5",
        "predicates")}, ensure_ascii=False, indent=2))
    return res


if __name__ == "__main__":
    result = main()
    with open("s06_results.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("saved: s06_results.json")
