#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""S04 —— 支架增益解析式：结构性测试

对应 experiments/s04_analytic_gain/s04_analytic_gain.py、S04 用户猜想、v1.6.65。

锁的结构预言：
  * 集合论推导链：u=2n−c（容斥）→ b=c/u（交/并）→ bridge=(n/u)²
    → n/u=(1+b)/2（n 消掉）→ gain=(1−b)(1+b)²/4。
  * 495 个 (n,c) 点上容斥恒等式、n/u 恒等式、bridge 两算法一致。
  * 解析式 gain_max(b) = (1−b)(1+b)²/4 逐点吻合 S03 穷举（多 n）。
  * 唯一内点极大：g'(1/3)=0、g''(1/3)<0、g(1/3)=8/27。
  * 离散峰 = 距 1/3 最近格点——更正 S03"峰位漂移"的误读。

不锁：浮点尾数。

诚实边界：依赖 Jaccard/乘积/等大/最优支架=A∪B 建模选择；8/27 非经验常数。
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "experiments", "s04_analytic_gain"))

import s04_analytic_gain as A  # noqa: E402


def test_all_predicates():
    res = A.run()
    assert all(res["predicates"].values()), res["predicates"]


def test_set_theoretic_derivation():
    """容斥 + Jaccard + 支架=A∪B 三步集合事实的恒等式全验证。"""
    res = A.run()
    chk = res["set_theoretic_check"]
    assert chk["points"] >= 400 and chk["union_identity_all_ok"]
    assert chk["max_identity_err"] < A.TOL
    assert chk["max_bridge_err"] < A.TOL
    # 直接调集合基元：n/u 恒等式与 bridge 两算法一致
    for n in (2, 5, 10, 20):
        for c in (0, 1, n // 2, n):
            lhs, rhs = A.n_over_u_identity(n, c)
            assert abs(lhs - rhs) < A.TOL
            b = A.jaccard_from_cu(c, A.union_card(n, c))
            assert abs(A.set_bridge(n, c) - ((1.0 + b) / 2.0) ** 2) < A.TOL


def test_formula_matches_exhaustive():
    for fit in A.run()["fits"]:
        assert fit["fits"] and fit["max_abs_err"] < A.TOL, fit


def test_peak_exact():
    assert abs(A.analytic_gain(1.0 / 3.0) - 8.0 / 27.0) < A.TOL
    assert abs(A.derivative(1.0 / 3.0)) < A.TOL
    assert A.second_derivative(1.0 / 3.0) < 0


def test_discrete_peak_is_nearest_grid():
    """更正 S03：'峰位漂移'= 离散取最近格点，非模型性质。"""
    for g in A.run()["discrete_grid"]:
        assert g["coincide"], g
