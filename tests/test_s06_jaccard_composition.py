#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""S06 —— Jaccard 中继串联复合律：结构性测试

对应 experiments/s06_jaccard_composition/s06_jaccard_composition.py、
relay_chain.py 的调和律辖域澄清、v1.6.66。

锁的结构预言：
  * Jaccard 串联不唯一（同 p,q 多端到端值）——无闭式。
  * 调和律既非下界也非上界；乘积律非下界。
  * 具体反例 p=q=0.5：J(A,B) 可达 [0,1] 全区间，调和 0.25 落中间。
  * 不修改 relay_chain.py——调和律是电导串联物理，另一辖域。

不锁：桶数量、非唯一比例的具体数值（依赖 |U| 枚举）。

诚实边界：有限全域枚举非无限域闭式；计算证据非解析证明。
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "experiments", "s06_jaccard_composition"))

import s06_jaccard_composition as S  # noqa: E402


def test_all_predicates():
    res = S.run()
    assert all(res["predicates"].values()), res["predicates"]


def test_nonuniquenessAnd_no_closed_form():
    res = S.run()
    assert res["nonunique_buckets"] > 0
    assert res["nonunique_fraction"] > 0.5


def test_harmonic_neither_bound():
    res = S.run()
    chk = res["harmonic_bound_check"]
    assert chk["violates_lower"] > 0 and chk["violates_upper"] > 0


def test_concrete_counterexample():
    """p=q=0.5 端到端扫全区间——调和与乘积都不约束。"""
    U = frozenset(range(8))
    A = frozenset(range(4))
    half = S.reachable_range(A, U, 0.5, 0.5)
    assert half["min"] == 0.0 and half["max"] == 1.0
    assert S.harmonic(0.5, 0.5) == 0.25
    assert half["min"] < 0.25 < half["max"]
