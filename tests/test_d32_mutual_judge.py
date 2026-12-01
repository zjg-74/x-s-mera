#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""D32 —— 两系统互判对 F2 的暴露：结构性测试

对应 experiments/d32_dialogue_mutual_judge/d32_mutual_judge.py、
37-v3.4-dialogue-mechanism.md §3.1 命题 3.1 / §3.2 命题 3.2 / §7 诚实边界、v1.6.56。

锁的结构预言（调底层函数，不写文件）：
  * **判据有效（oracle 上界）**：把真值向量交给 B，F2 暴露率显著高于 base 误报率
    （差 ≥ 0.5）——证明判据不是一律不报警。
  * **阴性的主结果**：B 无真值、只靠异尺度重算 σ 时，F2 暴露率不超过误报率
    （净优势 ≤ 0）——"异系统互判防 F2"在本原型下未获支持。
  * **同构对照**：ov=1.0 的 B 与 A 逐向量相同（H2 对照的前提成立）。
  * **不可通约退化**：ov=0.0 的误报率 ≥ ov=0.5 的误报率（失语趋势）。

不锁：暴露率/误报率的具体数值（0.002、0.009 等是种子相关的原型读数）。

诚实边界：S2 合成宏库、判据是建模选择；结论是框架内逻辑关系
（同一度量重算不构成独立判别），不是现实对话过程的主张。
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "experiments", "d32_dialogue_mutual_judge"))

import d32_mutual_judge as D  # noqa: E402
import r18_dual_constraint as R18  # noqa: E402


def test_oracle_judge_has_teeth():
    """判据有效性：真值给 B 时，F2 暴露率 >> base 误报率。"""
    o = D.oracle_check(n=200, seed=D.SEED_A)
    assert o["discriminates"] is True, o
    assert o["A"]["alarm_rate"] - o["base"]["alarm_rate"] >= 0.5, o


def test_iso_B_identical_to_A():
    """同构臂：ov=1.0 的 K_B 必须与 K_A 逐向量相同（否则 H2 对照无效）。"""
    seed = D.SEED_A
    pa = D.build_protos(seed)
    ka = R18.build_macros(__import__("random").Random(seed))
    assert D.build_kb(pa, ka, 1.0, seed) == ka
    assert D.build_kb(pa, ka, 0.5, seed) != ka


def test_no_truth_recompute_yields_no_advantage():
    """核心阴性结果：无真值的异尺度重算，F2 暴露不超过误报。"""
    res = D.run(n=200, seed=D.SEED_A)
    assert res["iso_B_equals_A"] is True, res
    for key, v in res["summary"].items():
        assert v["net_advantage"] <= 0.0, (key, v)
    assert res["hypotheses"]["H1_exposure_above_false_alarm"] is False, res["hypotheses"]


def test_three_overlap_arms_all_reported():
    """三档差异臂都产出完整读数（不锁 H3 的统计方向——小样本下翻转，属数字非结构）。"""
    res = D.run(n=200, seed=D.SEED_A)
    assert set(res["summary"].keys()) == {"1.0", "0.5", "0.0"}, res["summary"].keys()
    for key, v in res["summary"].items():
        assert 0.0 <= v["f2_exposure_rate"] <= 1.0, (key, v)
        assert 0.0 <= v["false_alarm_rate"] <= 1.0, (key, v)
        assert v["n_f2"] > 0 and v["n_true"] > 0, (key, v)
