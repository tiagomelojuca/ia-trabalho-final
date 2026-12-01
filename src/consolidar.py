"""Lê a planilha revisada (data/rotulagem.xlsx) e gera data/dataset.csv.

Também calcula as métricas de rotulagem que entram no vídeo:
- taxa de correção do pré-rótulo (tema final ≠ palpite automático)
- kappa de Cohen entre a 1ª rotulagem e a 2ª (aba kappa)
- pares de temas que mais geraram discordância

Se a planilha foi revisada no Google Sheets, baixe-a como .xlsx
(Arquivo > Fazer download > Microsoft Excel) e salve em data/rotulagem.xlsx.

Uso: python src/consolidar.py
"""
from collections import Counter
from pathlib import Path

import pandas as pd
from sklearn.metrics import cohen_kappa_score

RAIZ = Path(__file__).resolve().parent.parent
PLANILHA = RAIZ / "data/rotulagem.xlsx"
TRECHOS = RAIZ / "data/trechos.csv"
SAIDA = RAIZ / "data/dataset.csv"
INTEGRANTES = ["m1", "m2", "m3", "m4", "m5"]


def main():
    abas = pd.read_excel(PLANILHA, sheet_name=None, dtype=str)
    rot = pd.concat([abas[m] for m in INTEGRANTES], ignore_index=True)
    rot["id"] = rot["id"].astype(int)
    rot = rot.fillna("")

    base = pd.read_csv(TRECHOS, dtype={"id": int})
    df = base.merge(rot[["id", "tema", "descartar", "obs", "rotulador"]], on="id")

    pendentes = df[df["obs"].str.contains("duvida")]
    if len(pendentes):
        print(f"ATENÇÃO: {len(pendentes)} trechos ainda marcados como dúvida (ids: {list(pendentes['id'][:20])}...)")

    descartados = df["descartar"].str.lower().eq("sim")
    df_final = df[~descartados].copy()
    corrigidos = df_final["tema"] != df_final["tema_previsto"]

    print(f"{len(df)} trechos revisados, {descartados.sum()} descartados, {len(df_final)} no dataset")
    print(f"Taxa de correção do pré-rótulo: {corrigidos.mean():.1%} ({corrigidos.sum()} trechos)")
    print("\nTrechos por tema:")
    print(df_final["tema"].value_counts().to_string())
    print("\nCorreções mais comuns (palpite → tema final):")
    for (a, b), n in Counter(zip(df_final.loc[corrigidos, "tema_previsto"], df_final.loc[corrigidos, "tema"])).most_common(8):
        print(f"  {a} → {b}: {n}")

    k = abas["kappa"].fillna("")
    k = k[k["tema_b"] != ""].copy()
    if len(k):
        k["id"] = k["id"].astype(int)
        k = k.merge(df_final[["id", "tema"]], on="id")
        kappa = cohen_kappa_score(k["tema"], k["tema_b"])
        print(f"\nKappa de Cohen ({len(k)} trechos): {kappa:.3f}")
        print("Pares com mais discordância:")
        disc = k[k["tema"] != k["tema_b"]]
        for (a, b), n in Counter(tuple(sorted(p)) for p in zip(disc["tema"], disc["tema_b"])).most_common(5):
            print(f"  {a} × {b}: {n}")
    else:
        print("\nAba kappa ainda não preenchida.")

    cols = ["id", "texto", "tema", "tema_previsto", "url", "site", "rotulador", "obs", "data_coleta"]
    df_final[cols].to_csv(SAIDA, index=False)
    print(f"\nSalvo em {SAIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
