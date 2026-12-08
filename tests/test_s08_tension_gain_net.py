#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""S08 —— 张力与净增益：结构性测试

对应 experiments/s08_tension_gain_net/s08_tension_gain_net.py。

锁的结构预言：
  * gain 峰 8/27 @ b=1/3；argmax 不因张力移动（张力只改符号，不改形状）。
  * 每档 τ 有临界 λ*(τ)=(8/27)/τ，λ≥λ* 时 ΔG≤0 对全部 b 成立。
  * λ=1 时只有 τ<8/27 的档可能为正；按 S07 分布仅 21/945 配置为正。
  * 平均情形在 λ=2/3 处恰为零（E[τ]=4/9）。
  * 正区跨度随 λ·τ 单调不增。

不锁：浮点尾数、网格精度。

诚实边界：λ 不可辨识（同尺度相减为建模选择）；τ 以 S07 的 mis 代理结构张力，
只在等大设定下确切。
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "experiments", "s08_tension_gain_net"))

import s08_tension_gain_net as S08  # noqa: E402


def test_all_predicates():
    res = S08.run()
    assert all(res["predicates"].values()), res["predicates"]


def test_peak_is_exactly_8_27_at_one_third():
    assert abs(S08.gain(1.0 / 3.0) - 8.0 / 27.0) < 1e-15
    # 峰点两侧都不得更高
    assert S08.gain(1.0 / 3.0) >= S08.gain(0.3)
    assert S08.gain(1.0 / 3.0) >= S08.gain(0.37)


def test_argmax_does_not_move_with_tension():
    """张力是减常数，故最优重叠位置恒在 1/3。"""
    grid = [i / 2000.0 for i in range(2001)]
    for lam in (0.5, 1.0, 2.0):
        for tau in (0.2, 0.4):
            bmax = max(grid, key=lambda b: S08.net(b, lam, tau))
            assert abs(bmax - 1.0 / 3.0) < 2e-3


def test_lambda_star_zeroes_the_peak():
    """λ=λ*(τ) 时峰点净贡献恰为 0；抬高一成则峰点转负。"""
    for tau in (0.2, 0.3, 0.4, 0.5):
        ls = (8.0 / 27.0) / tau
        assert abs(S08.net(1.0 / 3.0, ls, tau)) < 1e-12
        assert S08.net(1.0 / 3.0, ls * 1.1, tau) < 0.0


def test_lambda_one_leaves_only_low_tension_positive():
    res = S08.run()
    row = [r for r in res["surface"] if abs(r["lambda"] - 1.0) < 1e-12][0]
    assert row["tau=0.5"]["sign"] == "neg"
    assert row["tau=0.4"]["sign"] == "neg"
    assert row["tau=0.3"]["sign"] == "neg"      # 0.2963 − 0.3 < 0，临界极近
    assert row["tau=0.2"]["sign"] == "pos_partial"
    # τ=0.2 的正区上界约 0.734
    lo, hi = row["tau=0.2"]["pos_interval"]
    assert 0.73 < hi < 0.74


def test_lambda_one_positive_share_is_21_of_945():
    res = S08.run()
    m = [r for r in res["mean_case"] if abs(r["lambda"] - 1.0) < 1e-12][0]
    assert m["positive_configs"] == 21
    assert res["tau_source"]["configs"] == 945
    assert m["sign"] == "neg"


def test_mean_is_exactly_zero_at_two_thirds():
    res = S08.run()
    m = [r for r in res["mean_case"]
         if abs(r["lambda"] - 8.0 / 27.0 / (4.0 / 9.0)) < 1e-9][0]
    assert m["sign"] == "zero"
    assert abs(m["mean_net_at_b_peak"]) < 1e-12


def test_tau_source_is_s07_distribution():
    res = S08.run()
    src = res["tau_source"]
    assert src["configs"] == 945
    assert sum(src["counts"].values()) == 945
    assert abs(src["mean_tau"] - 4.0 / 9.0) < 1e-12
    assert src["levels"] == [0.0, 0.2, 0.3, 0.4, 0.5]


def test_positive_span_monotone_in_level():
    res = S08.run()
    for row in res["surface"]:
        spans = [row[f"tau={t}"]["pos_span"] for t in S08.TAUS]
        assert all(spans[i + 1] <= spans[i] + 1e-12 for i in range(len(spans) - 1))