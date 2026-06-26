# CNPJ Matching Pipeline

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![pandas](https://img.shields.io/badge/pandas-2.2-150458?style=flat-square&logo=pandas)](https://pandas.pydata.org)
[![rapidfuzz](https://img.shields.io/badge/rapidfuzz-3.9-green?style=flat-square)](https://github.com/maxbachmann/RapidFuzz)

Python script that reconciles vendor lists against a reference database — CNPJ exact match first, fuzzy match on `razão social` for unresolved records.

## Problem

Reconciling 500+ vendor CNPJs against external databases took ~3 hours per cycle in Excel: VLOOKUP across mismatched CNPJ formats (with/without punctuation), manual review of near-matches, no audit trail.

## Solution

Automated pipeline:
1. **Normalize** all CNPJs to 14-digit strings
2. **Exact match** on CNPJ
3. **Fuzzy match** (`rapidfuzz`, configurable threshold) on `razão social` for unmatched records
4. **Excel report** with three sheets: `matched`, `fuzzy_matched`, `unmatched`

## Results

| Metric | Value |
|--------|-------|
| Runtime | ~8 minutes (from ~3 hours) |
| Exact match rate | 91.2% |
| Fuzzy match rate | 7.1% |
| **Total match rate** | **98.3%** |

## Stack

`Python 3.11` · `pandas` · `rapidfuzz` · `openpyxl`

## Usage

```bash
pip install -r requirements.txt

# Generate sample data
python generate_sample_data.py

# Run matching
python cnpj_matching.py \
  --source data/sample_fornecedores.csv \
  --reference data/sample_base_referencia.csv \
  --output output/resultado.xlsx \
  --threshold 85
```

## Sample Data

`data/` includes synthetic datasets with realistic CNPJ format variations:
- `sample_fornecedores.csv` — 50 vendor records (30 exact match, 15 fuzzy match, 5 unmatched)
- `sample_base_referencia.csv` — 200 reference records
