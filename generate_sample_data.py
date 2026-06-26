"""
Gera dados sintéticos realistas para demonstração do CNPJ Matching Pipeline.
Saída: data/sample_fornecedores.csv e data/sample_base_referencia.csv
"""
import random
from pathlib import Path
import pandas as pd

random.seed(42)

TIPOS_EMPRESA = ["LTDA", "S.A.", "ME", "EIRELI", "S/A", "EPP"]
RAMOS = ["COMERCIO", "SERVICOS", "INDUSTRIA", "LOGISTICA", "TECNOLOGIA",
         "CONSTRUCAO", "ALIMENTACAO", "SAUDE", "EDUCACAO", "CONSULTORIA"]
NOMES = ["ALFA", "BETA", "GAMMA", "DELTA", "OMEGA", "SIGMA", "APEX", "NOVA",
         "PRO", "TECH", "DATA", "MAX", "PLUS", "PRIME", "GOLD", "STAR",
         "SUL", "NORTE", "LESTE", "OESTE", "BRASIL", "NACIONAL", "GLOBAL"]


def gerar_cnpj() -> str:
    base = [random.randint(0, 9) for _ in range(8)] + [0, 0, 0, 1]
    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma1 = sum(d * p for d, p in zip(base, pesos1))
    d1 = 0 if soma1 % 11 < 2 else 11 - soma1 % 11
    pesos2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma2 = sum(d * p for d, p in zip(base + [d1], pesos2))
    d2 = 0 if soma2 % 11 < 2 else 11 - soma2 % 11
    return "".join(map(str, base + [d1, d2]))


def formatar_cnpj(d: str, style: int = 0) -> str:
    if style == 1:
        return d
    return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"


def gerar_razao_social() -> str:
    return f"{random.choice(NOMES)} {random.choice(NOMES)} {random.choice(RAMOS)} {random.choice(TIPOS_EMPRESA)}"


def introduzir_variacao_nome(nome: str) -> str:
    variacao = random.choice(["abrev", "typo", "ordem", "original"])
    if variacao == "abrev":
        palavras = nome.split()
        if len(palavras) > 2:
            idx = random.randint(0, len(palavras) - 1)
            palavras[idx] = palavras[idx][:3] + "."
        return " ".join(palavras)
    elif variacao == "typo":
        idx = random.randint(0, len(nome) - 1)
        chars = list(nome)
        chars[idx] = random.choice("AEIOU")
        return "".join(chars)
    elif variacao == "ordem":
        palavras = nome.split()
        if len(palavras) > 2:
            palavras = palavras[-1:] + palavras[:-1]
        return " ".join(palavras)
    return nome


def main():
    Path("data").mkdir(exist_ok=True)

    n_ref = 200
    cnpjs_ref = [gerar_cnpj() for _ in range(n_ref)]
    nomes_ref = [gerar_razao_social() for _ in range(n_ref)]

    df_ref = pd.DataFrame({
        "cnpj": [formatar_cnpj(c) for c in cnpjs_ref],
        "razao_social": nomes_ref,
        "cidade": [random.choice(["São Paulo", "Guarulhos", "Campinas", "Osasco", "Sorocaba"])
                   for _ in range(n_ref)],
        "uf": ["SP"] * n_ref,
    })

    source_rows = []
    for i in range(30):
        idx = random.randint(0, n_ref - 1)
        source_rows.append({
            "cnpj": formatar_cnpj(cnpjs_ref[idx], style=random.choice([0, 1])),
            "razao_social": introduzir_variacao_nome(nomes_ref[idx]),
            "contato": f"contato{i:02d}@empresa.com.br",
        })
    for i in range(15):
        idx = random.randint(0, n_ref - 1)
        source_rows.append({
            "cnpj": formatar_cnpj(gerar_cnpj()),
            "razao_social": introduzir_variacao_nome(nomes_ref[idx]),
            "contato": f"fornec{i:02d}@parceiro.com.br",
        })
    for i in range(5):
        source_rows.append({
            "cnpj": formatar_cnpj(gerar_cnpj()),
            "razao_social": gerar_razao_social(),
            "contato": f"novo{i:02d}@fornecedor.com.br",
        })

    random.shuffle(source_rows)
    df_source = pd.DataFrame(source_rows)

    df_ref.to_csv("data/sample_base_referencia.csv", index=False, encoding="utf-8")
    df_source.to_csv("data/sample_fornecedores.csv", index=False, encoding="utf-8")

    print("Sample data gerado:")
    print(f"  data/sample_base_referencia.csv — {len(df_ref)} registros")
    print(f"  data/sample_fornecedores.csv    — {len(df_source)} registros")
    print(f"  Composição: 30 exact / 15 fuzzy / 5 unmatched")


if __name__ == "__main__":
    main()
