# -*- coding: utf-8 -*-
"""抽取 500 条分层随机验证样本（按 source 比例分层，最大余数法保证恰为 500），
供四维度（功能 / 核心策略 / 反馈 / 进言者身份）独立复核。

产出：
  verification/sample_500_independent.jsonl  —— 仅原文字段，供独立判断
  verification/sample_500_labeled.jsonl      —— 原文字段 + 四维度标签
  analysis/TableS2_verification_sample.csv   —— S2：分维度验证样本量
"""
import json
import os
import csv
import random
from collections import defaultdict

BASE = os.path.dirname(os.path.abspath(__file__)) + "/"
SRC = BASE + "data/advice_corpus.jsonl"
OUT_DIR = BASE + "verification/"
ANALYSIS = BASE + "analysis/"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(ANALYSIS, exist_ok=True)

random.seed(42)
SAMPLE_N = 500

rows = [json.loads(l) for l in open(SRC, encoding="utf-8") if l.strip()]
N = len(rows)

by_source = defaultdict(list)
for r in rows:
    by_source[r["source"]].append(r)

# 按 source 比例分层 + 最大余数法，保证恰为 500
sources = sorted(by_source)
quota = {s: len(by_source[s]) * SAMPLE_N / N for s in sources}
# 最大余数法：先取 floor，再把剩余名额按小数部分从大到小分配，保证恰为 500
floor = {s: int(quota[s]) for s in sources}
remaining = SAMPLE_N - sum(floor.values())
order = sorted(sources, key=lambda s: -(quota[s] - floor[s]))
for s in order[:remaining]:
    floor[s] += 1

sample = []
for s in sources:
    sample.extend(random.sample(by_source[s], min(floor[s], len(by_source[s]))))

# 去重（按 advice_id）并重排回原顺序
sample_ids = {r["advice_id"] for r in sample}
sample = [r for r in rows if r["advice_id"] in sample_ids]

REVIEW_FIELDS = ["advice_id", "source", "chapter", "adviser", "addressee", "advice_text"]
LABEL_FIELDS = ["advice_type", "gt_core_category", "response_decision", "adviser_class"]

with open(OUT_DIR + "sample_500_independent.jsonl", "w", encoding="utf-8") as f:
    for r in sample:
        f.write(json.dumps({k: r[k] for k in REVIEW_FIELDS}, ensure_ascii=False) + "\n")
with open(OUT_DIR + "sample_500_labeled.jsonl", "w", encoding="utf-8") as f:
    for r in sample:
        f.write(json.dumps({**{k: r[k] for k in REVIEW_FIELDS},
                            **{k: r[k] for k in LABEL_FIELDS}}, ensure_ascii=False) + "\n")

# S2：分维度验证样本量
DIMS = [("advice_type", "advice function"),
        ("gt_core_category", "core strategy"),
        ("response_decision", "response category"),
        ("adviser_class", "adviser role")]
with open(ANALYSIS + "TableS2_verification_sample.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["dimension", "n_verified"])
    for field, label in DIMS:
        w.writerow([label, sum(1 for r in sample if r.get(field) not in (None, ""))])

print(f"验证样本 n = {len(sample)}（目标 {SAMPLE_N}，占全库 {len(sample)/N*100:.1f}%）")
cnt = defaultdict(int)
for r in sample:
    cnt[r["source"]] += 1
print("按 source 分布：")
for k, v in sorted(cnt.items(), key=lambda x: -x[1]):
    print(f"  {k}: {v}")
