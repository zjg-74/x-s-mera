# -*- coding: utf-8 -*-
"""
S03 —— 支架增益曲线：原匹配度与最大增益的倒 U 关系
==================================================
对应 S02 用户猜想（2026-12-08）：
  "当原匹配度过低时，支架是否一直可以增加？当原匹配度固定，支架能提升的值
   跟这个值之间是否存在函数关系？有没有最值？"

答案（本实验在 S02 模型内给出）
--------------------------------------------------
1. **原匹配度过低不能一直增加**：base→0 时 bridge 受"支架须同时与两端重合"
   的几何约束，上限 = 0.25（等大集合），故增益上限被卡死。
2. **存在函数关系**：对每个 base，穷举最优支架 S 得 gain_max(base)，
   是 base 的单峰函数。
3. **有最值**：base≈1/3 处取峰；base→1 时增益归零（(1−base) 项压到零）。

模型（承 S02，不引入新机制）
--------------------------------------------------
  eta_base = Jaccard(A, B)
  bridge(A,B,S) = Jaccard(A,S) × Jaccard(B,S)
  eta_with = eta_base + (1 − eta_base) × bridge
  gain(S)  = eta_with − eta_base = (1 − eta_base) × bridge(S)
  对每个 base 穷举 S ⊆ (A ∪ B)，取 gain_max。

穷举的完备性：S 若含 A∪B 之外的特征，两个 Jaccard 的分子不变、分母变大，
故必不优于只含 A∪B 元素的支架——穷举域 A∪B 是完备的。

防循环论证
--------------------------------------------------
* 增益不是"给支架加 boost"，是从结构匹配度可计算导出；穷举最优支架是
  **上界**（理论上界，不是任何真实支架都能达到），须标注。
* 三问各对应一条可证伪断言：低端受限 / 单峰 / 有内点极值。
  若曲线单调或峰在端点，猜想被证否，须如实登记。

诚实边界
--------------------------------------------------
* 这是 S02 模型内的数学性质，不是经验规律；Jaccard 与乘积 bridge 是建模选择。
* 等大集合（|A|=|B|=n）是设定，不等大时峰值位置会移动（本实验不做外推）。
* gain_max 是理论上界，真实支架受认知/资源约束达不到。

用法：python s03_gain_curve.py [n]
输出：stdout 摘要 + s03_results.json
"""
import json
import sys
from itertools import combinations

SEED_N = 6           # 集合规模（默认 n=6，穷举 2^12=4096 子集，秒级）
EPS = 1e-9


def jaccard(a: frozenset, b: frozenset) -> float:
    u = a | b
    return len(a & b) / len(u) if u else 0.0


def max_gain_for_base(A: frozenset, B: frozenset) -> dict:
    """给定 A/B，穷举 S⊆A∪B，返回最大增益与对应支架。"""
    base = jaccard(A, B)
    U = sorted(A | B)
    best_gain, best_bridge, best_S = -1.0, 0.0, ()
    for r in range(1, len(U) + 1):
        for combo in combinations(U, r):
            S = frozenset(combo)
            bridge = jaccard(A, S) * jaccard(B, S)
            gain = (1.0 - base) * bridge
            if gain > best_gain + EPS:
                best_gain, best_bridge, best_S = gain, bridge, combo
    return {"base": base, "gain_max": best_gain, "bridge_max": best_bridge,
            "best_scaffold": list(best_S)}


def sweep(n: int = SEED_N) -> list:
    """扫描重合数 k=0..n，得到 base 从 0 到 1 的增益曲线。"""
    A = frozenset(range(n))
    curve = []
    for k in range(n + 1):
        # B 与 A 重合 k 个特征：前 k 个共享，其余取新特征
        B = frozenset(list(range(k)) + list(range(n, 2 * n - k)))
        row = max_gain_for_base(A, B)
        row["k"] = k
        curve.append(row)
    return curve


def run_single(n: int = SEED_N) -> dict:
    """单次 n 的扫描与三问断言（供 run() 与主 sweep 复用）。"""
    curve = sweep(n)
    gains = [r["gain_max"] for r in curve]
    peak_i = max(range(len(curve)), key=lambda i: curve[i]["gain_max"])

    # 三问的可证伪断言
    # Q1：低匹配端不能一直增加——base=0 的增益显著小于峰值（不被卡死则证否）
    q1_low_end_bounded = curve[0]["gain_max"] < gains[peak_i] - EPS
    # Q2：函数关系存在且单峰——峰值两侧均下降（若单调则证否）
    # 单峰 = 峰前非降、峰后非升（两段的比较方向相同，都是 g[i] ≥ g[i+1]）
    q2_unimodal = (peak_i > 0 and peak_i < len(curve) - 1
                   and all(gains[i] <= gains[i + 1] + EPS for i in range(peak_i))
                   and all(gains[i] >= gains[i + 1] - EPS
                           for i in range(peak_i, len(curve) - 1)))
    # Q3：有内点最值——峰不在端点，且 base→1 时增益归零
    q3_interior_peak = (0 < peak_i < len(curve) - 1
                        and abs(curve[-1]["gain_max"]) < EPS)

    return {
        "curve": [{k: (round(v, 6) if isinstance(v, float) else v)
                   for k, v in r.items() if k != "best_scaffold"} for r in curve],
        "peak": {"index": peak_i, "base": round(curve[peak_i]["base"], 6),
                 "gain_max": round(curve[peak_i]["gain_max"], 6),
                 "best_scaffold": curve[peak_i]["best_scaffold"]},
        "hypotheses": {
            "Q1_low_match_bounded": q1_low_end_bounded,
            "Q2_unimodal_function": q2_unimodal,
            "Q3_interior_maximum": q3_interior_peak,
        },
    }


def run(n: int = SEED_N) -> dict:
    """主扫描 + 跨 n 稳健性（检验峰位是否固定在某值，防 n=6 读数被当普遍结论）。"""
    single = run_single(n)
    robust = []
    for nn in (4, 5, 6, 7, 8):
        rr = run_single(nn)
        robust.append({"n": nn, "peak_base": rr["peak"]["base"],
                       "peak_gain": rr["peak"]["gain_max"],
                       "all_q": all(rr["hypotheses"].values())})
    hyp = dict(single["hypotheses"])
    hyp["Q4_structural_conclusions_stable"] = all(r["all_q"] for r in robust)
    hyp["Q5_peak_position_not_fixed"] = len({r["peak_base"] for r in robust}) > 1

    return {
        "method": "S03: exhaustive optimal scaffold over base sweep (S02 model)",
        "n": n,
        "curve": single["curve"],
        "peak": single["peak"],
        "robustness_across_n": [{k: (round(v, 6) if isinstance(v, float) else v)
                                 for k, v in r.items()} for r in robust],
        "hypotheses": hyp,
        "honest_note": ("S02 模型内的数学性质，非经验规律；Jaccard/乘积是建模选择；"
                        "gain_max 是穷举理论上界，真实支架受约束达不到。"
                        "峰位随 n 在 0.25–0.33 漂移（奇偶效应），不固定在 1/3——"
                        "可写的是结构结论（低端受限/单峰/内点极值）+ 峰位区间，"
                        "不可把单一 n 的 1/3 当普遍结论。"),
    }


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else SEED_N
    res = run(n)
    print(json.dumps({"curve": res["curve"], "peak": res["peak"],
                      "hypotheses": res["hypotheses"]}, ensure_ascii=False, indent=2))
    return res


if __name__ == "__main__":
    result = main()
    with open("s03_results.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("saved: s03_results.json")
