# -*- coding: utf-8 -*-
"""
S07 —— 支架到接口的单向性：bridge 不标识接口分块
==================================================
承接 S01–S06（`experiments/scaffold_chain_summary.md`）、用户 2026-12-08 架构
"现实空间 → 投影到 A → 投影到 B；AB 通过再次投影到公共第三空间 C"。

问题
----
S02–S06 把支架记为集合 S，以 `bridge = J(A,S) × J(B,S)` 度量传递，
S04 取 S = A∪B 得 `gain_max(b) = (1−b)(1+b)²/4`。整条链的判据都是**标量**。
本实验检验：**标量判据能否标识接口 C 的形状。**

单一向读法
----------
用户 2026-12-08 设定：S 定 C，C 不能反推 S（单向）。
单向的直接后果是 `S → C` **多对一**，因此任何只在 S 上取的标量（含 bridge）
都是比 C 更粗的像。本实验给出该非单射性的显式构造。

本实验不对 bridge 求值 —— 说明
-------------------------------
`bridge = J(A,S) × J(B,S)` 只依赖支架 S 的**元素集**及两个交集大小。
本实验**固定元素集**，只改变元素之间的**配对方案**（即块如何合并成 C）。
故 bridge 在全部 945 个配置上**恒等**——这不是估计，是构造。

接口 C 的生成（本实验建模选择，不外推到 S02–S06）
------------------------------------------------
全域 U（100 个状态）上，被评估方有 5 个核心区分（各 20 个状态）。
系统侧粒度 A = 10 个半类（每个半类 10 个状态）。
支架 S 由"把 10 个半类两两配对成 5 个接口块"给出 ⟹ C 取 5 块。
配对方案取遍 10 个半类的全部 5-配对：945 种。

度量
----
- 作用面积：每块 20 个状态（恒定）
- 作用误差率 mis：块内被迫均摊的比例 = 1 − Σ_块 (块内最多数核心类计数) / |U|
- 穿越核心数 split：某核心区分被分进 ≥2 个接口块，则记 1
- 可还原率 recover：由接口块能否唯一确定核心区分

两个必须分开的错位机制
----------------------
- 拆散型：一个核心区分被分到多个接口块（|C| 不变，标量判据看不见）
- 并错型：多个核心区分被并进一个接口块（|C| 塌缩，标量判据看得见但易与
  "分辨率不足"混淆）

诚实边界
--------
* 全部合成数据；构造是特征集合抽象，非真实认知结构。
* 等大设定（|U| = 100、10 个半类、5 个核心区分）；换比例后 4/9 这个数会变，
  本实验只把它当作**该设定下的确切值 + 量级**，不当普适常数。
* 本实验不重算 bridge、不重算 S04 的 8/27，不改 S01–S06 任何读数。
* mis 是对给定划分的作用误差率，不是经验误差率，不能外推为真实评估误差。

用法：python s07_scaffold_to_interface.py
输出：stdout + s07_results.json
"""
import json
import os
from collections import Counter
from fractions import Fraction

N = 100          # 全域状态数
D_CORE = 5       # 被评估方的核心区分数
HALF = 20 // 2   # 每个核心区分切成 2 个半类，每半类 10 个状态

# 核心区分标签
CORE_CLASS = {s: s // (N // D_CORE) for s in range(N)}


def half_states(g: int, h: int) -> frozenset:
    """第 g 个核心区分的第 h 个半类（各 10 个状态）。"""
    start = (N // D_CORE) * g + HALF * h
    return frozenset(range(start, start + HALF))


HALVES = [(g, h) for g in range(D_CORE) for h in (0, 1)]


def all_pairings(items):
    """枚举全部 5-配对。945 种（= 10! / (2^5 · 5!)）。"""
    if not items:
        yield []
        return
    first = items[0]
    rest = items[1:]
    for i in range(len(rest)):
        partner = rest[i]
        remain = rest[:i] + rest[i + 1:]
        for sub in all_pairings(remain):
            yield [(first, partner)] + sub


def build_interface(pairing):
    """配对方案 → 接口 C。每块 = 两个半类的并（20 个状态）。"""
    return [half_states(g1, h1) | half_states(g2, h2)
            for (g1, h1), (g2, h2) in pairing]


def measure(C):
    """作用面积、误差率、穿越核心数、可还原率。"""
    block_of = {s: i for i, b in enumerate(C) for s in b}
    # 穿越：某核心区分被分进 >= 2 个接口块
    split = 0
    for g in range(D_CORE):
        blocks = {block_of[s] for s in range(N) if CORE_CLASS[s] == g}
        if len(blocks) > 1:
            split += 1
    # 作用误差率：每块给一个统一决定，正确者 = 块内最多数核心类
    correct = 0
    for b in C:
        votes = Counter(CORE_CLASS[s] for s in b)
        correct += max(votes.values())
    mis = 1.0 - correct / N
    # 可还原率：由接口块能否唯一确定核心区分
    recover = 0.0
    for b in C:
        cls = {CORE_CLASS[s] for s in b}
        recover += (1.0 / len(cls)) * len(b)
    recover /= N
    area = sum(len(b) for b in C) / len(C)
    return {"nC": len(C), "area": area, "mis": mis,
            "split": split, "recover": recover,
            "mixed_blocks": sum(1 for b in C
                                if len({CORE_CLASS[s] for s in b}) > 1)}


def run() -> dict:
    configs = []
    for pairing in all_pairings(HALVES):
        C = build_interface(pairing)
        row = measure(C)
        row["pairing"] = [[list(a), list(b)] for a, b in pairing]
        configs.append(row)

    mis_values = sorted({round(r["mis"], 6) for r in configs})
    nC_values = sorted({r["nC"] for r in configs})
    area_values = sorted({r["area"] for r in configs})

    mean_mis = sum(r["mis"] for r in configs) / len(configs)
    zero_mis = [r for r in configs if abs(r["mis"]) < 1e-12]

    # 误差率 = 0.1 × 穿越核心数（本设定下二者恰好成正比）
    prop_ok = all(
        abs(r["mis"] - 0.1 * r["split"]) < 1e-12 for r in configs
    )

    # 分布
    dist = Counter(round(r["mis"], 6) for r in configs)
    distribution = [
        {"mis": k, "count": v, "share": v / len(configs),
         "split": round(k * 10)}
        for k, v in sorted(dist.items())
    ]

    pred = {
        "P1_nC_invariant": len(nC_values) == 1,
        "P2_area_invariant": len(area_values) == 1,
        "P3_mis_spans_range": len(mis_values) >= 2
                               and min(mis_values) == 0.0,
        "P4_mis_equals_tenth_split": prop_ok,
        "P5_single_zero_mis": len(zero_mis) == 1,
        "P6_mean_mis_is_four_ninths": abs(mean_mis - 4.0 / 9.0) < 1e-12,
    }

    return {
        "method": "S07：固定支架元素集、变配对方案，检验 bridge（标量）能否标识接口 C",
        "unidirectionality_claim": (
            "S → C 多对一；bridge 只依赖 S 的元素集与两个交集大小，"
            "故 bridge 是比 C 更粗的像，不能反推 C"
        ),
        "bridge_note": (
            "本实验不对 bridge 求值：元素集固定、仅变配对，"
            "bridge 在全部配置上恒等（构造性，非估计）"
        ),
        "setting": {"N": N, "core_distinctions": D_CORE,
                    "halves": len(HALVES), "configs": len(configs)},
        "invariants": {"nC": nC_values, "area": area_values},
        "mis_levels": mis_values,
        "distribution": distribution,
        "mean_mis": mean_mis,
        "mean_mis_fraction": str(Fraction(mean_mis).limit_denominator(1000)),
        "zero_mis_configs": len(zero_mis),
        "predicates": pred,
        "honest_note": (
            "合成数据、等大设定；4/9 只在本设定下确切，换比例会变，"
            "不得当普适常数；mis 是对给定划分的作用误差率，非经验误差率；"
            "本实验不重算 bridge、不改 S01–S06 任何读数"
        ),
    }


def main():
    res = run()
    print(json.dumps({k: v for k, v in res.items()
                      if k not in ("distribution",)}, ensure_ascii=False,
                     indent=2))
    print("\n误差率分布：")
    for row in res["distribution"]:
        print("  mis=%.2f  split=%d  配置数=%4d  占比=%5.1f%%"
              % (row["mis"], row["split"], row["count"],
                 row["share"] * 100))
    return res


if __name__ == "__main__":
    result = main()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "s07_results.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print("saved: s07_results.json")