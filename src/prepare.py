"""Separa o dataset em treino, validação e teste, por página.

Entrada:
- data/dataset.csv (rótulos revisados, gerado por consolidar.py), se existir;
- senão, data/trechos.csv usando o palpite automático como rótulo (modo PROVISÓRIO,
  só para desenvolver o código: as métricas não valem para o relatório).

Todos os trechos de uma mesma página (URL) ficam no mesmo split, para o modelo
não ver no teste um texto quase igual ao do treino. A divisão também tenta manter
a proporção de temas (StratifiedGroupKFold).

Saída: data/splits/{train,val,test}.csv e data/splits/info.json

Uso: python src/prepare.py
"""
import hashlib
import json
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import StratifiedGroupKFold

RAIZ = Path(__file__).resolve().parent.parent
DATASET = RAIZ / "data/dataset.csv"
TRECHOS = RAIZ / "data/trechos.csv"
SPLITS = RAIZ / "data/splits"

MIN_POR_TEMA = 10  # temas com menos exemplos que isso não dá para dividir em 3 splits
SIMILARIDADE_MAX = 0.9  # trechos do treino quase iguais a algum do teste/validação são removidos


def carregar():
    if DATASET.exists():
        df = pd.read_csv(DATASET)
        return df, "revisado"
    df = pd.read_csv(TRECHOS)
    df["tema"] = df["tema_previsto"]
    print("ATENÇÃO: data/dataset.csv não existe. Usando os palpites automáticos de trechos.csv.")
    print("         Modo PROVISÓRIO: serve para testar o código, não para reportar resultados.\n")
    return df, "provisorio"


def remover_quase_duplicatas(treino, outros):
    """Remove do treino trechos quase idênticos a algum trecho de validação/teste."""
    vec = TfidfVectorizer().fit(pd.concat([treino["texto"], outros["texto"]]))
    sim = cosine_similarity(vec.transform(treino["texto"]), vec.transform(outros["texto"]))
    manter = sim.max(axis=1) <= SIMILARIDADE_MAX
    return treino[manter], int((~manter).sum())


def main():
    df, fonte = carregar()

    contagem = df["tema"].value_counts()
    pequenos = contagem[contagem < MIN_POR_TEMA]
    if len(pequenos):
        print(f"Temas removidos por ter menos de {MIN_POR_TEMA} exemplos: {pequenos.to_dict()}")
        df = df[~df["tema"].isin(pequenos.index)]

    # 7 partes agrupadas por página: 1 vira teste (~14%), 1 vira validação (~14%), 5 viram treino
    sgkf = StratifiedGroupKFold(n_splits=7, shuffle=True, random_state=42)
    partes = [idx for _, idx in sgkf.split(df, df["tema"], groups=df["url"])]
    test = df.iloc[partes[0]]
    val = df.iloc[partes[1]]
    train = df.iloc[[i for p in partes[2:] for i in p]]

    train, n_removidos = remover_quase_duplicatas(train, pd.concat([val, test]))

    assert not set(train["url"]) & set(test["url"]), "página repetida entre treino e teste"
    assert not set(train["url"]) & set(val["url"]), "página repetida entre treino e validação"
    for nome, parte in [("val", val), ("test", test)]:
        faltando = set(train["tema"]) - set(parte["tema"])
        if faltando:
            print(f"ATENÇÃO: temas ausentes em {nome}: {faltando}")

    SPLITS.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for nome, parte in [("train", train), ("val", val), ("test", test)]:
        caminho = SPLITS / f"{nome}.csv"
        parte.to_csv(caminho, index=False)
        hashes[nome] = hashlib.sha256(caminho.read_bytes()).hexdigest()[:12]

    tabela = pd.DataFrame({
        "train": train["tema"].value_counts(),
        "val": val["tema"].value_counts(),
        "test": test["tema"].value_counts(),
    }).fillna(0).astype(int)
    info = {
        "fonte_dos_rotulos": fonte,
        "tamanhos": {"train": len(train), "val": len(val), "test": len(test)},
        "quase_duplicatas_removidas_do_treino": n_removidos,
        "temas": sorted(train["tema"].unique()),
        "sha256": hashes,
    }
    (SPLITS / "info.json").write_text(json.dumps(info, indent=2, ensure_ascii=False))

    print(tabela.to_string())
    print(f"\ntreino {len(train)} | validação {len(val)} | teste {len(test)}"
          f" | quase-duplicatas removidas do treino: {n_removidos}")
    print(f"rótulos: {fonte} | sha256: {hashes}")


if __name__ == "__main__":
    main()
