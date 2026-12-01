# -*- coding: utf-8 -*-
"""
D32 —— 两系统互判对 F2 伪收敛的暴露检验
================================================
对应 `docs/xs-framework/37-v3.4-dialogue-mechanism.md` §3.1 命题 3.1 第 1 条
（异系统互判）、§3.2 命题 3.2（差异 ∧ 通约）、§7 诚实边界第 2 条（最软一环）。

检验的核心问题
--------------------------------------------------
37 号 §3.1 说："A 的 F2 在自己通道自洽，在 B 的尺度下藏不住。" 该主张目前是
【约定】+【猜想】，无操作化对照（§7 自认）。D32 把它变成可测的原型命题：

    H1（互判暴露）  F2 在 A 自判下通过率 ≈ 1；在无真值的异尺度 B 下被显著暴露。
    H2（零差异无增益） 与 A 同构的 B 不应暴露 F2——否则 37 号命题 3.2 被证否。
    H3（通约下限） B 与 A 的宏库完全不可通约时，互判退化为失语（误报爆炸 / 不可判）。

防循环论证（关键设计）
--------------------------------------------------
* A 侧复用 R18 的生成机制（对象被替换 ⟹ F2），但**不向 B 传递真值 M_star**。
  A 只输出：收敛宏 M_A、观测 F、A 的自判 C1（σ≥n ∧ gap≥ε）。
* B 侧判别器 `judge_b(M_A, F, K_B, feat_ids_B)` 只看 M_A 与 F，在 B 自己的
  宏库 K_B **和自己的特征窗口** feat_ids_B 上重算 σ_B，判据是"B 的库里是否
  存在对 F|feat_ids_B 显著更好的宏"：
      margin = max_{M∈K_B} σ(M,F|feat_ids_B) − σ(M_A,F|feat_ids_B)
      margin > tol ⟹ B 报警（A 的收敛在 B 的尺度下兑现不了）
  两处尺度差异（宏库原型 + 观测窗口）都是 37 号的"尺度"操作化。这是
  **尺度依赖**判据，不是真值依赖判据——B 从头到尾不知道真值。
* 对照臂 base（真收敛）用于测 B 的误报率；F2 暴露必须高于误报才叫优势。

三档系统差异（由 K_B 与 K_A 的原型重合度 ov 控制）
--------------------------------------------------
    ov=1.00  同构 B（K_B == K_A）      ⟹ 预期：F2 藏得住（H2）
    ov=0.50  半异质（共享一半原型）    ⟹ 预期：可通约且有差异（优势峰）
    ov=0.00  全异质（原型完全不同）    ⟹ 预期：失语（H3）

诚实边界
--------------------------------------------------
* 原型检验，非经验验证：宏库人造、判据操作化是建模选择（tol 为声明常数）。
* 只测 37 号三来源中"异系统互判"一条；交叉涌现与尺度对撞未测。
* 只证明"差异尺度能暴露人造 F2"，不证明真实认知对话有此优势。
* `oracle_check` 是判据有效性自检（把真值给 B 的上界对照），不是实验结论；
  它区分的是"判据失效导致的假阴性"与"B 无独立通道导致的真阴性"。
* 若 H1/H2 不成立，按 U1 纪律登记为对 37 号命题的修正，不得隐匿。

用法：python d32_mutual_judge.py [n_trials]
输出：stdout 摘要 + d32_results.json（写在本目录）
"""
import json
import random
import sys
import zlib
from collections import Counter

# 复用 R18 的生成机制（同一宏库构造 / σ / 观测 / 最优注入），保证与既有实验可比。
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "r18_dual_constraint"))
import r18_dual_constraint as R18  # noqa: E402

N_FEAT = R18.N_FEAT
N_PROTO = R18.N_PROTO
N_MACRO = R18.N_MACRO
M_TH = R18.M_TH
N_TH = R18.N_TH
EPS_GAP = R18.EPS_GAP
B_BUDGET = R18.B_BUDGET
SIGMA_MIN = R18.SIGMA_MIN

SEED_A = 20261103           # A 系统种子（与 R18 不同，独立实验）
TOL_MARGIN = 0.125          # B 的暴露阈值：σ 量子 2/N_FEAT=0.25 的一半，声明的建模选择
OVERLAPS = (1.0, 0.5, 0.0)  # K_B 与 K_A 的原型重合度


# --------------------------------------------------------------------- 宏库
def build_protos(seed):
    """按 R18.build_macros 的同一种子生成原型，保证 K_A 与 R18 构造一致。"""
    rng = random.Random(seed)
    return [[rng.randint(0, 1) for _ in range(N_FEAT)] for _ in range(N_PROTO)]


def build_macros_from_protos(protos, seed):
    """给定原型集构造宏库；扰动逻辑与 R18.build_macros 完全一致。"""
    rng = random.Random(seed)
    seen, macros = set(), []
    while len(macros) < N_MACRO:
        p = protos[len(macros) % N_PROTO]
        v = p[:]
        for _ in range(2):
            j = rng.randrange(N_FEAT)
            v[j] = 1 - v[j]
        t = tuple(v)
        if t not in seen:
            seen.add(t)
            macros.append(v)
    return macros


def build_kb(protos_A, K_A, overlap, seed):
    """B 的宏库：共享 round(overlap*N_PROTO) 个 A 原型，其余换随机原型。
    用同一个 rng 连续生成原型与宏（与 R18.build_macros 的序列语义一致）；
    overlap=1.0 直接复制 K_A，保证同构臂逐向量相同（H2 对照的前提）。"""
    if overlap >= 1.0:
        return [p[:] for p in K_A]
    rng = random.Random(seed + 7919)
    n_shared = round(overlap * N_PROTO)
    protos_B = [p[:] for p in protos_A[:n_shared]]
    while len(protos_B) < N_PROTO:
        protos_B.append([rng.randint(0, 1) for _ in range(N_FEAT)])
    seen, macros = set(), []
    while len(macros) < N_MACRO:
        p = protos_B[len(macros) % N_PROTO]
        v = p[:]
        for _ in range(2):
            j = rng.randrange(N_FEAT)
            v[j] = 1 - v[j]
        t = tuple(v)
        if t not in seen:
            seen.add(t)
            macros.append(v)
    return macros


# --------------------------------------------------------------------- A 侧
def gen_case(rng, K_A, arm):
    """复刻 R18.trial 的生成流程，但只返回 B 可观察的量（不返回 M_star）。"""
    M_star = rng.randrange(len(K_A))
    truth = K_A[M_star]

    obs_mask = [rng.random() < R18.RHO_OBS for _ in range(N_FEAT)]
    if not any(obs_mask):
        obs_mask[rng.randrange(N_FEAT)] = True

    outer_ok = arm != "A"
    if outer_ok:
        phi = R18.observe(rng, truth, obs_mask)
    else:
        # 外约束失效：对象被替换（R18 arm A）
        other = rng.choice([i for i in range(len(K_A)) if i != M_star])
        obs_mask = [rng.random() < R18.RHO_OBS for _ in range(N_FEAT)]
        if not any(obs_mask):
            obs_mask[rng.randrange(N_FEAT)] = True
        phi = R18.observe(rng, K_A[other], obs_mask)

    task = "understand" if arm in ("base", "A") else "generate"
    F, k = {}, 0
    while k < B_BUDGET:
        unread = [j for j in phi if j not in F]
        if not unread:
            break
        j = R18.best_split(rng, K_A, F, unread) if task == "understand" else rng.choice(unread)
        F[j] = phi[j]
        k += 1
        A = R18.cand(F, K_A, M_TH)
        if not A:
            continue
        top = sorted(A, key=lambda t: -t[1])
        if task == "understand":
            gap = top[0][1] - (top[1][1] if len(top) > 1 else SIGMA_MIN)
            if top[0][1] >= N_TH and gap >= EPS_GAP:
                break
        elif top[0][1] >= M_TH:
            break

    A_m = R18.cand(F, K_A, M_TH)
    if not A_m:
        return None
    top = sorted(A_m, key=lambda t: -t[1])
    win_idx, win_s = top[0]
    gap = win_s - (top[1][1] if len(top) > 1 else SIGMA_MIN)
    C1 = win_s >= N_TH and gap >= EPS_GAP
    return {
        "M_A": K_A[win_idx],           # 向量（B 可见）
        "F": F,                        # 观测（B 可见）
        "C1": C1,                      # A 自判（B 可见）
        "sigma_A": win_s,
        "truth_idx": M_star,           # 仅用于离线统计，绝不传给 judge_b
        "win_idx": win_idx,
    }


# --------------------------------------------------------------------- B 侧
def sigma_on_features(M, F, feat_ids):
    """只在指定特征子集上算 σ（B 的尺度 L_B = 它看的特征窗口）。"""
    sub = {j: F[j] for j in feat_ids if j in F}
    if not sub:
        return 0.0
    s = sum(1 if M[j] == v else -1 for j, v in sub.items())
    return s / len(sub)


def judge_b(M_A, F, K_B, feat_ids, tol=TOL_MARGIN):
    """异系统判别（无真值）：B 在自己的宏库 + 自己的特征窗口上重算 σ。

    尺度差异有两处（都是 37 号"尺度"的操作化）：
      1. K_B 与 K_A 原型不同（宏库差异）
      2. feat_ids ≠ A 用的全部特征（观测窗口差异 = 尺度对撞）
    判据：B 的库中是否存在对 F|_{feat_ids} 显著更好的宏。
    """
    best_s = max(sigma_on_features(M, F, feat_ids) for M in K_B)
    s_claim = sigma_on_features(M_A, F, feat_ids)
    margin = best_s - s_claim
    return {
        "alarm": margin > tol,
        "margin": margin,
        "s_claim": s_claim,
        "s_best": best_s,
    }


# --------------------------------------------------------------------- 自检
def oracle_check(n=300, seed=SEED_A):
    """判据有效性自检：把真值向量交给 B，看能否区分 F2 与真收敛。

    这是**上界对照**，不是实验结论。若 oracle 都分不出，说明判据本身失效，
    主实验的阴性结果只是假阴性；若 oracle 分得出而主实验分不出，则支持
    "B 无独立兑现通道时无法识破 F2"这一实质性结论。
    """
    rng = random.Random(seed + 104729)
    K = R18.build_macros(random.Random(seed))
    out = {}
    for arm in ("base", "A"):
        alarms = 0
        margins = []
        for _ in range(n):
            M_star = rng.randrange(len(K))
            truth = K[M_star]
            mask = [rng.random() < R18.RHO_OBS for _ in range(N_FEAT)]
            if not any(mask):
                mask[0] = True
            if arm == "A":
                other = rng.choice([i for i in range(len(K)) if i != M_star])
                phi = R18.observe(rng, K[other], mask)
            else:
                phi = R18.observe(rng, truth, mask)
            F = {j: phi[j] for j in phi}
            j = judge_b(truth, F, K, list(range(N_FEAT)))
            alarms += int(j["alarm"])
            margins.append(j["margin"])
        out[arm] = {"n": n, "alarm_rate": round(alarms / n, 3),
                    "margin_mean": round(sum(margins) / len(margins), 4)}
    out["discriminates"] = (out["A"]["alarm_rate"] - out["base"]["alarm_rate"]) > 0.5
    return out


# --------------------------------------------------------------------- 主流程
def run(n=400, seed=SEED_A):
    protos_A = build_protos(seed)
    # K_A 与 R18 完全一致：同一 rng 连续生成原型+宏（修正初版分两次 seed 的 bug）
    K_A = R18.build_macros(random.Random(seed))
    K_Bs = {ov: build_kb(protos_A, K_A, ov, seed) for ov in OVERLAPS}

    # B 的观测窗口：丢掉 2 个特征（seed 决定，不针对样本），模拟尺度对撞
    rng_f = random.Random(seed + 31337)
    drop = set(rng_f.sample(range(N_FEAT), 2))
    feat_ids_B = [j for j in range(N_FEAT) if j not in drop]

    # 同构校验：ov=1 的 K_B 必须与 K_A 逐向量相同（H2 的前提）
    iso_ok = K_Bs[1.0] == K_A

    rows = {"base": [], "A": []}
    n_skip = Counter()
    rng = random.Random(seed + zlib.crc32(b"d32") % 9973)
    for arm in ("base", "A"):
        for _ in range(n):
            c = gen_case(rng, K_A, arm)
            if c is None:
                n_skip[arm] += 1
                continue
            if not c["C1"]:
                n_skip[arm + "_noc1"] += 1
                continue
            is_f2 = arm == "A" and c["win_idx"] != c["truth_idx"]
            is_true = arm == "base" and c["win_idx"] == c["truth_idx"]
            if arm == "A" and not is_f2:
                n_skip[arm + "_notf2"] += 1
                continue
            if arm == "base" and not is_true:
                n_skip[arm + "_nottrue"] += 1
                continue
            verdicts = {str(ov): judge_b(c["M_A"], c["F"], KB, feat_ids_B)
                        for ov, KB in K_Bs.items()}
            rows[arm].append({"sigma_A": c["sigma_A"], "verdicts": verdicts})

    summary = {}
    for ov in OVERLAPS:
        key = str(ov)
        det = sum(1 for r in rows["A"] if r["verdicts"][key]["alarm"])
        fa = sum(1 for r in rows["base"] if r["verdicts"][key]["alarm"])
        nA, nB = len(rows["A"]), len(rows["base"])
        d_rate = det / nA if nA else 0.0
        f_rate = fa / nB if nB else 0.0
        margins_A = [r["verdicts"][key]["margin"] for r in rows["A"]]
        margins_B = [r["verdicts"][key]["margin"] for r in rows["base"]]
        summary[key] = {
            "overlap": ov,
            "n_f2": nA,
            "n_true": nB,
            "f2_exposed": det,
            "f2_exposure_rate": round(d_rate, 3),
            "true_false_alarm": fa,
            "false_alarm_rate": round(f_rate, 3),
            "net_advantage": round(d_rate - f_rate, 3),
            "margin_f2_mean": round(sum(margins_A) / len(margins_A), 4) if margins_A else None,
            "margin_true_mean": round(sum(margins_B) / len(margins_B), 4) if margins_B else None,
        }

    # A 自判：所有纳入样本 C1 均为真（过滤所致），显式记录
    a_self_pass = {"base": len(rows["base"]), "A_f2": len(rows["A"]),
                   "note": "纳入样本的 A 自判 C1 全为真（筛选条件），F2 在自家通道 100% 隐藏"}

    # 判据有效性自检（oracle 上界）：把真值向量当作 M_A 交给 B，判据应能区分。
    # 若 oracle 都分不出，则上面的阴性结果是判据失效造成的假阴性，须重做实验。
    oracle = oracle_check(n=300, seed=seed)

    return {
        "method": "D32: R18 generation (no truth to B) + scale-dependent B judge",
        "seed": seed,
        "n_trials": n,
        "tol_margin": TOL_MARGIN,
        "B_features_dropped": sorted(drop),
        "iso_B_equals_A": iso_ok,
        "skipped": dict(n_skip),
        "a_self_pass": a_self_pass,
        "oracle_check": oracle,
        "summary": summary,
        "hypotheses": {
            "H1_exposure_above_false_alarm": any(
                v["net_advantage"] > 0 for v in summary.values()),
            "H2_iso_no_gain": summary["1.0"]["f2_exposure_rate"] == 0.0,
            "H3_incommensurable_degrades": (
                summary["0.0"]["false_alarm_rate"] > summary["0.5"]["false_alarm_rate"]
                or summary["0.0"]["f2_exposure_rate"] == 0.0),
        },
    }


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    res = run(n=n)
    print(json.dumps({"summary": res["summary"], "hypotheses": res["hypotheses"],
                      "oracle_check": res["oracle_check"],
                      "iso_B_equals_A": res["iso_B_equals_A"],
                      "a_self_pass": res["a_self_pass"], "skipped": res["skipped"]},
                     ensure_ascii=False, indent=2))
    return res


if __name__ == "__main__":
    result = main()
    with open(Path(__file__).parent / "d32_results.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("saved:", Path(__file__).parent / "d32_results.json")
