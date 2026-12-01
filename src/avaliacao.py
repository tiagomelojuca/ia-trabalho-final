"""Avaliação padronizada: todos os modelos são medidos e plotados do mesmo jeito.

Uso nos notebooks:
    from avaliacao import avaliar, plotar_curvas, tabela_erros
    m = avaliar(y_true, y_pred, nome="baseline_val")
"""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             ConfusionMatrixDisplay, f1_score)

RAIZ = Path(__file__).resolve().parent.parent
RESULTADOS = RAIZ / "resultados"
SPLITS = RAIZ / "data/splits"


def carregar_splits():
    """Devolve (train, val, test) e avisa se os rótulos ainda são provisórios."""
    info = json.loads((SPLITS / "info.json").read_text())
    if info["fonte_dos_rotulos"] != "revisado":
        print("ATENÇÃO: rótulos PROVISÓRIOS (palpites automáticos). Não reporte estas métricas.")
    return tuple(pd.read_csv(SPLITS / f"{n}.csv") for n in ("train", "val", "test"))


def avaliar(y_true, y_pred, nome, mostrar=True):
    """Macro-F1, acurácia, relatório por classe e matriz de confusão normalizada.

    Salva em resultados/<nome>_relatorio.csv, _matriz.png e _metricas.json.
    """
    RESULTADOS.mkdir(exist_ok=True)
    classes = sorted(set(y_true) | set(y_pred))
    metricas = {
        "macro_f1": round(f1_score(y_true, y_pred, average="macro"), 4),
        "acuracia": round(accuracy_score(y_true, y_pred), 4),
        "n": len(y_true),
    }
    relatorio = pd.DataFrame(classification_report(
        y_true, y_pred, labels=classes, output_dict=True, zero_division=0)).T.round(3)
    relatorio.to_csv(RESULTADOS / f"{nome}_relatorio.csv")
    (RESULTADOS / f"{nome}_metricas.json").write_text(json.dumps(metricas, indent=2))

    cm = confusion_matrix(y_true, y_pred, labels=classes, normalize="true")
    fig, ax = plt.subplots(figsize=(9, 8))
    ConfusionMatrixDisplay(cm, display_labels=classes).plot(
        ax=ax, cmap="Blues", values_format=".2f", colorbar=False, xticks_rotation=45)
    ax.set_title(f"{nome}: matriz de confusão (normalizada por linha)\n"
                 f"macro-F1 {metricas['macro_f1']:.3f} · acurácia {metricas['acuracia']:.3f}")
    ax.set_xlabel("previsto")
    ax.set_ylabel("verdadeiro")
    fig.tight_layout()
    fig.savefig(RESULTADOS / f"{nome}_matriz.png", dpi=150)

    if mostrar:
        print(f"{nome}: macro-F1 = {metricas['macro_f1']:.3f} | acurácia = {metricas['acuracia']:.3f} | n = {metricas['n']}")
        print(relatorio.to_string())
        plt.show()
    plt.close(fig)
    return metricas


def plotar_curvas(historico, nome):
    """historico: lista de dicts por época com 'epoca', 'loss_treino', 'loss_val', 'macro_f1_val'."""
    h = pd.DataFrame(historico)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4))
    a1.plot(h["epoca"], h["loss_treino"], "o-", label="treino")
    a1.plot(h["epoca"], h["loss_val"], "o-", label="validação")
    a1.set(title="Loss por época", xlabel="época", ylabel="loss")
    a1.legend()
    a2.plot(h["epoca"], h["macro_f1_val"], "o-", color="tab:green")
    a2.set(title="Macro-F1 na validação", xlabel="época", ylabel="macro-F1")
    fig.tight_layout()
    RESULTADOS.mkdir(exist_ok=True)
    fig.savefig(RESULTADOS / f"{nome}_curvas.png", dpi=150)
    plt.show()
    plt.close(fig)


def tabela_erros(df, y_pred, confianca=None, n=15):
    """Os erros com maior confiança primeiro: os mais interessantes para a análise."""
    erros = df.assign(previsto=y_pred)
    if confianca is not None:
        erros = erros.assign(confianca=np.round(confianca, 3))
    erros = erros[erros["tema"] != erros["previsto"]]
    if confianca is not None:
        erros = erros.sort_values("confianca", ascending=False)
    cols = ["texto", "tema", "previsto"] + (["confianca"] if confianca is not None else []) + ["url"]
    return erros[cols].head(n)
