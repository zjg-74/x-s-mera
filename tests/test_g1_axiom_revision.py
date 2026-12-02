#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""G1 —— 公理修订时序判别：结构性测试

对应 experiments/g1_axiom_revision/g1_axiom_revision.py、
认知基核论文 §9（三）可证伪性设计、§5（三）元认知核、§6 两类病理、v1.6.58。

锁的结构预言（调底层函数与构造事件流，不写文件）：
  * 元层重构 vs 对象层穿透：条件性理由先于变更 → meta_reform；
    事后合理化 / 无理由 / 理由在后 → object_penetration。
  * 边界功能：条件性理由在先 + 拒斥、X 不变 → boundary_hold。
  * 诚实边界：拒斥但无条件性理由 → indeterminate（不硬判伪核刚性/默会基核）。
  * 对象层不变量：S 在 X 上推演不改 X（公理层不可内生改写）。
  * 话术对抗：贴 conditional 标签但前提未在 challenge 出现 → object_penetration。
  * 三重 oracle 扰动（时序/标签/锚点）都使 meta_reform 翻转。

不锁：tau_revise 的具体数值、事件的具体时间戳。

诚实边界：合成事件流；reason 类型来自独立编码者标注契约；判别器不读内容真伪、
不读真值。τ 只作描述性读数，不作判据。
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "experiments", "g1_axiom_revision"))

import g1_axiom_revision as G  # noqa: E402


def test_all_seven_arms_and_predicates():
    """七臂裁定与全部结构断言。"""
    res = G.run()
    assert all(res["predicates"].values()), res["predicates"]
    assert res["results"]["meta_reform"]["verdict"] == "meta_reform"
    assert res["results"]["drift_posthoc"]["verdict"] == "object_penetration"
    assert res["results"]["drift_bare"]["verdict"] == "object_penetration"
    assert res["results"]["boundary_hold"]["verdict"] == "boundary_hold"
    assert res["results"]["opaque_rigid"]["verdict"] == "indeterminate"
    assert res["results"]["fake_label"]["verdict"] == "object_penetration"


def test_timing_is_the_criterion_not_content():
    """时序即判据：理由先于变更 vs 后于变更，标签相同、裁定相反。"""
    before = [G.Event(0, "challenge", "p"),
              G.Event(1, "reason", G.CONDITIONAL + "|p"),
              G.Event(2, "change", "new")]
    after = [G.Event(0, "challenge", "p"),
             G.Event(1, "change", "new"),
             G.Event(2, "reason", G.CONDITIONAL + "|p")]
    assert G.judge_revision(before)["verdict"] == "meta_reform"
    assert G.judge_revision(after)["verdict"] == "object_penetration"


def test_multisource_anchor_has_teeth():
    """多源锚点：前提标识未在 challenge 出现过 → 条件性理由无效。"""
    anchored = [G.Event(0, "challenge", "p"),
                G.Event(1, "reason", G.CONDITIONAL + "|p"),
                G.Event(2, "change", "new")]
    unanchored = [G.Event(0, "challenge", "p"),
                  G.Event(1, "reason", G.CONDITIONAL + "|other"),
                  G.Event(2, "change", "new")]
    assert G.judge_revision(anchored)["verdict"] == "meta_reform"
    assert G.judge_revision(unanchored)["verdict"] == "object_penetration"
    assert G.cond_premise(G.CONDITIONAL + "|p") == "p"
    assert G.cond_premise(G.POSTHOC) is None


def test_axiom_invariant_under_S():
    """对象层不变量：S 推演任意步，X 不变，日志无 change。"""
    s = G.AxiomSystem(G.X_INIT, [])
    s.apply_S(steps=10)
    assert s.X == G.X_INIT
    assert not any(e.kind == "change" for e in s.log)
    assert G.judge_revision(s.log)["verdict"] == "indeterminate"


def test_indeterminate_is_not_failure():
    """诚实边界：拒斥无条件性理由 → indeterminate，不硬判伪核刚性。"""
    s = G.AxiomSystem(G.X_INIT, [])
    s.log = [G.Event(0, "challenge", "p"), G.Event(1, "reject")]
    v = G.judge_revision(s.log)
    assert v["verdict"] == "indeterminate"
    assert v["n_change"] == 0
