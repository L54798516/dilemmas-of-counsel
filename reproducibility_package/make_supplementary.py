# -*- coding: utf-8 -*-
"""生成 Supplementary Information docx（Note 1 + Table S1--S4 + Fig S1）。

输入：
  analysis/TableS1..S4c 各 CSV、Supplementary_Prompts.md、figures/figS1.png
输出：
  Supplementary_Information.docx
"""
import csv
import os
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.oxml.ns import qn
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH

BASE = os.path.dirname(os.path.abspath(__file__))
ANALYSIS = os.path.join(BASE, "analysis")
OUT = os.path.join(BASE, "Supplementary_Information.docx")
FIG = os.path.join(BASE, "figures", "figS1.png")

STRAT_EN = {
    "引据劝谏": "Citation-based argument",
    "析势明理": "Situational reasoning",
    "直谏诤言": "Direct criticism",
    "谋略进策": "Strategic planning",
    "情感动君": "Emotional appeal",
    "诱导劝服": "Inducement",
    "德政安民": "Benevolent governance",
    "权术驭下": "Tactical control",
    "告发检举": "Accusation",
}
ERA_EN = {
    "春秋": "Spring and Autumn",
    "战国": "Warring States",
    "秦": "Qin",
    "西汉": "Western Han",
    "东汉": "Eastern Han",
    "三国": "Three Kingdoms",
    "先秦": "Pre-Qin",
}
PERIOD_EN = {
    "先秦(春秋战国)": "Pre-Qin (Spring and Autumn\u2013Warring States)",
    "秦汉三国": "Qin\u2013Han\u2013Three Kingdoms",
}
CIT_EN = {
    "引经据典": "Citing the classics",
    "引史为鉴": "Citing history as precedent",
    "引礼正名": "Citing ritual to fix status",
}
SPEC_EN = {
    "baseline": "Baseline",
    "matched source subset": "Matched source subset",
    "source fixed effects": "Source fixed effects",
    "ruler addressees": "Ruler addressees",
    "exclude partial acceptance": "Excluding partial acceptance",
    "full or partial accepted = 1": "Full or partial accepted = 1",
    "exact deduplication": "Exact deduplication",
    "period fixed effects": "Period fixed effects",
}


def read_csv(name):
    with open(os.path.join(ANALYSIS, name), encoding="utf-8") as f:
        return list(csv.reader(f))


def set_ea(run, font="Times New Roman", size=None):
    """为 run 设置西文与东亚字体。"""
    run.font.name = font
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "SimSun")
    if size is not None:
        run.font.size = Pt(size)


def add_heading(doc, text, level=1):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = True
    run.font.color.rgb = RGBColor(0, 0, 0)
    if level == 0:
        set_ea(run, size=15)
    elif level == 1:
        set_ea(run, size=13)
    else:
        set_ea(run, size=11.5)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    return p


def add_para(doc, text, bold=False, italic=False, size=10.5):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    set_ea(run, size=size)
    return p


def add_table(doc, header, rows, col_widths=None, font_size=9):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, h in enumerate(header):
        hdr[i].text = ""
        run = hdr[i].paragraphs[0].add_run(h)
        run.bold = True
        set_ea(run, size=font_size)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            run = cells[i].paragraphs[0].add_run(str(v))
            set_ea(run, size=font_size)
    if col_widths:
        for i, w in enumerate(col_widths):
            for r in t.rows:
                r.cells[i].width = Inches(w)
    return t


def fmt_ci(orv, lo, hi):
    return f"{float(orv):.2f} ({float(lo):.2f}\u2013{float(hi):.2f})"


# ---------------------------------------------------------------------------
doc = Document()
# 页边距
for s in doc.sections:
    s.left_margin = Inches(0.9)
    s.right_margin = Inches(0.9)
    s.top_margin = Inches(0.9)
    s.bottom_margin = Inches(0.9)

normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(10.5)
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "SimSun")

# 标题
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Supplementary Information")
r.bold = True
set_ea(r, size=16)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Dilemmas of Counsel in Early China: Which Upward Advice Wins Acceptance?")
r.italic = True
set_ea(r, size=11)

# ---------------------------------------------------------------------------
# Supplementary Note 1
# ---------------------------------------------------------------------------
add_heading(doc, "Supplementary Note 1. Grounded-theory coding prompts", level=1)

note_lines = []
with open(os.path.join(BASE, "Supplementary_Prompts.md"), encoding="utf-8") as f:
    note_lines = f.read().splitlines()

in_code = False
for line in note_lines:
    if line.strip().startswith("```"):
        in_code = not in_code
        continue
    if line.startswith("# "):
        continue  # 跳过原 md 的一级标题（已在上面写了 SI 标题）
    if line.startswith("## "):
        add_heading(doc, line[3:].strip(), level=2)
    elif line.startswith("### "):
        add_heading(doc, line[4:].strip(), level=3)
    elif in_code:
        p = doc.add_paragraph()
        run = p.add_run(line if line else " ")
        run.font.name = "Courier New"
        run._element.rPr.rFonts.set(qn("w:eastAsia"), "SimSun")
        run.font.size = Pt(8.5)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.left_indent = Inches(0.2)
    elif line.strip() == "":
        continue
    else:
        add_para(doc, line)

# ---------------------------------------------------------------------------
# Supplementary Table S1
# ---------------------------------------------------------------------------
add_heading(doc, "Supplementary Table S1. The 72 main classes, their core strategies, and frequencies", level=1)
s1 = read_csv("TableS1_strategy_mapping.csv")
s1_rows = [[r[0], STRAT_EN.get(r[1], r[1]), r[2], r[3]] for r in s1[1:]]
add_table(doc, ["Main class", "Core strategy", "n", "%"], s1_rows,
          col_widths=[1.8, 2.0, 0.7, 0.7])
add_para(doc, "Main classes are the Chinese coding labels; core strategies follow the terms in Table 2 of the main text.", italic=True, size=9)

# ---------------------------------------------------------------------------
# Supplementary Table S2
# ---------------------------------------------------------------------------
add_heading(doc, "Supplementary Table S2. Verification sample sizes by dimension", level=1)
s2 = read_csv("TableS2_verification_sample.csv")
s2_rows = [[r[0].capitalize(), r[1]] for r in s2[1:]]
add_table(doc, ["Dimension", "n verified"], s2_rows, col_widths=[2.0, 1.0])
add_para(doc, "Two verifiers independently checked each dimension record by record against the source text and the coding definitions.", italic=True, size=9)

# ---------------------------------------------------------------------------
# Supplementary Table S3
# ---------------------------------------------------------------------------
add_heading(doc, "Supplementary Table S3. Adjusted odds ratios of the function contrasts across seven specifications", level=1)
s3 = read_csv("TableS3_sensitivity_ORs.csv")
s3_rows = []
for r in s3[1:]:
    spec = SPEC_EN.get(r[0], r[0])
    s3_rows.append([spec, r[1],
                    fmt_ci(r[2], r[3], r[4]),
                    fmt_ci(r[5], r[6], r[7]),
                    fmt_ci(r[8], r[9], r[10])])
add_table(doc, ["Specification", "n", "Counsel OR (95% CI)", "Persuasion OR (95% CI)", "Replies OR (95% CI)"],
          s3_rows, col_widths=[2.2, 0.6, 1.4, 1.5, 1.4])
add_para(doc, "Each model includes function, strategy, and role; the reference is remonstrance. OR, adjusted odds ratio; CI, episode-group-clustered pointwise confidence interval.", italic=True, size=9)

# ---------------------------------------------------------------------------
# Supplementary Table S4a
# ---------------------------------------------------------------------------
add_heading(doc, "Supplementary Table S4a. Function contrasts with period fixed effects", level=1)
s4a = read_csv("TableS4a_period_fe.csv")
s4a_rows = []
for r in s4a[1:]:
    s4a_rows.append([SPEC_EN.get(r[0], r[0]), r[1],
                     fmt_ci(r[2], r[3], r[4]),
                     fmt_ci(r[5], r[6], r[7]),
                     fmt_ci(r[8], r[9], r[10])])
add_table(doc, ["Specification", "n", "Counsel OR (95% CI)", "Persuasion OR (95% CI)", "Replies OR (95% CI)"],
          s4a_rows, col_widths=[2.2, 0.6, 1.4, 1.5, 1.4])
add_para(doc, "A single dummy distinguishes the Spring and Autumn\u2013Warring States period from the Qin\u2013Han\u2013Three Kingdoms period.", italic=True, size=9)

# ---------------------------------------------------------------------------
# Supplementary Table S4b
# ---------------------------------------------------------------------------
add_heading(doc, "Supplementary Table S4b. Era audit and period-stratified estimates", level=1)

add_heading(doc, "S4b.1 Era audit", level=2)
audit = read_csv("TableS4b_era_audit.csv")
audit_rows = []
for r in audit[1:]:
    era = ERA_EN.get(r[0], r[0])
    detail = "; ".join(
        f"{ERA_EN.get(k.split(':')[0], k.split(':')[0])}: {k.split(':', 1)[1]}"
        for k in r[2].split("; "))
    audit_rows.append([era, r[1], detail])
add_table(doc, ["Event era (label)", "n all", "Audited era breakdown"], audit_rows,
          col_widths=[1.5, 0.6, 3.0])
add_para(doc, "The event-era label and its audited sub-range are recorded separately; the label is used only for the period-stratified sensitivity analyses below.", italic=True, size=9)

add_heading(doc, "S4b.2 Period-stratified function contrasts", level=2)
ps = read_csv("TableS4b_period_stratified.csv")
ps_rows = []
for r in ps[1:]:
    ps_rows.append([PERIOD_EN.get(r[0], r[0]), r[1],
                    fmt_ci(r[2], r[3], r[4]),
                    fmt_ci(r[5], r[6], r[7]),
                    fmt_ci(r[8], r[9], r[10])])
add_table(doc, ["Period", "n", "Counsel OR (95% CI)", "Persuasion OR (95% CI)", "Replies OR (95% CI)"],
          ps_rows, col_widths=[2.2, 0.6, 1.4, 1.5, 1.4])

add_heading(doc, "S4b.3 Within-remonstrance citation-based vs situational reasoning, by period", level=2)
rc = read_csv("TableS4b_rem_cit_vs_sit.csv")
rc_rows = [[PERIOD_EN.get(r[0], r[0]), r[1], fmt_ci(r[2], r[3], r[4])] for r in rc[1:]]
add_table(doc, ["Period", "n", "Citation-based OR (95% CI)"], rc_rows,
          col_widths=[2.4, 0.6, 1.6])
add_para(doc, "Within remonstrance, role-adjusted odds ratio of citation-based argument relative to situational reasoning. Roles use four merged categories to reduce sparsity.", italic=True, size=9)

# ---------------------------------------------------------------------------
# Supplementary Table S4c
# ---------------------------------------------------------------------------
add_heading(doc, "Supplementary Table S4c. Role-adjusted odds ratios of citation sub-classes relative to situational reasoning within remonstrance", level=1)
s4c = read_csv("TableS4c_rem_citation_main_classes.csv")
s4c_rows = [[CIT_EN.get(r[0], r[0]), fmt_ci(r[1], r[2], r[3])] for r in s4c[1:]]
add_table(doc, ["Main class", "OR (95% CI)"], s4c_rows, col_widths=[2.4, 1.8])
add_para(doc, "Within remonstrance, role-adjusted odds ratio relative to situational reasoning as reference.", italic=True, size=9)

# ---------------------------------------------------------------------------
# Supplementary Figure S1
# ---------------------------------------------------------------------------
add_heading(doc, "Supplementary Figure S1. Three-stage coding and illustrative examples of the nine core rhetorical strategies", level=1)
if os.path.exists(FIG):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(FIG, width=Inches(6.3))
add_para(doc, "Selected excerpts from classical Chinese texts trace the progression from source text (L0) through open codes (L1), intermediate classes (L3), and main classes (L4) to core strategies (L5). Colors distinguish the nine strategies. The initial grouping step (L2) is omitted. The figure labels Citation-based strategy, Situation-and-principle analysis, Direct remonstrance, Strategic counsel, Persuasive inducement, Virtuous governance, and Accusation and exposure correspond respectively to citation-based argument, situational reasoning, direct criticism, strategic planning, inducement, benevolent governance, and accusation in the main text.",
         italic=True, size=9)

doc.save(OUT)
print("已生成：", OUT)
