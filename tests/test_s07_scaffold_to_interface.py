#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""S07 —— 支架到接口的单向性：结构性测试

对应 experiments/s07_scaffold_to_interface/s07_scaffold_to_interface.py、
用户 2026-12-08 单一向读法设定。

锁的结构预言：
  * S → C 多对一：固定支架元素集、只变配对方案，bridge 恒等而接口分块不同。
  * |C| 与作用面积对配对方案不变量（恒 5 块、每块 20 状态）。
  * 作用误差率跨越区间，下确界 0；945 个配置中恰 1 个零误差。
  * 误差率 = 0.1 × 穿越核心数；平均误差率恰为 4/9。

不锁：浮点尾数、配对枚举顺序。

诚实边界：合成数据、等大设定；4/9 只在该设定下确切，非普适常数；
本实验不重算 bridge，不改 S01–S06 任何读数。
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "experiments", "s07_scaffold_to_interface"))

import s07_scaffold_to_interface as S07  # noqa: E402


def test_all_predicates():
    res = S07.run()
    assert all(res["predicates"].values()), res["predicates"]


def test_config_count_is_945():
    """10 个半类的 5-配对总数 = 10!/(2^5·5!) = 945。"""
    assert S07.run()["setting"]["configs"] == 945


def test_interface_size_and_area_invariant():
    """配对方案不改变块数与作用面积——故标量维度上完全不可区分。"""
    res = S07.run()
    assert res["invariants"]["nC"] == [5]
    assert res["invariants"]["area"] == [20.0]


def test_mis_spans_and_single_zero():
    res = S07.run()
    levels = res["mis_levels"]
    assert levels[0] == 0.0
    assert max(levels) == 0.5
    assert res["zero_mis_configs"] == 1


def test_mis_proportional_to_split():
    """本设定下误差率恰为穿越核心数的 1/10。"""
    assert S07.run()["predicates"]["P4_mis_equals_tenth_split"]


def test_mean_mis_exactly_four_ninths():
    res = S07.run()
    assert res["mean_mis_fraction"] == "4/9"
    assert abs(res["mean_mis"] - 4.0 / 9.0) < 1e-12


def test_distribution_sums_to_total():
    res = S07.run()
    assert sum(r["count"] for r in res["distribution"]) == res["setting"]["configs"]
    assert all(0.0 <= r["share"] <= 1.0 for r in res["distribution"])


def test_aligned_pairing_is_zero_mis():
    """同核心区分内的配对给出零误差；跨核心配对给出正误差。"""
    aligned = [((g, 0), (g, 1)) for g in range(S07.D_CORE)]
    mis_aligned = S07.measure(S07.build_interface(aligned))["mis"]
    assert abs(mis_aligned) < 1e-12

    crossed = [((g, 0), ((g + 1) % S07.D_CORE, 1)) for g in range(S07.D_CORE)]
    mis_crossed = S07.measure(S07.build_interface(crossed))["mis"]
    assert mis_crossed > 0.0
    # 两者 |C| 与面积完全相同 —— 标量判据无法区分
    m_a = S07.measure(S07.build_interface(aligned))
    m_c = S07.measure(S07.build_interface(crossed))
    assert m_a["nC"] == m_c["nC"] and m_a["area"] == m_c["area"]
    assert m_a["mis"] != m_c["mis"]