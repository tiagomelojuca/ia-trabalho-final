"""O assistente: pergunta → tema (classificador) → trechos oficiais mais parecidos.

Base de respostas: os trechos do dataset + as respostas das páginas de FAQ.
A busca é por similaridade TF-IDF, só entre os textos do tema previsto.
Se a confiança do classificador ficar abaixo do limiar, o assistente diz que não sabe.

    from assistente import Assistente
    a = Assistente()
    a.responder("o ru abre sábado?")
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

from classificador import carregar

RAIZ = Path(__file__).resolve().parent.parent
DATASET = RAIZ / "data/dataset.csv"
TRECHOS = RAIZ / "data/trechos.csv"
FAQ = RAIZ / "data/faq_perguntas.csv"

LIMIAR_PADRAO = 0.40  # calibrado no notebook 04 com o BERTimbau (75% cobertura, 75% acerto nas FAQs)
NAO_SEI = "Não sei responder isso com segurança. Consulte https://www.ufc.br ou a coordenação do seu curso."


def carregar_base(pergunta_junto=True):
    """Textos que o assistente pode devolver, cada um com tema e URL de origem.

    pergunta_junto: indexa cada resposta de FAQ junto com a sua pergunta (ajuda o
    assistente real). Na avaliação use False, senão a busca acha a pergunta trivialmente.
    """
    if DATASET.exists():
        trechos = pd.read_csv(DATASET)
    else:
        trechos = pd.read_csv(TRECHOS).assign(tema=lambda d: d["tema_previsto"])
    faq = pd.read_csv(FAQ)
    faq = pd.DataFrame({
        "texto": (faq["pergunta"] + " " + faq["resposta"]) if pergunta_junto else faq["resposta"],
        "tema": faq["tema"] if "tema" in faq else faq["tema_previsto"],
        "url": faq["url"],
        "origem": "faq",
    })
    trechos = trechos[["texto", "tema", "url"]].assign(origem="trecho")
    return pd.concat([trechos, faq], ignore_index=True)


class Assistente:
    def __init__(self, classificador=None, limiar=LIMIAR_PADRAO, base=None):
        self.clf = classificador or carregar()
        self.limiar = limiar
        self.base = base if base is not None else carregar_base()
        self.vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, strip_accents="unicode")
        self.matriz = self.vec.fit_transform(self.base["texto"])

    def buscar(self, pergunta, tema=None, k=3):
        """Os k textos mais parecidos com a pergunta (dentro do tema, se informado)."""
        sim = linear_kernel(self.vec.transform([pergunta]), self.matriz).ravel()
        if tema is not None:
            sim = np.where(self.base["tema"].to_numpy() == tema, sim, -1)
        top = np.argsort(sim)[::-1][:k]
        return self.base.iloc[top].assign(similaridade=sim[top])

    def responder(self, pergunta, k=3):
        temas, confs = self.clf.prever([pergunta])
        tema, conf = temas[0], float(confs[0])
        if conf < self.limiar:
            return {"tema": tema, "confianca": conf, "sabe": False, "resposta": NAO_SEI, "fontes": []}
        achados = self.buscar(pergunta, tema, k)
        fontes = achados[["texto", "url", "similaridade"]].to_dict("records")
        return {"tema": tema, "confianca": conf, "sabe": True,
                "resposta": fontes[0]["texto"] if fontes else NAO_SEI, "fontes": fontes}
