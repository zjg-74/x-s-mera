#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""S05 —— b 取值全域验证：结构性测试

对应 experiments/s05_b_range/s05_b_range.py、S04 解析式、v1.6.64。

锁的结构预言：
  * b = k/(2n−k)，端点 0/1 恒可达；b=1/3 当且仅当 n 偶数。
  * 解析式 bridge_max=((1+b)/2)² 在所有可达格点（n=1..50, 1325 点）吻合。
  * 有理数 b 总有整数 (n,k) 构造可达；无理数 b 永不可达。
  * 连续 b 是跨 n 有理格点的闭包，不是纯外推。

不锁：具体格点列表、浮点尾数。

诚实边界：大 n 的最优支架=A∪B 是从 S03 小 n 穷举的结构外推。
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "experiments", "s05_b_range"))

import s05_b_range as S  # noqa: E402


def test_all_predicates():
    res = S.run()
    assert all(res["predicates"].values()), res["predicates"]


def test_endpoint_and_parity():
    for n in (2, 3, 4, 5, 6, 7, 8, 10, 20, 50):
        vals = S.reachable_b(n)
        assert vals[0] == 0 and vals[-1] == 1
        from fractions import Fraction
        assert (Fraction(1, 3) in vals) == (n % 2 == 0)


def test_formula_on_all_lattice_points():
    res = S.run()
    assert res["formula_check"]["points_checked"] >= 1000
    assert res["formula_check"]["max_abs_err"] < S.TOL


def test_rational_constructible_irrational_not():
    res = S.run()
    for v in res["rational_construction"].values():
        assert v["verified"], v
    assert res["predicates"]["P4b_irrational_b_never_reachable"]
