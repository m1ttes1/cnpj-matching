"""
CNPJ Reconciliation Pipeline
Input:  two CSV files (fornecedores + base de referência)
Output: Excel report with sheets: matched, fuzzy_matched, unmatched
"""
import argparse
import re
import sys
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz, process


def normalize_cnpj(cnpj: str) -> str:
    """Remove pontuação e retorna string de 14 dígitos. Retorna '' se inválido."""
    if not isinstance(cnpj, str):
        cnpj = str(cnpj)
    digits = re.sub(r"\D", "", cnpj)
    return digits if len(digits) == 14 else ""


def load_and_normalize(
    path: str | Path, cnpj_col: str, name_col: str
) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str, encoding="utf-8-sig")
    df = df.rename(columns={cnpj_col: "cnpj_raw", name_col: "razao_social"})
    df["cnpj_norm"] = df["cnpj_raw"].apply(normalize_cnpj)
    invalid = df["cnpj_norm"] == ""
    if invalid.any():
        print(f"  ⚠ {invalid.sum()} CNPJs inválidos removidos de {Path(path).name}")
    return df[~invalid].reset_index(drop=True)


def exact_match(
    df_source: pd.DataFrame, df_ref: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    merged = df_source.merge(
        df_ref[["cnpj_norm", "razao_social"]].rename(
            columns={"razao_social": "razao_social_ref"}
        ),
        on="cnpj_norm",
        how="left",
        indicator=True,
    )
    matched = merged[merged["_merge"] == "both"].drop(columns=["_merge"])
    matched = matched.assign(match_type="exact", match_score=100.0)
    unmatched = merged[merged["_merge"] == "left_only"].drop(
        columns=["_merge", "razao_social_ref"]
    )
    return matched, unmatched


def fuzzy_match(
    df_unmatched: pd.DataFrame,
    df_ref: pd.DataFrame,
    threshold: int = 85,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    ref_names = df_ref["razao_social"].tolist()
    fuzzy_rows = []
    still_unmatched_idx = []

    for idx, row in df_unmatched.iterrows():
        result = process.extractOne(
            row["razao_social"], ref_names, scorer=fuzz.token_sort_ratio
        )
        if result and result[1] >= threshold:
            best_match_name, score, match_idx = result
            ref_row = df_ref.iloc[match_idx]
            fuzzy_rows.append({
                **row.to_dict(),
                "razao_social_ref": best_match_name,
                "cnpj_ref": ref_row["cnpj_norm"],
                "match_type": "fuzzy",
                "match_score": round(score, 1),
            })
        else:
            still_unmatched_idx.append(idx)

    fuzzy_matched = pd.DataFrame(fuzzy_rows) if fuzzy_rows else pd.DataFrame()
    still_unmatched = df_unmatched.loc[still_unmatched_idx]
    return fuzzy_matched, still_unmatched


def generate_report(
    matched: pd.DataFrame,
    fuzzy_matched: pd.DataFrame,
    unmatched: pd.DataFrame,
    output_path: str | Path,
) -> None:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    total = len(matched) + len(fuzzy_matched) + len(unmatched)
    match_rate = (len(matched) + len(fuzzy_matched)) / total * 100 if total else 0

    print(f"\n{'='*50}")
    print(f"  RELATÓRIO FINAL")
    print(f"{'='*50}")
    print(f"  Total processado : {total:>6}")
    print(f"  Match exato      : {len(matched):>6} ({len(matched)/total*100:.1f}%)")
    print(f"  Match fuzzy      : {len(fuzzy_matched):>6} ({len(fuzzy_matched)/total*100:.1f}%)")
    print(f"  Não encontrado   : {len(unmatched):>6} ({len(unmatched)/total*100:.1f}%)")
    print(f"  Match rate total : {match_rate:.1f}%")
    print(f"{'='*50}")

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        matched.to_excel(writer, sheet_name="matched", index=False)
        if not fuzzy_matched.empty:
            fuzzy_matched.to_excel(writer, sheet_name="fuzzy_matched", index=False)
        else:
            pd.DataFrame(columns=["cnpj_norm", "razao_social", "match_score"]).to_excel(
                writer, sheet_name="fuzzy_matched", index=False
            )
        unmatched.to_excel(writer, sheet_name="unmatched", index=False)

    print(f"\n  Relatório salvo: {output_path}\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="CNPJ Reconciliation Pipeline",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--source", required=True)
    parser.add_argument("--reference", required=True)
    parser.add_argument("--output", default="output/resultado.xlsx")
    parser.add_argument("--threshold", type=int, default=85)
    parser.add_argument("--source-cnpj-col", default="cnpj")
    parser.add_argument("--source-name-col", default="razao_social")
    parser.add_argument("--ref-cnpj-col", default="cnpj")
    parser.add_argument("--ref-name-col", default="razao_social")
    args = parser.parse_args()

    print(f"\nCNPJ Matching Pipeline")
    print(f"  Source    : {args.source}")
    print(f"  Reference : {args.reference}")
    print(f"  Threshold : {args.threshold}")

    print("\n[1/4] Carregando e normalizando dados...")
    df_source = load_and_normalize(args.source, args.source_cnpj_col, args.source_name_col)
    df_ref    = load_and_normalize(args.reference, args.ref_cnpj_col, args.ref_name_col)
    print(f"  Source: {len(df_source)} registros | Referência: {len(df_ref)} registros")

    print("\n[2/4] Match exato por CNPJ...")
    matched, unmatched = exact_match(df_source, df_ref)
    print(f"  Matches exatos: {len(matched)} | Não resolvidos: {len(unmatched)}")

    print(f"\n[3/4] Fuzzy match por razão social (threshold={args.threshold})...")
    fuzzy_matched, still_unmatched = fuzzy_match(unmatched, df_ref, args.threshold)
    print(f"  Matches fuzzy: {len(fuzzy_matched)} | Não encontrados: {len(still_unmatched)}")

    print("\n[4/4] Gerando relatório...")
    generate_report(matched, fuzzy_matched, still_unmatched, args.output)


if __name__ == "__main__":
    main()
