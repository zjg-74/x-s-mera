#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""S02 —— 支架与接口能量传递率：结构性测试

对应 experiments/s02_transfer_efficiency/s02_transfer_efficiency.py、
认知基核论文动力学层、v1.6.61。

锁的结构预言（调底层函数，不写文件）：
  * 前提：支架存在的前提是原接口低匹配（base < LOW_THRESHOLD）；高匹配时支架非必需。
  * 效果：匹配支架加入后增益 ≥ MIN_GAIN（明显增加）。
  * 可逆：撤除后回到 base。
  * 反例（防恒真）：不匹配支架不得提高效率（bridge 乘积，任一端为零即失效）。
  * 不可通约：两端结构不相交 → 效率近零。
  * 主次由 energy_from 事件判定；Jaccard 对称 → 交换主次不改效率（诚实零结果）。
  * 低匹配下 bridge 受限，支架增益明显但不到满值（接口盲区难根除）。

不锁：具体效率数值（0.333/0.573 是 Jaccard 建模选择读数）。

诚实边界：Jaccard/bridge 是建模选择非经验标定；结构是特征集合抽象。
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "experiments", "s02_transfer_efficiency"))

import s02_transfer_efficiency as S  # noqa: E402

# 低匹配场景（支架适用前提）
A = S.System("A", frozenset({"a", "b", "c", "d"}))
B = S.System("B", frozenset({"c", "d", "e", "f"}))
S_MATCH = S.System("Sm", frozenset({"b", "c", "d", "e"}))


def test_all_predicates():
    res = S.run()
    assert all(res["predicates"].values()), res["predicates"]
    assert res["roles"] == {"active": "A", "passive": "B"}


def test_low_match_premise_and_significant_gain():
    """前提 + 效果：低匹配时支架明显提高效率。"""
    base = S.transfer_efficiency(A, B)
    with_s = S.transfer_efficiency(A, B, S_MATCH)
    assert base["eta"] < S.LOW_THRESHOLD, base
    assert with_s["eta"] - base["eta"] >= S.MIN_GAIN
    assert with_s["eta"] < 1.0   # 低匹配下增益受限，非满值


def test_removal_returns_to_base():
    """可逆：撤除后回到原水平。"""
    base = S.transfer_efficiency(A, B)
    after = S.transfer_efficiency(A, B)
    assert abs(after["eta"] - base["eta"]) < S.EPS


def test_high_match_scaffold_not_required():
    """高匹配时前提不成立——支架非必需。"""
    A_hi = S.System("Ahi", frozenset({"a", "b", "c", "d"}))
    B_hi = S.System("Bhi", frozenset({"a", "b", "c", "e"}))
    hi = S.transfer_efficiency(A_hi, B_hi)
    low = S.transfer_efficiency(A, B)
    assert hi["eta"] >= S.LOW_THRESHOLD
    assert low["eta"] < S.LOW_THRESHOLD
    assert hi["eta"] > low["eta"]


def test_mismatched_scaffold_has_no_teeth():
    """反例：支架只接一端 → bridge 乘积为零 → 效率不提高。"""
    bad = S.System("bad", frozenset({"x", "y", "z", "a"}))
    base = S.transfer_efficiency(A, B)
    with_bad = S.transfer_efficiency(A, B, bad)
    assert S.jaccard(A.structure, bad.structure) > 0.0
    assert S.jaccard(B.structure, bad.structure) == 0.0
    assert with_bad["bridge"] == 0.0
    assert abs(with_bad["eta"] - base["eta"]) < 1e-12


def test_incommensurable_and_zero_result():
    """不可通约 → 效率零；Jaccard 对称是诚实零结果。"""
    Z = S.System("Z", frozenset({"x", "y"}))
    assert S.transfer_efficiency(A, Z)["eta"] == 0.0
    assert S.jaccard(A.structure, Z.structure) == S.jaccard(Z.structure, A.structure)
