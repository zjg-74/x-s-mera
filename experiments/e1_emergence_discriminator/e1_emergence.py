# -*- coding: utf-8 -*-
"""
E1 —— 涌现（结构跃迁）判别程序的操作化原型
================================================
对应 `docs/xs-framework/34-v3.4-six-articles-v2.md` 第六篇 §1/§4/第十一节【缺口】、
`35-v3.4-cognitive-dynamics-structure.md` §8 证据总账"涌现的操作化判别【缺口】"、
`01-v3.1-main-dichotomy-macro-loading-trichotomy.md` §7.3 S3（临界跃迁/强涌现）。

缺口原文（34 号第十一节）：
  "涌现的判别没有操作化程序……该标准目前仍是定性判据（新层级、新逻辑、新功能），
   没有类似 R23 之于震荡判别那样的操作化测量程序。"
  "教学篇 §3 给出三维度识别标志：调用条件 / 拆解能力 / 迁移范围"——
   其中"迁移范围"对应第六篇"结构可迁移到内容完全不同的领域"（结构跃迁型宏）。

本程序的操作化（三条件合取，全部只用可观察量）
--------------------------------------------------
  C_pre 前置（非常规收敛）：候选轨迹经历震荡驻留（r≥2 连续段长度≥2），
         不是单调直落。对应第六篇 §1 前置条件 2（可抵达临界驻留区）。
  C_new 新层级：收敛产出宏 M_new 不在旧宏库 K_old 中，且不能由 K_old 中宏的
         槽集合经"并/子集"生成——即新宏的槽结构不可由旧库组合得到。
         （"新层级"的最小可计算代理；非新逻辑/新功能的完整操作化。）
  C_xfer 可迁移：把 M_new 的槽结构按同构映射 (a,b,c)->(p,q,r) 投入**内容完全
         不同的领域**（事实集合全在另一命名空间），sigma 仍 ≥ 加载阈值。
         对应第六篇 §1"全新功能"与教学篇"结构跃迁型：可迁移到内容完全不同的领域"。

三臂对照（防"任何新宏都叫涌现"）
--------------------------------------------------
  routine  常规收敛：收敛到旧库宏          → C_new 不过 → 不判涌现
  novel_only 新增但不可迁移：新宏只在原领域成立 → C_xfer 不过 → 不判涌现
  emergence 三条件全过                    → 判涌现【原型确认】

诚实边界
--------------------------------------------------
* 合成宏库、离散事实；判据是建模选择（阈值声明在常量），非现实认知数据。
* 只操作化"新层级"+"可迁移"两个维度；"新逻辑"未单独操作化（未闭合，登记）。
* C_pre 用"震荡驻留"代理"临界驻留区"，是 34 号 §4 第三阶段的近似，不是 Ψ≈0 的精确实测。
* 本程序给出的是**判别器**（给定轨迹/宏/事实判是否涌现），不是涌现发生率的经验估计。
* 不宣称倒 U 假说的真实数据检验已可执行——那还需要 P4 外部加硬。

用法：python e1_emergence.py
输出：stdout 摘要 + e1_results.json（写在本目录）
"""
import json
import random
from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

SEED = 20261201

# 声明的建模选择（不是拟合结果）
SIGMA_LOAD = 0.5      # 加载阈值（承 R2）
OSC_MIN_LEN = 2       # 震荡驻留段最小长度（承 R23 find_oscillation_segments）
XFER_SIGMA_MIN = 0.5  # 跨领域加载的最低 σ


@dataclass(frozen=True)
class Macro:
    """宏 = 带权槽集合（承 R2 的 Macro.sigma 结构）。"""
    mid: str
    slots: Tuple[Tuple[Tuple[str, ...], int], ...]  # ((feat...), weight)

    def sigma(self, facts: Dict[str, int]) -> float:
        total = sum(w for _, w in self.slots)
        if total == 0:
            return 0.0
        ok = 0.0
        for feats, w in self.slots:
            if all(facts.get(f, 0) >= 1 for f in feats):
                ok += w
        return ok / total

    def feat_set(self) -> Set[str]:
        return {f for feats, _ in self.slots for f in feats}


# ------------------------------------------------------------------- 领域
DOMAIN_A = ("a", "b", "c", "d")
DOMAIN_B = ("p", "q", "r", "s")   # 内容完全不同（命名空间不相交）


def remap(macro: Macro, src: Tuple[str, ...], dst: Tuple[str, ...]) -> Macro:
    """槽结构同构映射：把领域 A 的特征名换成领域 B 的特征名，结构不变。"""
    table = dict(zip(src, dst))
    slots = tuple((tuple(table.get(f, f) for f in feats), w)
                  for feats, w in macro.slots)
    return Macro(macro.mid + "@B", slots)


# ------------------------------------------------------------------- 判据
def c_pre(trajectory: List[int]) -> bool:
    """前置：存在震荡驻留段（连续 r>=2 长度≥OSC_MIN_LEN）。"""
    run = 0
    for r in trajectory:
        run = run + 1 if r >= 2 else 0
        if run >= OSC_MIN_LEN:
            return True
    return False


def c_new(m_new: Macro, k_old: List[Macro]) -> bool:
    """新层级：M_new 不在旧库，且其槽结构不能由旧库宏的并/子集生成。"""
    if any(m_new.slots == m.slots for m in k_old):
        return False
    new_feats = m_new.feat_set()
    # 旧库可达特征并集：任何新特征名都意味着旧库无法生成该结构
    old_feats = set().union(*(m.feat_set() for m in k_old)) if k_old else set()
    if not new_feats.issubset(old_feats):
        return True
    # 特征名都在旧库内：检查整体结构能否由旧库宏的并生成。
    # 两种情况都算"非新层级"：
    #   (a) 新宏的每个槽都落在某一个旧宏的特征集内（子集退化）
    #   (b) 新宏的全部特征可由旧库多个宏的特征并集覆盖（跨宏组合）
    for m in k_old:
        old_slots = m.feat_set()
        if all(set(feats).issubset(old_slots) for feats, _ in m_new.slots):
            return False
    if new_feats.issubset(old_feats):
        return False
    return True


def c_xfer(m_new: Macro, facts_b: Dict[str, int]) -> bool:
    """可迁移：同构映射到内容完全不同的领域 B 后仍能加载。"""
    m_b = remap(m_new, DOMAIN_A, DOMAIN_B)
    return m_b.sigma(facts_b) >= XFER_SIGMA_MIN


def emergence_verdict(trajectory: List[int], m_new: Macro,
                      k_old: List[Macro], facts_b: Dict[str, int]) -> Dict:
    """E1 判别器：三条件合取，返回逐条件读数 + 终判。"""
    p, n, x = c_pre(trajectory), c_new(m_new, k_old), c_xfer(m_new, facts_b)
    return {
        "C_pre": p, "C_new": n, "C_xfer": x,
        "emergence": p and n and x,
        "sigma_B": round(remap(m_new, DOMAIN_A, DOMAIN_B).sigma(facts_b), 3),
    }


# ------------------------------------------------------------------- 三臂
def build_k_old() -> List[Macro]:
    """旧宏库：领域 A 的两个基础宏（a+b 与 c）。"""
    return [Macro("M_old1", ((("a", "b"), 2),)),
            Macro("M_old2", ((("c",), 1),))]


def run() -> Dict:
    k_old = build_k_old()
    rng = random.Random(SEED)

    arms = {}
    # 臂 1：常规收敛——收敛到旧库宏，无震荡驻留
    routine_traj = [1, 1, 1, 1]
    m_routine = k_old[0]
    arms["routine"] = emergence_verdict(
        routine_traj, m_routine, k_old,
        {f: 0 for f in DOMAIN_B})

    # 臂 2：新增但不可迁移——新宏含旧库没有的特征 d（故 C_new 真），
    # 但领域 B 缺 s（d 的映射位），单槽全缺 ⟹ σ_B=0，C_xfer 不过
    novel_macro = Macro("M_novel", ((("a", "b", "d"), 3),))
    novel_traj = [1, 3, 2, 1, 1]   # 有震荡驻留
    arms["novel_only"] = emergence_verdict(
        novel_traj, novel_macro, k_old,
        {"p": 2, "q": 2, "r": 2, "s": 0})

    # 臂 3：真涌现——同样新宏，但领域 B 足额供给 p/q/r（结构跨领域兑现）
    arms["emergence"] = emergence_verdict(
        [1, 3, 2, 2, 1], novel_macro, k_old,
        {"p": 2, "q": 2, "r": 2, "s": 2})

    # 臂 4：反例——有震荡+新宏+跨领域 σ 达标，但新宏结构可由旧库宏生成
    #        （旧库 a+b 与 c 的并集即 a+b+c），故 C_new 应不过
    composable = Macro("M_composable", ((("a", "b"), 2), (("c",), 1)))
    arms["composable_not_novel"] = emergence_verdict(
        [1, 3, 2, 1, 1], composable,
        [Macro("M_old_full", ((("a", "b"), 2), (("c",), 1)))],
        {"p": 2, "q": 2, "r": 2})

    # 臂 5：反例——无震荡驻留（单调直落），即便新宏+可迁移也不判涌现
    arms["no_oscillation"] = emergence_verdict(
        [1, 1, 1, 1], novel_macro, k_old,
        {"p": 2, "q": 2, "r": 2, "s": 2})

    summary = {
        "arms": arms,
        "predicates": {
            "C_pre_excludes_no_oscillation": arms["no_oscillation"]["C_pre"] is False,
            "C_new_excludes_routine": arms["routine"]["C_new"] is False,
            "C_new_excludes_composable": arms["composable_not_novel"]["C_new"] is False,
            "C_xfer_excludes_novel_only": arms["novel_only"]["C_xfer"] is False,
            "emergence_only_true_arm": (
                arms["emergence"]["emergence"] is True
                and all(v["emergence"] is False for k, v in arms.items()
                        if k != "emergence")
            ),
        },
    }
    return {"method": "E1: R2 macro structure + three-condition emergence verdict",
            "seed": SEED, "thresholds": {"SIGMA_LOAD": SIGMA_LOAD,
                                         "OSC_MIN_LEN": OSC_MIN_LEN,
                                         "XFER_SIGMA_MIN": XFER_SIGMA_MIN},
            "summary": summary}


def main():
    res = run()
    print(json.dumps(res["summary"], ensure_ascii=False, indent=2))
    return res


if __name__ == "__main__":
    result = main()
    with open("e1_results.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("saved: e1_results.json")
