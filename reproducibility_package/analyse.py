# -*- coding: utf-8 -*-
"""复现论文表 3--6：卡方检验 + 聚类稳健 logistic 回归 + 交互模型 + Holm 校正 + 敏感性分析。

输入：advice_corpus.jsonl（5,160 条进言记录）
输出：控制台打印表 3--6 的关键统计量，并写出 analysis/ 下的结果 csv。

运行：
    python3 analyse.py
"""
import json
import os
import re
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, norm
from statsmodels.discrete.discrete_model import Logit
from statsmodels.stats.multitest import multipletests

BASE = os.path.dirname(os.path.abspath(__file__)) + "/"

# ---------- 字段映射（中文 -> ASCII 安全名） ----------
FUNC = {"谏": "rem", "策": "cou", "说": "per", "对": "rep"}
STRAT = {"引据劝谏": "cit", "析势明理": "sit", "直谏诤言": "dir", "谋略进策": "plan",
         "情感动君": "emo", "诱导劝服": "ind", "德政安民": "ben", "权术驭下": "tac",
         "告发检举": "acc"}
ROLE = {"臣(泛称)": "rg", "谋士策士": "rs", "卿相重臣": "rm", "使者": "re", "其他": "ro",
        "将领武职": "mil", "地方官": "loc", "宗室外戚": "roy", "庶民士人": "com",
        "近侍内臣": "att"}

STRAT_EN = {"cit": "Citation-based", "sit": "Situational reasoning",
            "dir": "Direct criticism", "plan": "Strategic planning",
            "emo": "Emotional appeal", "ind": "Inducement",
            "ben": "Benevolent governance", "tac": "Tactical control",
            "acc": "Accusation"}

STRAT_ORDER = ["sit", "tac", "dir", "plan", "acc", "emo", "ind", "ben"]

# ---------- 载入语料 ----------
recs = [json.loads(l) for l in open(BASE + "data/advice_corpus.jsonl", encoding="utf-8") if l.strip()]
N_ALL = len(recs)
DECIDED = ["采纳", "拒绝", "部分采纳"]
decided = [r for r in recs if r["response_decision"] in DECIDED]

df = pd.DataFrame(decided)
df["accepted"] = (df["response_decision"] == "采纳").astype(int)
df["func"] = df["advice_type"].map(FUNC)
df["strat"] = df["gt_core_category"].map(STRAT)
df["role"] = df["adviser_class"].map(ROLE)
df["grp"] = df["event_id"].astype(str)

print("=" * 70)
print("语料规模校验")
print(f"  全样本 N = {N_ALL}（应为 5,160），事件组 G = {len({r['event_id'] for r in recs})}（应为 4,608）")
print(f"  明确决策样本 n = {len(df)}（应为 3,061），事件组 g = {df['grp'].nunique()}（应为 2,869）")
print(f"  采纳 {int(df['accepted'].sum())} / 拒绝 {(df['response_decision']=='拒绝').sum()} / 部分采纳 {(df['response_decision']=='部分采纳').sum()}")

# ---------- 设计矩阵构造 ----------
def build_X(d, interaction=False, drop_acc=False, source_dummies=False):
    strat_vars = ["sit", "dir", "plan", "emo", "ind", "ben", "tac"] + ([] if drop_acc else ["acc"])
    cols = ["const"]
    X = pd.DataFrame({"const": 1.0}, index=d.index)
    for v in ["cou", "per", "rep"]:
        X[v] = (d["func"] == v).astype(float); cols.append(v)
    for v in strat_vars:
        X["S_" + v] = (d["strat"] == v).astype(float); cols.append("S_" + v)
    for v in ["rs", "rm", "re", "ro", "mil", "loc", "roy", "com", "att"]:
        X["R_" + v] = (d["role"] == v).astype(float); cols.append("R_" + v)
    if interaction:
        rem = (d["func"] == "rem").astype(float)
        for v in strat_vars:
            X["I_" + v] = rem * (d["strat"] == v).astype(float); cols.append("I_" + v)
    if source_dummies:
        srcs = sorted(d["source"].unique())
        for s in srcs[1:]:  # 第一个 source 作为 reference
            X["SRC_" + str(s)] = (d["source"] == s).astype(float); cols.append("SRC_" + str(s))
    return X[cols], cols


def fit_logit(d, interaction=False, drop_acc=False, source_dummies=False):
    X, cols = build_X(d, interaction, drop_acc, source_dummies)
    mod = Logit(d["accepted"].values, X).fit(
        cov_type="cluster", cov_kwds={"groups": d["grp"].values},
        use_t=False, maxiter=120, disp=0)
    return mod, cols


def wald_block(mod, cols_subset):
    """对一组系数做联合 cluster-robust Wald 检验。"""
    idx = [i for i, c in enumerate(mod.model.exog_names) if c in cols_subset]
    R = np.zeros((len(idx), len(mod.params)))
    for r, i in enumerate(idx):
        R[r, i] = 1.0
    w = mod.wald_test(R, scalar=True)
    return float(w.statistic), int(len(idx)), float(w.pvalue)


def wald_lincomb(mod, combos):
    """对若干线性组合做联合 Wald 检验。combos 是 list[list[(name, weight)]]。"""
    R = np.zeros((len(combos), len(mod.params)))
    for i, combo in enumerate(combos):
        for name, wgt in combo:
            R[i, list(mod.params.index).index(name)] = wgt
    w = mod.wald_test(R, scalar=True)
    return float(w.statistic), len(combos), float(w.pvalue)


def interaction_wald(mod, drop_acc=False):
    iv = ["sit", "dir", "plan", "emo", "ind", "ben", "tac"] + ([] if drop_acc else ["acc"])
    return wald_block(mod, ["I_" + v for v in iv])


# ---------- 表 3：卡方检验 ----------
print("\n" + "=" * 70)
print("表 3 · 记录级列联检验（n = 3,061）")
print("=" * 70)
for col, label in [("func", "Advice function"), ("strat", "Rhetorical strategy"),
                   ("role", "Adviser role")]:
    tab = pd.crosstab(df[col], df["accepted"])
    c, p, dof, _ = chi2_contingency(tab)
    print(f"  {label:<22} chi2={c:.2f}  df={dof}  p={p:.3g}")

# ---------- 表 4：基线加性模型 ----------
print("\n" + "=" * 70)
print("表 4 · 基线加性模型（聚类稳健，ref = remonstrance/citation-based/generic official）")
print("=" * 70)
m4, cols4 = fit_logit(df, interaction=False)
print(f"  设计矩阵列数 = {len(cols4)}（应为 21），n = {len(df)}")
for v, label in [("cou", "Counsel"), ("per", "Persuasion"), ("rep", "Replies to queries")]:
    b = m4.params[v]; se = m4.bse[v]; p = m4.pvalues[v]
    orv = float(np.exp(b)); lo = float(np.exp(b - 1.96 * se)); hi = float(np.exp(b + 1.96 * se))
    print(f"  {label:<20} OR={orv:.2f}  95%CI={lo:.2f}-{hi:.2f}  p={p:.3g}")

w, d, p = wald_block(m4, ["cou", "per", "rep"])
print(f"  功能联合 Wald: chi2={w:.2f} df={d} p={p:.3g}（应为 170.59, 3, <0.001）")
w, d, p = wald_block(m4, ["R_" + v for v in ["rs", "rm", "re", "ro", "mil", "loc", "roy", "com", "att"]])
print(f"  身份联合 Wald: chi2={w:.2f} df={d} p={p:.3g}（应为 39.41, 9, <0.001）")
w, d, p = wald_block(m4, ["S_" + v for v in ["sit", "dir", "plan", "emo", "ind", "ben", "tac", "acc"]])
print(f"  策略联合 Wald: chi2={w:.2f} df={d} p={p:.3g}（应为 14.57, 8, 0.068）")

# ---------- 表 5 / 表 6：交互模型 ----------
print("\n" + "=" * 70)
print("表 5 / 表 6 · 任务×策略交互模型（within-remonstrance 对比 + Holm）")
print("=" * 70)
m5, cols5 = fit_logit(df, interaction=True)
print(f"  设计矩阵列数 = {len(cols5)}（应为 29），n = {len(df)}")

w, d, p = interaction_wald(m5)
print(f"  交互联合 Wald（delta=0）: chi2={w:.2f} df={d} p={p:.4g}（应为 18.57, 8, 0.017）")

# within-remonstrance 策略联合（beta_s + delta_s = 0）
w, d, p = wald_lincomb(m5, [[("S_" + v, 1.0), ("I_" + v, 1.0)] for v in
                             ["sit", "dir", "plan", "emo", "ind", "ben", "tac", "acc"]])
print(f"  within-remonstrance 策略联合 Wald: chi2={w:.2f} df={d} p={p:.4g}（应为 24.41, 8, 0.0020）")

# 其他三任务共享策略系数联合（beta_s = 0）
w, d, p = wald_block(m5, ["S_" + v for v in ["sit", "dir", "plan", "emo", "ind", "ben", "tac", "acc"]])
print(f"  其他三任务策略联合 Wald（beta_s=0）: chi2={w:.2f} df={d} p={p:.4g}（应为 7.26, 8, 0.509）")

def within_rem_eff(mod, v):
    b = mod.params["S_" + v] + mod.params["I_" + v]
    var = (mod.cov_params().loc["S_" + v, "S_" + v]
           + mod.cov_params().loc["I_" + v, "I_" + v]
           + 2 * mod.cov_params().loc["S_" + v, "I_" + v])
    return b, np.sqrt(var)

print("\n  within-remonstrance 八策略相对 citation-based 的 OR：")
rows = []
for v in STRAT_ORDER:
    b, se = within_rem_eff(m5, v)
    orv = float(np.exp(b)); lo = float(np.exp(b - 1.96 * se)); hi = float(np.exp(b + 1.96 * se))
    z = b / se; raw_p = float(2 * (1 - norm.cdf(abs(z))))
    rows.append((v, orv, lo, hi, raw_p))
raw_ps = [r[4] for r in rows]
_, holm_p, _, _ = multipletests(raw_ps, alpha=0.05, method="holm")
for (v, orv, lo, hi, raw_p), hp in zip(rows, holm_p):
    print(f"    {STRAT_EN[v]:<22} OR={orv:.2f}  95%CI={lo:.2f}-{hi:.2f}  raw_p={raw_p:.4f}  holm_p={hp:.4f}")

# ---------- 表 6：敏感性分析 ----------
print("\n" + "=" * 70)
print("表 6 · 敏感性分析（交互联合 Wald 检验）")
print("=" * 70)

# 1. source fixed effects（19 部有 outcome 变化的书，加 source 主效应）
var_sources = {s for s in df["source"].unique() if df[df["source"] == s]["accepted"].nunique() == 2}
print(f"  有 outcome 变化的典籍数 = {len(var_sources)}（应为 19）")
d_fe = df[df["source"].isin(var_sources)].copy()
m_fe, _ = fit_logit(d_fe, interaction=True, source_dummies=True)
w, d, p = interaction_wald(m_fe)
print(f"  {'source fixed effects':<38} n={len(d_fe):<5} chi2={w:.2f} df={d} p={p:.4g}（应为 19.24, 8, 0.0136）")

# 2. 排除部分采纳
d_no_partial = df[df["response_decision"] != "部分采纳"].copy()
m, _ = fit_logit(d_no_partial, interaction=True)
w, d, p = interaction_wald(m)
print(f"  {'excluding partial acceptance':<38} n={len(d_no_partial):<5} chi2={w:.2f} df={d} p={p:.4g}（应为 17.27, 8, 0.0274）")

# 3. 部分采纳计为 1
d_full = df.copy()
d_full["accepted"] = (d_full["response_decision"].isin(["采纳", "部分采纳"])).astype(int)
m, _ = fit_logit(d_full, interaction=True)
w, d, p = interaction_wald(m)
print(f"  {'full or partial accepted = 1':<38} n={len(d_full):<5} chi2={w:.2f} df={d} p={p:.4g}（应为 16.90, 8, 0.0312）")

# 4. 排除告发检举（7 个交互项）
d_no_acc = df[df["strat"] != "acc"].copy()
m, _ = fit_logit(d_no_acc, interaction=True, drop_acc=True)
w, d, p = interaction_wald(m, drop_acc=True)
print(f"  {'excluding accusation':<38} n={len(d_no_acc):<5} chi2={w:.2f} df={d} p={p:.4g}（应为 16.92, 7, 0.0179）")

# 5. 精确去重（归一化 advice_text + 参与者标签相同的重复簇，每簇保留 advice_id 最小）
def _norm_text(t):
    t = re.sub(r"\s+", "", t or "")
    return re.sub(r"[，。、；：！？「」『』（）《》—…·,.!?;:\'\"【】]", "", t)

_groups = {}
for _r in recs:
    _key = (_norm_text(_r["advice_text"]), _r["adviser"], _r["addressee"])
    _groups.setdefault(_key, []).append(_r)
_drop_ids = set()
for _key, _lst in _groups.items():
    if len(_lst) > 1 and _key[0]:
        for _r in sorted(_lst, key=lambda x: x["advice_id"])[1:]:
            _drop_ids.add(_r["advice_id"])
d_dedup = df[~df["advice_id"].isin(_drop_ids)].copy()
m_dd, _ = fit_logit(d_dedup, interaction=True)
w, d, p = interaction_wald(m_dd)
print(f"  {'exact deduplication':<38} n={len(d_dedup):<5} chi2={w:.2f} df={d} p={p:.4g}（应为 18.50, 8, 0.0178）")

# ============================================================
# 补充材料：S1（72 主类映射）、S3（七规格功能 OR）、S4a（时期固定效应）、
#           S4b（时期分层估计 + 时代审计区间）、S4c（谏内主类 OR）
# ============================================================
import csv
import collections
os.makedirs(BASE + "analysis", exist_ok=True)

def write_csv(path, header, rows):
    with open(BASE + path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)

# ---- S1：72 主类 -> 策略映射 + 频次 ----
main2strat = {}
main_cnt = collections.Counter()
for r in recs:
    main_cnt[r["gt_main_category"]] += 1
    main2strat[r["gt_main_category"]] = r["gt_core_category"]
s1_rows = [[m, main2strat[m], main_cnt[m], f"{main_cnt[m]/N_ALL*100:.2f}"]
           for m, _ in main_cnt.most_common()]
write_csv("analysis/TableS1_strategy_mapping.csv",
          ["main_class", "core_strategy", "n", "percent"], s1_rows)
print(f"\nS1 已写入 analysis/TableS1_strategy_mapping.csv（{len(s1_rows)} 个主类）")

# ---- 通用：功能 OR 点估计 ----
def fit_func(d, extra=None):
    """extra: 可选 (列名, bool Series) 列表，追加到设计矩阵。返回 Logit。"""
    X, cols = build_X(d, interaction=False)
    for name, series in (extra or []):
        X[name] = series.astype(float); cols.append(name)
    mod = Logit(d["accepted"].values, X).fit(
        cov_type="cluster", cov_kwds={"groups": d["grp"].values},
        use_t=False, maxiter=120, disp=0)
    return mod

def func_or_row(d, label, extra=None):
    mod = fit_func(d, extra)
    row = [label, len(d)]
    for v in ["cou", "per", "rep"]:
        b = mod.params[v]; se = mod.bse[v]
        row += [round(float(np.exp(b)), 2), round(float(np.exp(b - 1.96 * se)), 2),
                round(float(np.exp(b + 1.96 * se)), 2)]
    return row

s3_header = ["specification", "n",
             "counsel_OR", "counsel_lo", "counsel_hi",
             "persuasion_OR", "persuasion_lo", "persuasion_hi",
             "replies_OR", "replies_lo", "replies_hi"]

d_ruler = df[df["addressee_class"] == "君主"].copy()
s3_rows = [
    func_or_row(df, "baseline"),
    func_or_row(d_fe, "matched source subset"),
    func_or_row(d_fe, "source fixed effects",
                [("SRC_" + str(s), (d_fe["source"] == s).astype(float))
                 for s in sorted(d_fe["source"].unique())[1:]]),
    func_or_row(d_ruler, "ruler addressees"),
    func_or_row(d_no_partial, "exclude partial acceptance"),
    func_or_row(d_full, "full or partial accepted = 1"),
    func_or_row(d_dedup, "exact deduplication"),
]
write_csv("analysis/TableS3_sensitivity_ORs.csv", s3_header, s3_rows)
print("S3 已写入 analysis/TableS3_sensitivity_ORs.csv（七规格功能 OR）")
for r in s3_rows:
    print(f"    {r[0]:<28} n={r[1]:<5} counsel={r[2]}  persuasion={r[5]}  replies={r[8]}")

# ---- S4a：时期固定效应（春秋战国 vs 秦汉三国，两期一个哑变量）----
PERIOD = {"春秋": "先秦", "战国": "先秦",
          "秦": "秦汉三国", "西汉": "秦汉三国", "东汉": "秦汉三国", "三国": "秦汉三国"}
d_s4a = df[df["event_era"].isin(["春秋", "战国", "秦", "西汉", "东汉", "三国"])].copy()
s4a = func_or_row(d_s4a, "period fixed effects",
                  [("P_QH", (d_s4a["event_era"].map(PERIOD) == "秦汉三国").astype(float))])
print("\nS4a 时期固定效应功能 OR：counsel=", s4a[2], " persuasion=", s4a[5],
      " replies=", s4a[8], "（论文标注 3.11 / 3.64 / 4.26）")
write_csv("analysis/TableS4a_period_fe.csv", s3_header, [s4a])

# ---- S4b：时代标签 × 审计区间 + 两期分层任务对比 ----
# 四类身份归并：卿相重臣(sm) / 谋士策士(st) / 臣(泛称)(go=ref) / 其他(ot)
ROLE4 = {"卿相重臣": "sm", "谋士策士": "st", "臣(泛称)": "go",
         "使者": "ot", "其他": "ot", "将领武职": "ot", "地方官": "ot",
         "宗室外戚": "ot", "庶民士人": "ot", "近侍内臣": "ot"}
era_order = ["春秋", "战国", "秦", "西汉", "东汉", "三国"]
s4b_era = []
for e in era_order:
    sub = [r for r in recs if r["event_era"] == e]
    detail = collections.Counter(r["era_detail"] for r in sub)
    s4b_era.append([e, len(sub), "; ".join(f"{k}:{v}" for k, v in detail.most_common())])
write_csv("analysis/TableS4b_era_audit.csv",
          ["event_era", "n_all", "era_detail_breakdown"], s4b_era)

# 两期分别估计任务对比（基线模型 func+strat+role，四类身份归并，见 Methods）
def func_or_row4(d, label):
    X = pd.DataFrame({"const": 1.0}, index=d.index)
    cols = ["const"]
    for v in ["cou", "per", "rep"]:
        X[v] = (d["func"] == v).astype(float); cols.append(v)
    for v in ["sit", "dir", "plan", "emo", "ind", "ben", "tac", "acc"]:
        X["S_" + v] = (d["strat"] == v).astype(float); cols.append("S_" + v)
    for v in ["sm", "st", "ot"]:
        X["R_" + v] = (d["adviser_class"].map(ROLE4) == v).astype(float); cols.append("R_" + v)
    mod = Logit(d["accepted"].values, X[cols]).fit(
        cov_type="cluster", cov_kwds={"groups": d["grp"].values},
        use_t=False, maxiter=200, disp=0)
    row = [label, len(d)]
    for v in ["cou", "per", "rep"]:
        b = mod.params[v]; se = mod.bse[v]
        row += [round(float(np.exp(b)), 2), round(float(np.exp(b - 1.96 * se)), 2),
                round(float(np.exp(b + 1.96 * se)), 2)]
    return row

s4b_period_rows = []
for pname, pval in [("先秦(春秋战国)", "先秦"), ("秦汉三国", "秦汉三国")]:
    dp = df[df["event_era"].map(PERIOD) == pval].copy()
    r = func_or_row4(dp, pname)
    s4b_period_rows.append(r)
    print(f"    S4b {pname:<14} n={r[1]:<5} counsel={r[2]}  persuasion={r[5]}  replies={r[8]}")
write_csv("analysis/TableS4b_period_stratified.csv", s3_header, s4b_period_rows)

# 谏内 role-adjusted：引据 vs 析势（两期分别）
s4b_rem_rows = []
for pname, pval in [("先秦(春秋战国)", "先秦"), ("秦汉三国", "秦汉三国")]:
    dpr = df[(df["advice_type"] == "谏") & (df["event_era"].map(PERIOD) == pval)].copy()
    # 引据劝谏(1) vs 析势明理(0)，role-adjusted（四类身份）
    dpr = dpr[dpr["gt_core_category"].isin(["引据劝谏", "析势明理"])].copy()
    X = pd.DataFrame({"const": 1.0}, index=dpr.index)
    X["cit"] = (dpr["gt_core_category"] == "引据劝谏").astype(float)
    for v in ["sm", "st", "ot"]:
        X["R_" + v] = (dpr["adviser_class"].map(ROLE4) == v).astype(float)
    mod = Logit(dpr["accepted"].values, X).fit(
        cov_type="cluster", cov_kwds={"groups": dpr["grp"].values},
        use_t=False, maxiter=200, disp=0)
    b = mod.params["cit"]; se = mod.bse["cit"]
    s4b_rem_rows.append([pname, len(dpr),
                         round(float(np.exp(b)), 2),
                         round(float(np.exp(b - 1.96 * se)), 2),
                         round(float(np.exp(b + 1.96 * se)), 2)])
    print(f"    S4b 谏内 引据vs析势 {pname:<10} n={len(dpr):<5} OR={np.exp(b):.2f}")
write_csv("analysis/TableS4b_rem_cit_vs_sit.csv",
          ["period", "n", "cit_OR", "cit_lo", "cit_hi"], s4b_rem_rows)

# ---- S4c：谏内三个引据主类相对析势明理的 role-adjusted OR（三个独立模型，四类身份）----
d_rem = df[(df["advice_type"] == "谏") & (df["gt_core_category"].isin(["引据劝谏", "析势明理"]))].copy()
s4c_rows = [["main_class", "OR", "lo", "hi"]]
for mc in ["引经据典", "引史为鉴", "引礼正名"]:
    d2 = d_rem[(d_rem["gt_main_category"] == mc) | (d_rem["gt_core_category"] == "析势明理")].copy()
    Xc = pd.DataFrame({"const": 1.0}, index=d2.index)
    Xc["T"] = (d2["gt_main_category"] == mc).astype(float)
    for v in ["sm", "st", "ot"]:
        Xc["R_" + v] = (d2["adviser_class"].map(ROLE4) == v).astype(float)
    mc_mod = Logit(d2["accepted"].values, Xc).fit(
        cov_type="cluster", cov_kwds={"groups": d2["grp"].values},
        use_t=False, maxiter=300, disp=0)
    b = mc_mod.params["T"]; se = mc_mod.bse["T"]
    orv, lo, hi = (float(np.exp(b)), float(np.exp(b - 1.96 * se)), float(np.exp(b + 1.96 * se)))
    s4c_rows.append([mc, round(orv, 2), round(lo, 2), round(hi, 2)])
    print(f"    S4c {mc} OR={orv:.2f}  95%CI={lo:.2f}-{hi:.2f}"
          f"（论文标注 1.62 / 1.82 / 1.97）")
write_csv("analysis/TableS4c_rem_citation_main_classes.csv", s4c_rows[0], s4c_rows[1:])

# ============================================================
# 图源数据：Fig 3（策略/功能分布）、Fig 4（完全采纳率 + 聚类自助区间）
# Fig 5 的敏感性 OR 见 S3。
# ============================================================
STRAT_CN = {"cit": "引据劝谏", "sit": "析势明理", "dir": "直谏诤言", "plan": "谋略进策",
            "emo": "情感动君", "ind": "诱导劝服", "ben": "德政安民", "tac": "权术驭下",
            "acc": "告发检举"}
STRAT_ORDER9 = ["cit", "sit", "dir", "plan", "emo", "ind", "ben", "tac", "acc"]

# Fig 3a：九策略频次
_strat_cnt = collections.Counter(r["gt_core_category"] for r in recs)
fig3a = [[STRAT_EN[s], STRAT_CN[s], _strat_cnt[s], f"{_strat_cnt[s]/N_ALL*100:.2f}"]
         for s in STRAT_ORDER9]
write_csv("analysis/Fig3a_strategy_frequency.csv",
          ["strategy_en", "strategy_cn", "n", "percent"], fig3a)

# Fig 3b：功能 × 策略交叉表（观测频次 + Pearson 残差）
func_cn = {"rem": "谏", "cou": "策", "per": "说", "rep": "对"}
func_order = ["rem", "cou", "per", "rep"]
_ct = pd.crosstab(df["func"], df["strat"]).reindex(index=func_order, columns=STRAT_ORDER9).fillna(0).astype(int)
_exp = _ct.values.sum() * np.outer(_ct.sum(axis=1).values / _ct.values.sum(),
                                   _ct.sum(axis=0).values / _ct.values.sum())
_resid = pd.DataFrame((_ct.values - _exp) / np.sqrt(_exp), index=_ct.index, columns=_ct.columns)
fig3b = []
for f in func_order:
    for s in STRAT_ORDER9:
        fig3b.append([func_cn[f], STRAT_CN[s], int(_ct.loc[f, s]), round(float(_resid.loc[f, s]), 2)])
write_csv("analysis/Fig3b_function_strategy.csv",
          ["function", "strategy", "n", "pearson_residual"], fig3b)

# Fig 4：完全采纳率 + 聚类自助 95% 区间（2000 次，seed 20261118）
rng = np.random.default_rng(20261118)
def boot_rate(d, col, val):
    groups = d["grp"].unique()
    rates = []
    for _ in range(2000):
        gs = rng.choice(groups, size=len(groups), replace=True)
        sub = d[d["grp"].isin(gs)]
        sub = sub[sub[col] == val]
        rates.append(sub["accepted"].mean() if len(sub) else np.nan)
    a = np.array(rates)
    return round(float(np.nanpercentile(a, 2.5)), 3), round(float(np.nanpercentile(a, 97.5)), 3)

def fig4_rows(d, col, order, cnmap):
    rows = []
    for v in order:
        sub = d[d[col] == v]
        n = len(sub); rate = sub["accepted"].mean() if n else np.nan
        lo, hi = boot_rate(d, col, v)
        rows.append([cnmap.get(v, v), n, round(float(rate), 3), lo, hi])
    return rows

fig4a = fig4_rows(df, "func", func_order, func_cn)
write_csv("analysis/Fig4a_rate_by_function.csv",
          ["function", "n", "rate", "boot_lo", "boot_hi"], fig4a)
fig4b = fig4_rows(df, "strat", STRAT_ORDER9, STRAT_CN)
write_csv("analysis/Fig4b_rate_by_strategy.csv",
          ["strategy", "n", "rate", "boot_lo", "boot_hi"], fig4b)
role_cn = {"rg": "臣(泛称)", "rs": "谋士策士", "rm": "卿相重臣", "re": "使者", "ro": "其他",
           "mil": "将领武职", "loc": "地方官", "roy": "宗室外戚", "com": "庶民士人", "att": "近侍内臣"}
fig4c = fig4_rows(df, "role", ["rg", "rs", "rm", "re", "mil", "loc", "roy", "com", "att", "ro"], role_cn)
write_csv("analysis/Fig4c_rate_by_role.csv",
          ["role", "n", "rate", "boot_lo", "boot_hi"], fig4c)
# Fig 4d：全样本 vs 谏内，按策略
fig4d = []
for s in STRAT_ORDER9:
    pool = df[df["strat"] == s]
    rems = df[(df["strat"] == s) & (df["func"] == "rem")]
    fig4d.append([STRAT_CN[s],
                  int(pool["accepted"].sum()), len(pool),
                  int(rems["accepted"].sum()), len(rems)])
write_csv("analysis/Fig4d_strategy_pooled_vs_rem.csv",
          ["strategy", "pooled_acc", "pooled_n", "rem_acc", "rem_n"], fig4d)
print("图源数据已写入 analysis/（Fig3a/Fig3b/Fig4a/Fig4b/Fig4c/Fig4d）")

print("\n完成。")
