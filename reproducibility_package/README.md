# Dilemmas of Counsel in Early China — reproducibility package

This folder contains the data, analysis scripts, and verification materials for the manuscript *Dilemmas of counsel in early China: which upward advice wins acceptance?* (submission to *Humanities and Social Sciences Communications*).

## Structure

```text
├── data/
│   └── advice_corpus.jsonl     # 5,160 advice records (analysis input)
├── analyse.py                         # Tables 3–6 and supplementary CSV outputs
├── make_verification_sample.py        # 500-record verification sample (Table S2)
├── make_supplementary.py              # Supplementary_Information.docx
├── requirements.txt
├── Supplementary_Prompts.md           # Coding prompts (Supplementary Note 1)
├── analysis/                          # Output CSVs for Tables S1–S4 and figure source data
├── verification/
│   ├── sample_500_independent.jsonl   # Source fields for independent checking
│   ├── sample_500_labeled.jsonl       # Source fields + four coding dimensions
│   ├── verify_kappa.py                # Agreement rates and Cohen's κ
│   └── _merge_review.py
├── figures/figS1.png                  # Supplementary Fig. S1
└── LICENSE
```

## Reproduce

Python 3.9+ (reported analysis used Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, pandas 2.2.3, statsmodels 0.14+).

```bash
pip install -r requirements.txt

# Main analysis: Tables 3–6 + Supplementary Tables S1, S3, S4a-c and figure source data
python analyse.py

# Recreate the 500-record verification sample and Table S2 (seed 42)
python make_verification_sample.py

# Agreement rates and Cohen's κ for the second annotation
python verification/verify_kappa.py

# Rebuild Supplementary_Information.docx from analysis CSVs and prompts
python make_supplementary.py
```

`analyse.py` reads `data/advice_corpus.jsonl` and writes CSV files into `analysis/`. The main analysis uses cluster-robust logistic regression with `event_id` (narrative episode group) as the clustering unit.

## Data fields

`advice_id` / `event_id`, `source`, `chapter`, `block_id`, `adviser`, `adviser_role`, `addressee`, `advice_text`, `response_text`, `advice_type` (function), `gt_core_category` (strategy), `gt_main_category`, `response_decision`, `adviser_class`, `event_era`, `event_era_reviewed`, `event_era_original`, `chronology_review_status`, etc.

## Notes

- Corpus and analysis outputs are described in the manuscript's Data availability statement.
- Raw texts were obtained from the Shidian Guji digital repository (*Sibu Congkan* and *Baina* editions); source and edition positions are retained in the data.
