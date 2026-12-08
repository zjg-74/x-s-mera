#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""S03 —— 支架增益曲线（倒 U 极值）：结构性测试

对应 experiments/s03_gain_curve/s03_gain_curve.py、S02 用户猜想（2026-12-08）、v1.6.62。

锁的结构预言（调底层函数，不写文件）：
  * Q1 低端受限：base=0 的增益显著小于峰值（不能直接一直增加）。
  * Q2 单峰函数：gain_max(base) 先升后降，峰为内点。
  * Q3 有最值：峰不在端点；base→1 时增益归零。
  * Q4 跨 n（4..8）结构结论稳定。
  * Q5 离散峰位随 n 变——v1.6.63 更正：这是离散采样效应，连续极大恒在 1/3（S04）。

不锁：峰的具体 base/gain 数值、曲线逐点读数。

诚实边界：S02 模型内数学性质；gain_max 是穷举上界非真实支架可达；
等大集合设定，不等大不外推。
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "experiments", "s03_gain_curve"))

import s03_gain_curve as S  # noqa: E402


def test_all_five_hypotheses():
    res = S.run()
    assert all(res["hypotheses"].values()), res["hypotheses"]


def test_low_end_bounded_and_high_end_zero():
    curve = S.sweep(6)
    assert curve[0]["base"] == 0.0
    assert curve[0]["gain_max"] < max(r["gain_max"] for r in curve)
    assert abs(curve[-1]["gain_max"]) < S.EPS   # base=1 → 增益零


def test_unimodal_shape():
    """峰前非降、峰后非升。"""
    gains = [r["gain_max"] for r in S.sweep(6)]
    peak = max(range(len(gains)), key=lambda i: gains[i])
    assert 0 < peak < len(gains) - 1
    assert all(gains[i] <= gains[i + 1] + S.EPS for i in range(peak))
    assert all(gains[i] >= gains[i + 1] - S.EPS for i in range(peak, len(gains) - 1))


def test_peak_position_drifts_across_n():
    """离散峰位随 n 变——是采样效应，非连续模型性质（S04 已解析证明峰恒在 1/3）。"""
    res = S.run()
    bases = {r["peak_base"] for r in res["robustness_across_n"]}
    assert len(bases) > 1, bases
    assert all(r["all_q"] for r in res["robustness_across_n"])
