"""Lê a planilha revisada (data/rotulagem.xlsx) e gera data/dataset.csv.

Também calcula as métricas de rotulagem que entram no vídeo:
- taxa de correção do pré-rótulo (tema final ≠ palpite automático)
- kappa de Cohen entre a 1ª rotulagem e a 2ª (aba kappa)
- pares de temas que mais geraram discordância

Se a planilha foi revisada no Google Sheets, baixe-a como .xlsx
(Arquivo > Fazer download > Microsoft Excel) e salve em data/rotulagem.xlsx.

Uso:
    python src/consolidar.py
    python src/consolidar.py --fundir estagio=vida_academica --remover outros --atualizar-faq
"""
import argparse
from collections import Counter
import json
from pathlib import Path

import pandas as pd
from sklearn.metrics import cohen_kappa_score

RAIZ = Path(__file__).resolve().parent.parent
PLANILHA = RAIZ / "data/rotulagem.xlsx"
TRECHOS = RAIZ / "data/trechos.csv"
FAQ = RAIZ / "data/faq_perguntas.csv"
SAIDA = RAIZ / "data/dataset.csv"
RESUMO_PADRAO = RAIZ / "resultados/rotulagem_resumo.json"
INTEGRANTES = ["m1", "m2", "m3", "m4", "m5"]


def _parse_fusoes(itens):
    """Converte argumentos no formato origem=destino em dicionário."""
    fusoes = {}
    for item in itens:
        if "=" not in item:
            raise ValueError(f"Formato inválido em --fundir: '{item}'. Use origem=destino.")
        origem, destino = (parte.strip() for parte in item.split("=", 1))
        if not origem or not destino:
            raise ValueError(f"Formato inválido em --fundir: '{item}'. Use origem=destino.")
        fusoes[origem] = destino
    return fusoes


def _calcular_kappa(aba_kappa, df_final, fusoes=None, removidos=None):
    """Calcula Cohen's Kappa e principais pares de discordância."""
    k = aba_kappa.copy()
    for col in ("tema_b", "rotulador_b", "aba_original"):
        if col in k.columns:
            k[col] = k[col].fillna("").astype(str).str.strip()
    k = k[k["tema_b"] != ""].copy()
    if not len(k):
        return None

    k["id"] = k["id"].astype(int)
    k = k.merge(df_final[["id", "tema"]], on="id")
    if fusoes:
        k["tema"] = k["tema"].replace(fusoes)
        k["tema_b"] = k["tema_b"].replace(fusoes)
    if removidos:
        k = k[~k["tema"].isin(removidos) & ~k["tema_b"].isin(removidos)].copy()
    if not len(k):
        return None

    score = float(cohen_kappa_score(k["tema"], k["tema_b"]))
    disc = k[k["tema"] != k["tema_b"]]
    pares = [
        {"tema_a": a, "tema_b": b, "n": n}
        for (a, b), n in Counter(tuple(sorted(p)) for p in zip(disc["tema"], disc["tema_b"])).most_common(5)
    ]
    return {"n": int(len(k)), "score": round(score, 4), "discordancias": pares}


def _atualizar_faq_csv(fusoes, removidos):
    """Aplica fusão/remoção de temas na coluna `tema` de data/faq_perguntas.csv."""
    if not FAQ.exists():
        print(f"Aviso: {FAQ.relative_to(RAIZ)} não encontrado; nenhuma alteração feita nas FAQs.")
        return
    faq = pd.read_csv(FAQ)
    if "tema" not in faq.columns:
        print(f"Aviso: {FAQ.relative_to(RAIZ)} ainda não possui coluna 'tema'; arquivo preservado sem alterações.")
        return

    faq["tema"] = faq["tema"].fillna("").astype(str).str.strip()
    if fusoes:
        faq["tema"] = faq["tema"].replace(fusoes)
    if removidos:
        faq = faq[~faq["tema"].isin(removidos)].copy()
    faq.to_csv(FAQ, index=False)
    print(f"FAQs atualizadas em {FAQ.relative_to(RAIZ)} ({len(faq)} perguntas)")


def main():
    ap = argparse.ArgumentParser(description="Consolida a planilha de rotulagem em data/dataset.csv.")
    ap.add_argument("--fundir", nargs="*", default=[], help="Mapeamentos origem=destino (ex.: estagio=vida_academica)")
    ap.add_argument("--remover", nargs="*", default=[], help="Temas a remover após a consolidação (ex.: outros)")
    ap.add_argument("--atualizar-faq", action="store_true", help="Aplica --fundir/--remover na coluna 'tema' de data/faq_perguntas.csv")
    ap.add_argument("--resumo", default=str(RESUMO_PADRAO), help="Caminho para salvar o resumo JSON da rotulagem")
    args = ap.parse_args()

    fusoes = _parse_fusoes(args.fundir)
    removidos = [r.strip() for r in args.remover if r.strip()]

    abas = pd.read_excel(PLANILHA, sheet_name=None, dtype=str)
    rot = pd.concat([abas[m] for m in INTEGRANTES], ignore_index=True)
    rot["id"] = rot["id"].astype(int)
    rot = rot.fillna("")
    for col in ("tema", "descartar", "obs", "rotulador"):
        if col in rot.columns:
            rot[col] = rot[col].astype(str).str.strip()

    base = pd.read_csv(TRECHOS, dtype={"id": int})
    df = base.merge(rot[["id", "tema", "descartar", "obs", "rotulador"]], on="id")

    pendentes = df[df["obs"].str.contains("duvida", case=False, na=False)]
    if len(pendentes):
        print(f"ATENÇÃO: {len(pendentes)} trechos ainda marcados como dúvida (ids: {list(pendentes['id'][:20])}...)")

    descartados = df["descartar"].str.lower().eq("sim")
    df_final = df[~descartados].copy()

    # Métricas originais (antes de --fundir / --remover)
    corrigidos = df_final["tema"] != df_final["tema_previsto"]
    taxa_correcao = float(corrigidos.mean()) if len(df_final) else 0.0
    contagem_original = {k: int(v) for k, v in df_final["tema"].value_counts().items()}
    correcoes_comuns = [
        {"de": a, "para": b, "n": int(n)}
        for (a, b), n in Counter(zip(df_final.loc[corrigidos, "tema_previsto"], df_final.loc[corrigidos, "tema"])).most_common(10)
    ]
    kappa_original = _calcular_kappa(abas["kappa"], df_final)

    print(f"{len(df)} trechos revisados, {int(descartados.sum())} descartados, {len(df_final)} válidos antes de fusões/remoções")
    print(f"Taxa de correção do pré-rótulo: {taxa_correcao:.1%} ({int(corrigidos.sum())} trechos)")
    print("\nTrechos por tema (original):")
    print(df_final["tema"].value_counts().to_string())
    print("\nCorreções mais comuns (palpite → tema final):")
    for item in correcoes_comuns[:8]:
        print(f"  {item['de']} → {item['para']}: {item['n']}")

    if kappa_original:
        print(f"\nKappa de Cohen original ({kappa_original['n']} trechos): {kappa_original['score']:.3f}")
        print("Pares com mais discordância:")
        for p in kappa_original["discordancias"]:
            print(f"  {p['tema_a']} × {p['tema_b']}: {p['n']}")
    else:
        print("\nAba kappa ainda não preenchida.")

    # Aplicar congelamento de temas (--fundir e --remover)
    if fusoes or removidos:
        if fusoes:
            df_final["tema"] = df_final["tema"].replace(fusoes)
        if removidos:
            df_final = df_final[~df_final["tema"].isin(removidos)].copy()
        print(f"\nApós congelamento de temas (fusões={fusoes}, removidos={removidos}): {len(df_final)} trechos")
        print(df_final["tema"].value_counts().to_string())
        kappa_final = _calcular_kappa(abas["kappa"], df_final, fusoes=fusoes, removidos=removidos)
        if kappa_final:
            print(f"\nKappa de Cohen após congelamento ({kappa_final['n']} trechos): {kappa_final['score']:.3f}")
    else:
        kappa_final = kappa_original

    contagem_final = {k: int(v) for k, v in df_final["tema"].value_counts().items()}

    if args.atualizar_faq:
        _atualizar_faq_csv(fusoes, removidos)

    cols = ["id", "texto", "tema", "tema_previsto", "url", "site", "rotulador", "obs", "data_coleta"]
    df_final[cols].to_csv(SAIDA, index=False)
    print(f"\nSalvo em {SAIDA.relative_to(RAIZ)}")

    resumo_path = Path(args.resumo)
    if not resumo_path.is_absolute():
        resumo_path = RAIZ / resumo_path
    resumo_path.parent.mkdir(parents=True, exist_ok=True)
    resumo = {
        "total_revisados": int(len(df)),
        "descartados": int(descartados.sum()),
        "duvidas_pendentes": int(len(pendentes)),
        "total_final": int(len(df_final)),
        "taxa_correcao_pre_rotulo": round(taxa_correcao, 4),
        "n_corrigidos": int(corrigidos.sum()),
        "contagem_por_tema_original": contagem_original,
        "contagem_por_tema_final": contagem_final,
        "correcoes_mais_comuns": correcoes_comuns,
        "kappa_original": kappa_original,
        "kappa_final": kappa_final,
        "fusoes_aplicadas": fusoes,
        "temas_removidos": removidos,
    }
    resumo_path.write_text(json.dumps(resumo, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Resumo salvo em {resumo_path.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
