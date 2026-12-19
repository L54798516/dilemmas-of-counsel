# -*- coding: utf-8 -*-
"""临时：把 500 条验证样本与主数据 join，输出可读的复核文本。"""
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
main = {}
for l in open(os.path.join(BASE, "..", "data", "advice_corpus.jsonl"), encoding="utf-8"):
    if l.strip():
        r = json.loads(l)
        main[r["advice_id"]] = r

samp = [json.loads(l) for l in open(os.path.join(BASE, "sample_500_labeled.jsonl"), encoding="utf-8") if l.strip()]

with open(os.path.join(BASE, "_review.txt"), "w", encoding="utf-8") as f:
    for s in samp:
        r = main.get(s["advice_id"], {})
        f.write("=" * 100 + "\n")
        f.write(f"id={s['advice_id']} | 源={s.get('source')} | 进言者={s.get('adviser')}"
                f" | 受言者={s.get('addressee')} | 受言者身份={r.get('addressee_role')}\n")
        f.write(f"[现有标签] 功能={s['advice_type']} | 核心策略={s['gt_core_category']}"
                f" | 反馈={s['response_decision']} | 身份={s['adviser_class']} | 主类={r.get('gt_main_category')}\n")
        f.write(f"进言文：{s.get('advice_text')}\n")
        f.write(f"反馈文：{r.get('response_text')}\n")

print("ok", len(samp))
