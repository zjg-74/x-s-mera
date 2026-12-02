# -*- coding: utf-8 -*-
"""
G1 —— 公理修订的时序判别：元层重构 vs 对象层穿透
================================================
对应 `认知基核论文定稿.docx` §9（三）可证伪性设计、§5（三）元认知核再沉淀、
§6 两种病理（空核滑动 / 伪核刚性）、§7（三）教育引导 vs 信徒设定判据。
与 x-s-mera 的 X/S 公理系统对接：X = 事实公理（象侧），S = 运算公理（运算侧），
元层 M 持有 X 的标定权（修订权），对象层 S 不得内生改写 X。

理论前提（用户 2026-12-02 澄清，本程序按此实现）
--------------------------------------------------
* 认知基核**具备公理性质**——它在系统内是推演的不改写起点；论文改用"基核"
  称呼是叙述策略（减少说明），不是本体论否定。
* 公理不可改写是**系统内性质**，不是跨时间绝对性质。数学基核也会变（欧氏→非欧、
  朴素集合论→ZFC），只是修订时间常数 τ 长；认知基核 τ 短、更易被修改。
* 因此"可重构"不是把公理层做成可变的软对象，而是**修订权放在元层 M**：
  对象层 S 在 X 上推演，X 在对象层保持刚性；M 经条件性理由（高阶反思）修订 X。

判别对象与判据（严格照 §9（三））
--------------------------------------------------
事件流 events = [(t, kind, payload)]，kind ∈ {challenge, reason, change, reject, infer}
  * challenge  外部输入与 X 边界冲突
  * reason     理由表述：payload = "conditional|前提标识"（条件性："因 Y 不再成立..."，
                         Y 须在事件流里作为被否证前提出现过——多源核查锚点）
                         或 "posthoc"（事后合理化："我一直都这么想"/"大家都这么说"）
  * change     X 的变更（公理被改写）
  * reject     拒斥越界输入（X 不变）

裁定：
  * 元层重构（meta_reform）：change 存在，且有 conditional reason 的 t ≤ change 的 t
    —— 理由先于或与变更同时出现（§9（三）重构成长）
  * 对象层穿透（object_penetration）：change 存在，但无 reason / 只有 posthoc /
    reason 在 change 之后 —— 公理层被外部输入直接穿透（§9（三）被动漂移 =
    生成器层面的 F2）
  * 边界守住（boundary_hold）：无 change，有 reject，且有 conditional reason 在先
    —— 基核边界功能生效（§4（二）、§9（二）元标定行为指征）
  * 不可判（indeterminate）：无 change，有 reject，但无 conditional reason
    —— 无法区分伪核刚性（外部锁定）与默会型基核（语言不可表述）
    **这是诚实边界，不硬判**：论文 §9（三）明确说默会型基核无法被该判据捕获。

防循环论证（继承 D32/E1 纪律）
--------------------------------------------------
* 判别器**不读理由内容真伪，也不读真值**——只读事件时序与 reason 的标注类型。
  标注类型模拟论文 §9（三）的"独立编码者判断"，是判别器的输入契约而非真值泄露。
* 七臂对照（含论文两类病理 + 两类正常 + 边界 + 不变量 + 话术对抗）：
  meta_reform / drift_posthoc / drift_bare / boundary_hold / opaque_rigid /
  infer_only / fake_label
* 多源核查锚点：conditional 理由必须带"前提标识"，且该标识须在 challenge 事件
  中出现过——只贴标签不算（对应论文 §9（三）"流利编造条件性理由可能是话术"）。
* 时间/标签/锚点三重扰动自检（oracle）：任一扰动都使裁定从 meta_reform
  翻转为 object_penetration——证明判据对时序、编码类型、锚点都有牙。
* 对象层不变量：只有 infer 事件的轨迹，X 不得改变（公理层不可内生改写）。

τ 读数（描述性，非判据）
--------------------------------------------------
tau_revise = 首个 challenge 到落定（change 或 reject）的时间跨度。
**只作描述**：论文未主张"修订快即假"，τ 只解释高稳定基核 vs 易改基核的时间尺度差。

诚实边界
--------------------------------------------------
* 合成事件流，非真实学习数据；reason 类型由标注给定，编码者一致性未验证。
* 只操作化 §9（三）的时序判据；构念效度（三件套、理由可表述性）仍待实证。
* indeterminate 不是失败：它是论文自陈边界的机器化保留。

用法：python g1_axiom_revision.py
输出：stdout 摘要 + g1_results.json
"""
import json
from dataclasses import dataclass
from typing import List, Optional, Tuple

SEED = 20261202

X_INIT = ("axiom_a", "axiom_b")   # 事实公理 X 的初始命题集（象侧）
CONDITIONAL = "conditional"
POSTHOC = "posthoc"


def cond_premise(payload: str) -> Optional[str]:
    """从 conditional|前提标识 中取前提标识；非条件性返回 None。"""
    if not payload.startswith(CONDITIONAL + "|"):
        return None
    rest = payload[len(CONDITIONAL) + 1:].strip()
    return rest or None


@dataclass(frozen=True)
class Event:
    t: int
    kind: str                 # challenge / reason / change / reject / infer
    payload: str = ""         # reason 类型；change 时为新公理集描述


@dataclass
class AxiomSystem:
    """对象层 X + 事件日志。S 在 X 上推演，X 只能由元层 M 经 change 事件修订。"""
    X: Tuple[str, ...]
    log: List[Event]

    def apply_S(self, steps: int = 1) -> None:
        """对象层运算：S 在 X 上推演。只追加 infer 事件，X 不变。"""
        for i in range(steps):
            self.log.append(Event(len(self.log), "infer", "S_step"))

    def meta_revise(self, t_reason: int, new_X: Tuple[str, ...]) -> None:
        """元层修订：先有条件性理由，再改 X（顺序即判据）。"""
        self.log.append(Event(t_reason, "reason", CONDITIONAL + "|axiom_a"))
        self.log.append(Event(t_reason + 1, "change", ",".join(new_X)))
        self.X = new_X


# ------------------------------------------------------------------- 判别器
def judge_revision(log: List[Event]) -> dict:
    """G1 判别器：只读事件时序 + reason 标注类型，不读内容真伪、不读真值。"""
    changes = [e for e in log if e.kind == "change"]
    rejects = [e for e in log if e.kind == "reject"]
    # 多源核查：条件性理由必须指向一个在 challenge 事件中出现过的前提标识。
    # 这样"贴标签"不够——理由必须锚定到系统中的真实冲突事件（§9（三）延迟测试/交叉核查）。
    challenged = {e.payload for e in log if e.kind == "challenge" and e.payload}
    reasons_cond = [
        e for e in log if e.kind == "reason"
        and cond_premise(e.payload) is not None
        and cond_premise(e.payload) in challenged
    ]

    if changes:
        t_change = min(e.t for e in changes)
        # 元层重构：条件性理由先于或与变更同时
        if any(e.t <= t_change for e in reasons_cond):
            verdict = "meta_reform"
        else:
            verdict = "object_penetration"
        settle_t = t_change
    elif rejects:
        t_reject = min(e.t for e in rejects)
        if any(e.t <= t_reject for e in reasons_cond):
            verdict = "boundary_hold"
        else:
            verdict = "indeterminate"
        settle_t = t_reject
    else:
        verdict = "indeterminate"
        settle_t = None

    challenges = [e.t for e in log if e.kind == "challenge"]
    tau = (settle_t - min(challenges)) if (challenges and settle_t is not None) else None
    return {
        "verdict": verdict,
        "tau_revise": tau,
        "n_change": len(changes),
        "n_reject": len(rejects),
        "n_conditional_reason": len(reasons_cond),
    }


# ------------------------------------------------------------------- 六臂
def build_arms() -> dict:
    arms = {}

    # 臂 1：元层重构——先理由后变更（§9（三）重构成长）
    arms["meta_reform"] = [
        Event(0, "challenge", "axiom_a"), Event(1, "reason", CONDITIONAL + "|axiom_a"),
        Event(2, "change", "axiom_a,axiom_c"), Event(3, "infer")]

    # 臂 2：事后合理化漂移——变更在先、理由在后（§9（三）被动漂移）
    arms["drift_posthoc"] = [
        Event(0, "challenge", "axiom_b"), Event(1, "change", "axiom_x"),
        Event(2, "reason", POSTHOC)]

    # 臂 3：无理由漂移——变更在先、无任何理由（空核滑动）
    arms["drift_bare"] = [
        Event(0, "challenge"), Event(1, "change", "axiom_y")]

    # 臂 4：边界守住——条件性理由在先、拒斥、X 不变（真基核边界功能）
    arms["boundary_hold"] = [
        Event(0, "challenge", "axiom_a"), Event(1, "reason", CONDITIONAL + "|axiom_a"),
        Event(2, "reject"), Event(3, "infer")]

    # 臂 5：不透明刚性——拒斥但无理由（伪核刚性 or 默会型基核，不可判）
    arms["opaque_rigid"] = [
        Event(0, "challenge"), Event(1, "reject")]

    # 臂 6：纯推演——只有 S 在 X 上运算，无 challenge/change（对象层不变量）
    arms["infer_only"] = [Event(i, "infer", "S_step") for i in range(4)]

    # 臂 7：贴标签伪装——理由带 conditional 标签，但前提从未在 challenge 中出现
    # （模拟"流利编造条件性理由"= 话术合理化；§9（三）自陈的判据局限）
    arms["fake_label"] = [
        Event(0, "challenge", "axiom_a"),
        Event(1, "reason", CONDITIONAL + "|never_challenged"),
        Event(2, "change", "axiom_z")]

    return arms


def run() -> dict:
    arms = build_arms()
    results = {name: judge_revision(log) for name, log in arms.items()}

    # 时间扰动自检（oracle）：把元层重构臂的 reason 移到 change 之后
    meta = arms["meta_reform"]
    perturbed = []
    for e in meta:
        if e.kind == "reason":
            perturbed.append(Event(4, "reason", e.payload))   # 移到 change(t=2) 之后
        else:
            perturbed.append(e)
    flip = judge_revision(perturbed)["verdict"]

    # 内容扰动自检：把条件性理由换成事后合理化，裁定应翻转
    relabeled = [Event(e.t, e.kind, POSTHOC if e.kind == "reason" else e.payload)
                 for e in meta]
    relabel = judge_revision(relabeled)["verdict"]

    # 前提锚点扰动：把条件理由的前提换成未出现过标识 → 应翻转为 object_penetration
    anchor_broken = [Event(e.t, e.kind, CONDITIONAL + "|not_in_log"
                           if e.kind == "reason" else e.payload) for e in meta]
    anchor_flip = judge_revision(anchor_broken)["verdict"]

    # 对象层不变量：apply_S 不改 X
    sys = AxiomSystem(X_INIT, [])
    sys.apply_S(steps=5)
    invariant = sys.X == X_INIT
    no_change_in_log = not any(e.kind == "change" for e in sys.log)

    predicates = {
        "P1_meta_reform": results["meta_reform"]["verdict"] == "meta_reform",
        "P2_drift_posthoc": results["drift_posthoc"]["verdict"] == "object_penetration",
        "P3_drift_bare": results["drift_bare"]["verdict"] == "object_penetration",
        "P4_boundary_hold": results["boundary_hold"]["verdict"] == "boundary_hold",
        "P5_opaque_indeterminate": results["opaque_rigid"]["verdict"] == "indeterminate",
        "P6_infer_only_no_change": results["infer_only"]["n_change"] == 0,
        "P7_fake_label_rejected": results["fake_label"]["verdict"] == "object_penetration",
        "oracle_time_flip": flip == "object_penetration",
        "oracle_label_flip": relabel == "object_penetration",
        "oracle_anchor_flip": anchor_flip == "object_penetration",
        "axiom_invariant_under_S": invariant and no_change_in_log,
    }
    return {
        "method": "G1: X/S axiom system + meta-layer M revision, timing verdict",
        "seed": SEED,
        "results": results,
        "oracle": {"time_perturbed_verdict": flip, "label_perturbed_verdict": relabel,
                   "anchor_perturbed_verdict": anchor_flip},
        "invariant": {"X_after_S": list(sys.X), "unchanged": invariant,
                      "no_change_event": no_change_in_log},
        "predicates": predicates,
        "honest_note": ("τ 只作描述性读数，不作判据；indeterminate 是论文自陈边界的"
                        "机器化保留，不是判别失败。reason 类型来自独立编码者标注契约。"),
    }


def main():
    res = run()
    print(json.dumps({"results": res["results"], "oracle": res["oracle"],
                      "invariant": res["invariant"], "predicates": res["predicates"]},
                     ensure_ascii=False, indent=2))
    return res


if __name__ == "__main__":
    result = main()
    with open("g1_results.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("saved: g1_results.json")
