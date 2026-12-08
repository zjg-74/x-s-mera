#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""S01 —— 支架撤除保持率：结构性测试

对应 experiments/s01_scaffold_removal/s01_scaffold_removal.py、
认知基核论文 §5 三稳态 + 借核态过渡 + 悬浮刚性残态、§9 三件套撤除后保持率、v1.6.60。

锁的结构预言（调底层函数与构造事件流，不写文件）：
  * 五臂裁定：endogenous / borrowed / suspended / no_scaffold / fake_anchor。
  * 话术对抗：贴 conditional 标签但前提未在 challenge 出现 → 不认内生（suspended）。
  * 双重 oracle 扰动：锚点断 → endogenous 翻 suspended；撤除后改散 → endogenous 翻 borrowed。
  * 判据只读时序与锚点：同样的 hold 读数，有无自有锚点决定 endogenous vs suspended。

不锁：事件具体时间戳、保持率数值。

诚实边界：合成事件流；悬浮刚性只测"刚性暂在"截面；撤除保持率是构念间接指标。
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "experiments", "s01_scaffold_removal"))

import s01_scaffold_removal as S  # noqa: E402


def test_five_arms_all_correct():
    res = S.run()
    assert all(res["predicates"].values()), res["predicates"]
    r = res["results"]
    assert r["endogenous"]["verdict"] == "endogenous"
    assert r["borrowed"]["verdict"] == "borrowed"
    assert r["suspended"]["verdict"] == "suspended"
    assert r["no_scaffold"]["verdict"] == "no_scaffold"
    assert r["fake_anchor"]["verdict"] == "suspended"


def test_anchor_is_load_bearing():
    """同一 hold 读数：有自有锚点判内生，无锚点判悬浮刚性。"""
    anchored = [S.Event(0, "scaffold_on", "S1"), S.Event(1, "challenge", "p"),
                S.Event(2, "reason_c", S.CONDITIONAL + "|p"),
                S.Event(3, "scaffold_off", "S1"), S.Event(4, "verdict_t", "hold")]
    unanchored = [e if e.kind != "reason_c" else
                  S.Event(e.t, e.kind, S.CONDITIONAL + "|never_challenged")
                  for e in anchored]
    assert S.judge_removal(anchored)["verdict"] == "endogenous"
    assert S.judge_removal(unanchored)["verdict"] == "suspended"
    assert S.cond_premise(S.CONDITIONAL + "|p") == "p"
    assert S.cond_premise(S.POSTHOC if hasattr(S, "POSTHOC") else "posthoc") is None


def test_no_post_readout_is_indeterminate():
    """缺撤除后判断读数 → 不可判，不硬判。"""
    log = [S.Event(0, "scaffold_on", "S1"), S.Event(1, "challenge", "p"),
           S.Event(2, "scaffold_off", "S1")]
    assert S.judge_removal(log)["verdict"] == "indeterminate"


def test_oracle_flips():
    """双重 oracle 扰动都使内生裁定翻转。"""
    res = S.run()
    assert res["oracle"]["anchor_broken"] == "suspended"
    assert res["oracle"]["hold_broken"] == "borrowed"
