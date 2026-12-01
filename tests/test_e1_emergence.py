#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""E1 —— 涌现（结构跃迁）判别程序：结构性测试

对应 experiments/e1_emergence_discriminator/e1_emergence.py、
34-v3.4-six-articles-v2.md 第六篇第十一节【缺口】、35 号 §8 证据总账、v1.6.57。

锁的结构预言（调底层函数，不写文件）：
  * 三条件合取：emergence 臂真，其余四臂（routine / novel_only /
    composable_not_novel / no_oscillation）全假——每臂被恰好一个条件挡住。
  * C_pre 有牙：无震荡段（单调直落）⟹ 不判涌现。
  * C_new 有牙：旧库宏、旧库可组合宏 ⟹ 不过（新层级判据排除常规收敛与组合）。
  * C_xfer 有牙：跨领域缺关键槽 ⟹ 不过（可迁移判据排除局部新增）。
  * 条件独立性：各判据单测，不依赖完整臂（防止合取被写成恒真/恒假）。

不锁：具体 sigma 数值（0.667/1.0 等是建模选择的读数）、阈值具体值。

诚实边界：手工构造的五臂是判据执行的单元测试，不是判别力的经验检验
（后者需真实数据，属 P4）。结论限定在"程序可执行且能筛结构性反例"。
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "experiments", "e1_emergence_discriminator"))

import e1_emergence as E  # noqa: E402


def test_three_conditions_conjunction():
    """五臂中只有 emergence 判涌现；四个反例各被一个条件挡住。"""
    arms = E.run()["summary"]["arms"]
    assert arms["emergence"]["emergence"] is True, arms["emergence"]
    for name in ("routine", "novel_only", "composable_not_novel", "no_oscillation"):
        assert arms[name]["emergence"] is False, (name, arms[name])


def test_c_pre_has_teeth():
    """无震荡驻留段 ⟹ C_pre 不过，即便新宏且可迁移。"""
    assert E.c_pre([1, 1, 1, 1]) is False
    assert E.c_pre([1, 3, 2, 1]) is True
    assert E.c_pre([1, 2, 1]) is False   # 长度 1 的 r>=2 段不算驻留


def test_c_new_excludes_old_and_composable():
    """旧库宏与旧库可组合宏都不是新层级。"""
    k_old = E.build_k_old()
    assert E.c_new(k_old[0], k_old) is False
    composable = E.Macro("M_comp", ((("a", "b"), 2), (("c",), 1)))
    assert E.c_new(composable, k_old) is False
    # 含旧库没有的特征 ⟹ 新层级
    novel = E.Macro("M_novel", ((("a", "b", "d"), 3),))
    assert E.c_new(novel, k_old) is True


def test_c_xfer_requires_cross_domain_cashing():
    """可迁移判据：同构映射到领域 B 后关键槽缺失 ⟹ 不过。"""
    novel = E.Macro("M_novel", ((("a", "b", "d"), 3),))
    assert E.c_xfer(novel, {"p": 2, "q": 2, "r": 2, "s": 0}) is False
    assert E.c_xfer(novel, {"p": 2, "q": 2, "r": 2, "s": 2}) is True


def test_predicates_all_hold():
    """五个结构断言全部成立（判据执行的完整自检）。"""
    pred = E.run()["summary"]["predicates"]
    assert all(pred.values()), pred
