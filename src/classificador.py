"""Interface comum dos classificadores de tema.

O assistente e os notebooks de avaliação usam só `prever_proba` e `classes`,
então tanto faz se o modelo é o baseline (TF-IDF) ou o BERTimbau.

    clf = carregar()                     # BERTimbau se existir, senão baseline
    temas, confiancas = clf.prever(["o ru abre sábado?"])
"""
from pathlib import Path

import joblib
import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
MODELOS = RAIZ / "modelos"
CAMINHO_BASELINE = MODELOS / "baseline.joblib"
CAMINHO_BERT = MODELOS / "bertimbau"


class Classificador:
    classes: list

    def prever_proba(self, textos):
        raise NotImplementedError

    def prever(self, textos):
        """Devolve (tema previsto, confiança) para cada texto."""
        p = self.prever_proba(textos)
        return [self.classes[i] for i in p.argmax(1)], p.max(1)


class ClassificadorTfidf(Classificador):
    def __init__(self, pipeline):
        self.pipeline = pipeline
        self.classes = list(pipeline.classes_)

    def prever_proba(self, textos):
        return self.pipeline.predict_proba(list(textos))

    def salvar(self, caminho=CAMINHO_BASELINE):
        caminho.parent.mkdir(exist_ok=True)
        joblib.dump(self.pipeline, caminho)

    @classmethod
    def carregar(cls, caminho=CAMINHO_BASELINE):
        return cls(joblib.load(caminho))


class ClassificadorBert(Classificador):
    def __init__(self, caminho=CAMINHO_BERT, max_len=256, batch_size=16):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self.torch = torch
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.tokenizer = AutoTokenizer.from_pretrained(caminho)
        self.modelo = AutoModelForSequenceClassification.from_pretrained(caminho).to(self.device).eval()
        self.classes = [self.modelo.config.id2label[i] for i in range(self.modelo.config.num_labels)]
        self.max_len, self.batch_size = max_len, batch_size

    def prever_proba(self, textos):
        textos, saida = list(textos), []
        with self.torch.no_grad():
            for i in range(0, len(textos), self.batch_size):
                enc = self.tokenizer(textos[i:i + self.batch_size], truncation=True, padding=True,
                                     max_length=self.max_len, return_tensors="pt").to(self.device)
                saida.append(self.torch.softmax(self.modelo(**enc).logits, -1).cpu().numpy())
        return np.concatenate(saida)


def carregar():
    """BERTimbau treinado, se existir em modelos/bertimbau; senão o baseline."""
    if (CAMINHO_BERT / "config.json").exists():
        return ClassificadorBert()
    if CAMINHO_BASELINE.exists():
        return ClassificadorTfidf.carregar()
    raise FileNotFoundError("Nenhum modelo treinado. Rode notebooks/02_baseline.ipynb primeiro.")
