# -*- coding: utf-8 -*-
"""四维度验证信度：第二标注与既有标注对比，计算一致率 + Cohen's κ。

用法：
  1. 第二标注（独立复核）对 sample_500_independent.jsonl 逐条判断四维度标签，
     把与既有标签不同的改判写入 OVERRIDES（advice_id -> {字段: 复核值}）。
  2. 运行本脚本，输出逐维度一致率与 κ。

维度：advice_type（功能）/ gt_core_category（核心策略）/
     response_decision（反馈）/ adviser_class（进言者身份）
"""
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
LABELED = os.path.join(BASE, "sample_500_labeled.jsonl")

# 第二标注的改判（其余条目认同既有标签）
# 结构：advice_id -> {字段: 复核值}
OVERRIDES = {
    # 核心策略：依据进言文本的主动作重判
    "sj_a082": {"gt_core_category": "析势明理"},   # 韩信请为假王，据"齐边楚、权轻"情势推演，非德政安民
    "sj_a738": {"gt_core_category": "情感动君"},   # 缇萦愿入身为官婢赎父罪，自请效命/情感诉求，非谋略进策
    "sj_a167": {"gt_core_category": "析势明理"},   # 栗腹据长平之败推赵可伐，属情势推理，非直谏诤言
    "hhs_a614": {"gt_core_category": "谋略进策"},  # 夏育请征幽州兵出塞击鲜卑，属军事进策，非德政安民
    # 进言者身份：依据人物角色纠正"宗室外戚"误标
    "hs_a161": {"adviser_class": "谋士策士"},      # 张良（留侯，谋臣），非宗室外戚
    "hs_a365": {"adviser_class": "将领武职"},      # 赵充国（后将军），非宗室外戚
    "hs_a392": {"adviser_class": "臣(泛称)"},      # 疏广（太子太傅），非宗室外戚
}

DIMS = [("advice_type", "advice function"),
        ("gt_core_category", "core strategy"),
        ("response_decision", "response category"),
        ("adviser_class", "adviser role")]


def kappa(a, b):
    """Cohen's kappa for two label sequences."""
    labels = sorted(set(a) | set(b))
    n = len(a)
    po = sum(1 for x, y in zip(a, b) if x == y) / n
    pe = sum((a.count(l) / n) * (b.count(l) / n) for l in labels)
    return (po - pe) / (1 - pe) if (1 - pe) != 0 else 1.0, po


def main():
    rows = [json.loads(l) for l in open(LABELED, encoding="utf-8") if l.strip()]
    second = []
    for r in rows:
        d = dict(r)
        for k, v in OVERRIDES.get(r["advice_id"], {}).items():
            d[k] = v
        second.append(d)

    print(f"验证样本量 = {len(rows)}，第二标注改判条数 = {len(OVERRIDES)}")
    print("\n=== 逐维度一致率与 Cohen's κ ===")
    for field, label in DIMS:
        a = [r[field] for r in rows]
        b = [r[field] for r in second]
        k, po = kappa(a, b)
        diff = [(rows[i]["advice_id"], a[i], b[i]) for i in range(len(a)) if a[i] != b[i]]
        agree = sum(1 for x, y in zip(a, b) if x == y)
        print(f"\n【{label}】一致率 = {po:.3f} ({agree}/{len(a)})，Cohen's κ = {k:.3f}")
        for aid, x, y in diff:
            print(f"    改判: {aid}: {x} -> {y}")


if __name__ == "__main__":
    main()
