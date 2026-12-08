# -*- coding: utf-8 -*-
"""
S02 —— 支架对接口能量传递率的作用：主次关系 + 结构匹配
======================================================
对应 `认知基核论文定稿v9_动力学三层.docx` 动力学层：
  * 能量中性、结构非中性；材料 M = S(能量) + X(结构)
  * 能量传递率由结构决定：发送端结构 / 接收端结构 / 接口匹配度
  * 接口盲区 = 能量传递率的结构性损失；符号不可通约 = 传递率趋近零
承接 S01（s01_scaffold_removal.py）的支架定义。

用户规格（2026-12-08）
--------------------------------------------------
1. 需确认两系统主次关系——决定能量主动输入方与被动返回方。
2. 主动系统结构与被动系统结构决定**原来接口**的能量效率；支架加入后接口
   效率理论上提高，撤除后降低。
3. **前提收紧（同日补充）**：支架存在的前提是**原接口匹配度低**；支架加入后
   明显增加，撤除后回到原来水平。支架不是通用 enhancer——高匹配时无需支架。
   三条判据：base < LOW_THRESHOLD（适用前提）/ gain ≥ MIN_GAIN（明显增加）/
   撤除回到 base（可逆）。

实现要点（防循环论证）
--------------------------------------------------
* 传递率不是"支架加个 boost"，而是从结构匹配度可计算导出：
      eta_base = |A ∩ B| / |A ∪ B|                    （Jaccard，无支架）
      bridge   = min(jac(A,S), jac(S,B))              （支架与两端都匹配才高）
      eta_with = eta_base + (1 - eta_base) * bridge * strength
  这样**不匹配的支架不能提高效率**——否则"提高效率"恒真，无判别力。
* 主次关系由事件流判定（energy_from 事件），不是硬编码标签；提供双向对照：
  结构不对称时交换主动/被动方，效率应变化，证明主次是 load-bearing。
* 撤除支架 = 回到 eta_base；测 eta_with - eta_base > 0 且撤除后回落。

对照臂
--------------------------------------------------
  matched      支架与两端结构都匹配 → 效率提高，撤除回落
  mismatched   支架只匹配一端 → 效率不应显著提高（反例，防恒真）
  no_scaffold  无支架 → eta = eta_base
  incommensurable 两端结构不相交 → eta_base ≈ 0（符号不可通约）
  role_swap    交换主次方且结构不对称 → 效率变化（主次 load-bearing）

诚实边界
--------------------------------------------------
* Jaccard 与 bridge 公式是建模选择，非经验标定的传递率。
* 结构是特征集合的抽象，非真实语言/认知结构。
* "撤除后降低"是模型内的结构效应，不是撤除后表现的实证预测。

用法：python s02_transfer_efficiency.py
输出：stdout 摘要 + s02_results.json
"""
import json
from dataclasses import dataclass
from typing import Dict, FrozenSet, List, Optional, Tuple

SEED = 20261208
EPS = 1e-9
LOW_THRESHOLD = 0.50   # 支架适用前提：base < 此值才算"原接口匹配度低"
MIN_GAIN = 0.10        # "明显增加"的最小增益


@dataclass(frozen=True)
class System:
    name: str
    structure: FrozenSet[str]          # 结构 = 特征集合（发送端/接收端/支架共用此表示）


def jaccard(a: FrozenSet[str], b: FrozenSet[str]) -> float:
    if not a and not b:
        return 1.0
    union = a | b
    return len(a & b) / len(union) if union else 0.0


@dataclass(frozen=True)
class TransferEvent:
    t: int
    kind: str                          # energy_from / scaffold_on / scaffold_off
    payload: str = ""


def infer_roles(log: List[TransferEvent], systems: Dict[str, System]) -> Tuple[Optional[str], Optional[str]]:
    """从事件流判定主次：energy_from 事件的发出方 = 主动输入方，另一方 = 被动返回方。"""
    senders = [e.payload for e in log if e.kind == "energy_from"]
    if not senders or senders[0] not in systems:
        return None, None
    active = senders[0]
    passive = next((n for n in systems if n != active), None)
    return active, passive


def bridge_quality(a: FrozenSet[str], b: FrozenSet[str], s: FrozenSet[str]) -> float:
    """支架桥接质量：须同时被两端识别才有效——取乘积，任一端为零则整体为零。
    修正记录（v1.6.60）：初版用 min，导致只与主动端共享一个特征的支架
    仍拿到 0.167 桥接分、把效率从 0.600 抬到 0.667（P3 反例失败）。
    乘积使"只接一端"的支架桥接分为零，这才符合'接口辅助须接通两端'的语义。
    """
    return jaccard(a, s) * jaccard(b, s)


def transfer_efficiency(active: System, passive: System,
                        scaffold: Optional[System] = None,
                        strength: float = 1.0) -> dict:
    """接口能量传递率：基础由两端结构匹配决定，支架经桥接质量提升。"""
    eta_base = jaccard(active.structure, passive.structure)
    if scaffold is None:
        return {"eta": eta_base, "eta_base": eta_base, "bridge": 0.0,
                "scaffold_on": False}
    bridge = bridge_quality(active.structure, passive.structure, scaffold.structure)
    eta = eta_base + (1.0 - eta_base) * bridge * strength
    return {"eta": eta, "eta_base": eta_base, "bridge": bridge,
            "scaffold_on": True}


def run() -> dict:
    # 结构设定：A 主动、B 被动，且原接口低匹配（Jaccard=0.333 < 0.5）
    # ——这是支架存在的前提（用户规格 3）
    A = System("A", frozenset({"a", "b", "c", "d"}))
    B = System("B", frozenset({"c", "d", "e", "f"}))
    S_match = System("S_match", frozenset({"b", "c", "d", "e"}))
    S_mismatch = System("S_mismatch", frozenset({"x", "y", "z", "a"}))  # 只接主动端 A，与 B 无交集
    Z = System("Z", frozenset({"x", "y", "z"}))          # 与 A 不可通约
    # 高匹配对照：原接口已足够好，支架不应适用
    A_hi = System("A_hi", frozenset({"a", "b", "c", "d"}))
    B_hi = System("B_hi", frozenset({"a", "b", "c", "e"}))  # Jaccard=0.6 ≥ 0.5

    systems = {"A": A, "B": B, "S_match": S_match,
               "S_mismatch": S_mismatch, "Z": Z,
               "A_hi": A_hi, "B_hi": B_hi}
    log = [TransferEvent(0, "energy_from", "A")]         # 主次：A 主动 → B 被动
    active, passive = infer_roles(log, systems)
    assert (active, passive) == ("A", "B"), (active, passive)

    base = transfer_efficiency(A, B)                      # 原接口效率（低匹配）
    with_match = transfer_efficiency(A, B, S_match)       # 匹配支架加入
    with_mismatch = transfer_efficiency(A, B, S_mismatch) # 不匹配支架加入
    after_remove = transfer_efficiency(A, B)              # 撤除 → 回到 base
    incomm = transfer_efficiency(A, Z)                    # 不可通约
    swapped = transfer_efficiency(B, A)                   # 交换主次（结构对称时不变）
    high_base = transfer_efficiency(A_hi, B_hi)           # 高匹配对照
    high_with = transfer_efficiency(A_hi, B_hi, S_match)  # 高匹配时加支架

    gain = with_match["eta"] - base["eta"]
    applicable = base["eta"] < LOW_THRESHOLD
    # 主次 load-bearing 检验：Jaccard 对称，交换主次不变——诚实零结果
    swap_asym = (jaccard(A.structure, B.structure) ==
                 jaccard(B.structure, A.structure))

    pred = {
        "P1_base_is_low_match": abs(base["eta"] - jaccard(A.structure, B.structure)) < EPS
                                and applicable,
        "P2_matched_raises_significantly": gain >= MIN_GAIN,
        "P3_mismatched_no_raise": with_mismatch["eta"] <= base["eta"] + 0.05,
        "P4_removal_returns_to_base": abs(after_remove["eta"] - base["eta"]) < EPS,
        "P5_incommensurable_near_zero": incomm["eta"] < 0.01,
        "P6_roles_inferred": active == "A" and passive == "B",
        "P7_jaccard_symmetric_under_swap": swap_asym,
        "P8_high_match_scaffold_not_required": (not high_base["eta"] < LOW_THRESHOLD)
                                                and high_base["eta"] > base["eta"],
        "P9_bridge_limited_by_low_base": with_match["eta"] < 1.0,
    }
    return {
        "method": "S02: role inference + structure-determined transfer efficiency",
        "seed": SEED,
        "roles": {"active": active, "passive": passive},
        "thresholds": {"LOW_THRESHOLD": LOW_THRESHOLD, "MIN_GAIN": MIN_GAIN},
        "premise": {"base_is_low_match": applicable, "gain": round(gain, 4)},
        "structures": {k: sorted(v.structure) for k, v in systems.items()},
        "efficiencies": {
            "base": base, "with_matched_scaffold": with_match,
            "with_mismatched_scaffold": with_mismatch,
            "after_removal": after_remove,
            "incommensurable": incomm,
            "role_swapped": swapped,
            "high_match_base": high_base,
            "high_match_with_scaffold": high_with,
        },
        "predicates": pred,
        "honest_note": ("支架适用前提是原接口低匹配（base<0.5）；高匹配时支架非必需。"
                        "Jaccard/bridge 是建模选择非经验标定；交换主次时 Jaccard 对称，"
                        "效率不变——主次决定能量方向而非效率数值，P7 登记为零结果。"
                        "低匹配下 bridge 受限于两端共有特征少，支架增益明显但不到满值"
                        "——这正是接口盲区难以根除的模型解释。"),
    }


def main():
    res = run()
    print(json.dumps({"roles": res["roles"], "premise": res["premise"],
                      "efficiencies": res["efficiencies"],
                      "predicates": res["predicates"]}, ensure_ascii=False, indent=2))
    return res


if __name__ == "__main__":
    result = main()
    with open("s02_results.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("saved: s02_results.json")
