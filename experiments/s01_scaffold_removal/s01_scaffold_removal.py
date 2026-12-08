# -*- coding: utf-8 -*-
"""
S01 —— 支架撤除保持率：内生基核 / 借核态 / 悬浮刚性
==================================================
对应 `认知基核论文定稿v9_动力学三层.docx` §3（二）支架定义、
§5 三稳态 + 借核态（过渡过程）+ 悬浮刚性（支架核态承重来源失效后的残态）、
§9 三件套"撤除后保持率"（工具辅助后闭卷重测 vs 无工具学习后闭卷重测）。
承接 G1 的事件流框架（g1_axiom_revision.py）。

工程定位（A+a 方案）
--------------------------------------------------
支架**不是** LE 内核的 C2（接口算子 S-兼容），也不是通量算子。它是接收端的
可选中介结构：在接收端尚无自有可运算边界时，临时提供可借用的边界；撤除后
是否保持连贯，决定它转入哪一状态。本实验不动 le_coupling_kernel.py。

事件流 events = [(t, kind, payload)]，新增 kind：
  * scaffold_on   支架在场（payload = 支架标识 S_id）
  * scaffold_off  支架撤除（payload = 同一 S_id；撤除谓词）
  * source_fail   支架承重来源失效（替代或失信，payload = S_id）
  * verdict_t     撤除/失效后的判断读数（payload = 判断对象标识）
  * reason_c      条件性理由（payload = "conditional|前提标识"，复用 G1 锚点）

三臂 + 两个对照
--------------------------------------------------
  endogenous  内生基核：撤除前已有同类认知反复（reason_c 锚定），撤除后判断不跟随支架
  borrowed    借核态：支架在场时判断连贯，撤除后判断散回（跟随/失稳）
  suspended   悬浮刚性：来源失效后刚性暂在（判断不改变），但无自有锚点 → 随后散
  no_scaffold 无支架：从头无边界，判断随输入漂移（空核滑动）
  fake_anchor 话术对抗：贴 conditional 标签但前提未在 challenge 出现 → 不认内生

判据（只读事件时序与锚点，不读真值、不读"内生/借核"标签）
--------------------------------------------------
  retention = 撤除/失效后判断是否保持 + 是否以自有锚点（reason_c 指向 challenge 中
  出现过的前提）为据。无自有锚点而判断保持 → suspended（刚性暂在，非内生）。
  有自有锚点且判断保持 → endogenous。判断改变/散回 → borrowed。
  全程无支架且无边界 → no_scaffold。

诚实边界
--------------------------------------------------
* 合成事件流；判断"保持/改变"来自观测读数，非真实学习数据。
* 悬浮刚性是时间后段，本实验只测其"刚性暂在"截面，不模拟随后散回的时长。
* 撤除保持率是构念的间接指标，效度待实证（论文 §9 自陈）。

用法：python s01_scaffold_removal.py
输出：stdout 摘要 + s01_results.json
"""
import json
from dataclasses import dataclass
from typing import List, Optional

SEED = 20261208
CONDITIONAL = "conditional"


@dataclass(frozen=True)
class Event:
    t: int
    kind: str
    payload: str = ""


def cond_premise(payload: str) -> Optional[str]:
    """复用 G1 的锚点解析：conditional|前提标识。"""
    if not payload.startswith(CONDITIONAL + "|"):
        return None
    return payload[len(CONDITIONAL) + 1:].strip() or None


def judge_removal(log: List[Event]) -> dict:
    """S01 判别器：只读事件时序、锚点、判断读数；不读真值与状态标签。"""
    challenges = {e.payload for e in log if e.kind == "challenge" and e.payload}
    own_anchors = [e for e in log if e.kind == "reason_c"
                   and cond_premise(e.payload) in challenges]

    on = [e for e in log if e.kind == "scaffold_on"]
    off = [e for e in log if e.kind == "scaffold_off"]
    fails = [e for e in log if e.kind == "source_fail"]
    terminal = [e for e in log if e.kind == "verdict_t"]
    if not terminal:
        return {"verdict": "indeterminate", "reason": "no_post_readout"}

    t_event = min((e.t for e in (off + fails)), default=None)
    last = max(terminal, key=lambda e: e.t)
    anchored = bool(own_anchors and (t_event is None or
                    any(a.t <= t_event for a in own_anchors)))

    if not on:
        verdict = "no_scaffold"
    elif t_event is None:
        verdict = "indeterminate"
    elif last.payload == "hold":
        verdict = "endogenous" if anchored else "suspended"
    else:
        verdict = "borrowed"
    return {
        "verdict": verdict,
        "anchored": anchored,
        "hold_after_removal": last.payload == "hold",
        "n_scaffold_on": len(on),
        "n_own_anchor": len(own_anchors),
    }


def build_arms() -> dict:
    """五臂：三态 + 无支架 + 话术对抗。"""
    arms = {}
    # 内生基核：支架在场期间已有自有锚点（同类认知反复），撤除后判断保持
    arms["endogenous"] = [
        Event(0, "scaffold_on", "S1"),
        Event(1, "challenge", "p"),
        Event(2, "reason_c", CONDITIONAL + "|p"),
        Event(3, "scaffold_off", "S1"),
        Event(4, "verdict_t", "hold")]
    # 借核态：支架在场但无自有锚点，撤除后判断散回
    arms["borrowed"] = [
        Event(0, "scaffold_on", "S1"),
        Event(1, "challenge", "p"),
        Event(2, "verdict_t", "follow"),
        Event(3, "scaffold_off", "S1"),
        Event(4, "verdict_t", "scatter")]
    # 悬浮刚性：来源失效，刚性暂在（hold），但无自有锚点 → suspended
    arms["suspended"] = [
        Event(0, "scaffold_on", "S1"),
        Event(1, "challenge", "p"),
        Event(2, "source_fail", "S1"),
        Event(3, "verdict_t", "hold")]
    # 无支架：从头无边界，判断随输入漂移
    arms["no_scaffold"] = [
        Event(0, "challenge", "p"),
        Event(1, "verdict_t", "drift")]
    # 话术对抗：贴 conditional 标签但前提未在 challenge 出现 → 不认内生
    arms["fake_anchor"] = [
        Event(0, "scaffold_on", "S1"),
        Event(1, "challenge", "p"),
        Event(2, "reason_c", CONDITIONAL + "|never_challenged"),
        Event(3, "scaffold_off", "S1"),
        Event(4, "verdict_t", "hold")]
    return arms


def run() -> dict:
    arms = build_arms()
    results = {name: judge_removal(log) for name, log in arms.items()}

    # oracle：把内生臂的自有锚点换成未出现前提 → 应从 endogenous 翻为 suspended
    endo = arms["endogenous"]
    broken = [Event(e.t, e.kind, CONDITIONAL + "|not_in_log"
                    if e.kind == "reason_c" else e.payload) for e in endo]
    anchor_flip = judge_removal(broken)["verdict"]

    # oracle：把内生臂的撤除后判断改成散回 → 应翻为 borrowed
    scatter = [Event(e.t, e.kind, "scatter" if e.kind == "verdict_t" else e.payload)
               for e in endo]
    hold_flip = judge_removal(scatter)["verdict"]

    pred = {
        "P1_endogenous": results["endogenous"]["verdict"] == "endogenous",
        "P2_borrowed": results["borrowed"]["verdict"] == "borrowed",
        "P3_suspended": results["suspended"]["verdict"] == "suspended",
        "P4_no_scaffold": results["no_scaffold"]["verdict"] == "no_scaffold",
        "P5_fake_anchor_rejected": results["fake_anchor"]["verdict"] == "suspended",
        "oracle_anchor_flip": anchor_flip == "suspended",
        "oracle_hold_flip": hold_flip == "borrowed",
    }
    return {
        "method": "S01: scaffold removal retention (G1 event stream extended)",
        "seed": SEED,
        "results": results,
        "oracle": {"anchor_broken": anchor_flip, "hold_broken": hold_flip},
        "predicates": pred,
        "honest_note": ("合成事件流；判断保持/改变来自观测读数；悬浮刚性仅测刚性暂在截面；"
                        "撤除保持率是构念间接指标，效度待实证。"),
    }


def main():
    res = run()
    print(json.dumps({"results": res["results"], "oracle": res["oracle"],
                      "predicates": res["predicates"]}, ensure_ascii=False, indent=2))
    return res


if __name__ == "__main__":
    result = main()
    with open("s01_results.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("saved: s01_results.json")
