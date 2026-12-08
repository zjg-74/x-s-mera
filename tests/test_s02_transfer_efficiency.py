#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""S02 —— 支架与接口能量传递率：结构性测试

对应 experiments/s02_transfer_efficiency/s02_transfer_efficiency.py、
认知基核论文动力学层（能量中性/结构非中性/传递率由结构决定）、v1.6.60。

锁的结构预言（调底层函数，不写文件）：
  * 基础效率由两端结构 Jaccard 决定；匹配支架提高效率；撤除回落到基础值。
  * 反例（防恒真）：不匹配支架不得提高效率（bridge 取乘积，任一端为零即失效）。
  * 不可通约：两端结构不相交 → 效率近零（接口盲区的极限）。
  * 主次关系由 energy_from 事件判定，不硬编码。
  * 零结果登记：Jaccard 对称，交换主次不改变效率数值——主次决定方向不决定效率。

不锁：具体效率数值（0.6/0.825 是 Jaccard 建模选择读数）。

诚实边界：Jaccard/bridge 是建模选择非经验标定；结构是特征集合抽象。
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "experiments", "s02_transfer_efficiency"))

import s02_transfer_efficiency as S  # noqa: E402


def test_all_predicates_and_direction():
    res = S.run()
    assert all(res["predicates"].values()), res["predicates"]
    assert res["roles"] == {"active": "A", "passive": "B"}


def test_matched_scaffold_raises_and_removal_returns():
    A = S.System("A", frozenset({"a", "b", "c", "d"}))
    B = S.System("B", frozenset({"b", "c", "d", "e"}))
    Sm = S.System("Sm", frozenset({"b", "c", "d"}))
    base = S.transfer_efficiency(A, B)
    with_s = S.transfer_efficiency(A, B, Sm)
    after = S.transfer_efficiency(A, B)
    assert with_s["eta"] > base["eta"]
    assert abs(after["eta"] - base["eta"]) < S.EPS
    assert with_s["bridge"] > 0.0


def test_mismatched_scaffold_has_no_teeth():
    """反例：支架只接一端 → bridge 乘积为零 → 效率不提高。"""
    A = S.System("A", frozenset({"a", "b", "c", "d"}))
    B = S.System("B", frozenset({"b", "c", "d", "e"}))
    bad = S.System("bad", frozenset({"x", "y", "z", "a"}))  # 只接 A（共享 a），与 B 无交集
    base = S.transfer_efficiency(A, B)
    with_bad = S.transfer_efficiency(A, B, bad)
    assert S.jaccard(A.structure, bad.structure) > 0.0   # 确实接到主动端
    assert S.jaccard(B.structure, bad.structure) == 0.0  # 但接不到被动端
    assert with_bad["bridge"] == 0.0
    assert abs(with_bad["eta"] - base["eta"]) < 1e-12


def test_incommensurable_and_zero_result():
    """不可通约 → 效率零；主次交换不改变效率（诚实零结果）。"""
    A = S.System("A", frozenset({"a", "b"}))
    Z = S.System("Z", frozenset({"x", "y"}))
    assert S.transfer_efficiency(A, Z)["eta"] == 0.0
    assert S.jaccard(A.structure, Z.structure) == 0.0
    # Jaccard 对称：交换主次后效率相同（登记为零结果，不粉饰为主次 load-bearing）
    assert S.jaccard(A.structure, Z.structure) == S.jaccard(Z.structure, A.structure)
