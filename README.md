# Assistente da UFC

Trabalho final de Inteligência Artificial (UFC). Um classificador de tema treinado com trechos dos sites oficiais da UFC, usado por um assistente que responde com o trecho oficial mais relevante.

- [docs/PROPOSTA.md](docs/PROPOSTA.md): o problema e a solução
- [docs/DATASET.md](docs/DATASET.md): como o dataset é construído
- [docs/DATASHEET.md](docs/DATASHEET.md): documentação formal do dataset final, métricas de rotulagem, LGPD e busca pública
- [docs/PLANO.md](docs/PLANO.md): cronograma e papéis
- [docs/ROTEIRO_VIDEO.md](docs/ROTEIRO_VIDEO.md): roteiro cronometrado do vídeo (≤ 10 min) e guia de slides

## Como usar (início rápido)

Para testar o assistente localmente, **não é necessário rodar o scraping nem baixar o modelo do spaCy** (`data/dataset.csv`, `data/faq_perguntas.csv` e `modelos/baseline.joblib` já estão no repositório).

**Windows (PowerShell):**
```powershell
git clone https://github.com/tiagomelojuca/ia-trabalho-final.git
cd ia-trabalho-final
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python src/app.py
```

**Linux / macOS:**
```bash
git clone https://github.com/tiagomelojuca/ia-trabalho-final.git
cd ia-trabalho-final
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python src/app.py
```

Acesse **http://127.0.0.1:7860** no navegador (a primeira inicialização leva ~20–25 s enquanto carrega o Gradio e o modelo).
- Por padrão, `src/app.py` usa `modelos/bertimbau/` se existir; caso contrário, usa automaticamente `modelos/baseline.joblib`.
- Para treinar/reproduzir o **BERTimbau** com GPU gratuita (T4), abra direto no Google Colab:
  [Abrir `03_bertimbau.ipynb` no Google Colab](https://colab.research.google.com/github/tiagomelojuca/ia-trabalho-final/blob/master/notebooks/03_bertimbau.ipynb) — ao final, baixe `bertimbau.zip` e descompacte na raiz do projeto.

## Preparar o ambiente (pipeline completo, incluindo scraping/anonimização)

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m spacy download pt_core_news_md   # modelo usado para mascarar nomes
```

## Pipeline do dataset

| passo | comando | entrada → saída |
|-------|---------|-----------------|
| 1. Raspar os sites | `.venv/bin/python src/scraper.py` | `data/raw/seeds.csv` → `data/raw/paginas.jsonl` |
| 2. Gerar trechos pré-rotulados | `.venv/bin/python src/trechos.py` | `paginas.jsonl` + `data/raw/regras_tema.csv` → `data/trechos.csv`, `data/faq_perguntas.csv` |
| 3. Gerar a planilha de revisão | `.venv/bin/python src/planilha.py` | `trechos.csv` → `data/rotulagem.xlsx` |
| 4. Revisão e rotulagem | `rotulagem.xlsx` + `faq_perguntas.csv` | `rotulagem.xlsx` revisada (1.794 trechos + 199 kappa + 395 FAQs) |
| 5. Consolidar | `.venv/bin/python src/consolidar.py --fundir estagio=vida_academica --remover outros --atualizar-faq` | `rotulagem.xlsx` → `data/dataset.csv` (1.685 trechos, 8 temas) + `resultados/rotulagem_resumo.json` |

Os passos 1 a 5 já foram executados e congelados. O `paginas.jsonl` **não vai para o repositório**: tem nomes de pessoas (LGPD). Para regenerá-lo, rode o passo 1. **Não rode o passo 3 de novo**: com `--forcar`, ele sobrescreve a planilha revisada.

## Modelos e assistente

| passo | onde | o que faz |
|-------|------|-----------|
| 6. Separar treino/validação/teste | `.venv/bin/python src/prepare.py` | `data/splits/` (por página, sem vazamento). Hashes `sha256`: `train=c652c17978e9`, `val=245fb6798c67`, `test=045bacac1c66` |
| 7. Análise exploratória (EDA) | `notebooks/01_eda.ipynb` | contagens por tema, auditoria LGPD, tamanho dos trechos → `resultados/eda_*.png` |
| 8. Baseline | `notebooks/02_baseline.ipynb` | TF-IDF + Regressão Logística (`C=1`) → `modelos/baseline.joblib` |
| 9. BERTimbau | `notebooks/03_bertimbau.ipynb` no **Colab com GPU T4** | fine-tuning (`lr=2e-5`, 4 épocas) → `modelos/bertimbau/` (baixe `bertimbau.zip` no fim do notebook e descompacte na raiz) |
| 10. Avaliação com perguntas reais | `notebooks/04_avaliacao.ipynb` | avaliação em 394 FAQs, busca (`acerto@1`/`acerto@3`), limiar τ = `0.40` |
| 11. Assistente | `.venv/bin/python src/app.py` | interface Gradio em http://localhost:7860 (BERTimbau se existir, senão baseline) |

## Resultados principais (splits revisados)

| Avaliação | Modelo / Métrica | Macro-F1 | Acurácia |
|-----------|------------------|---------:|---------:|
| Trechos — Teste (`n=241`) | Baseline (TF-IDF + Reg. Logística) | 0,901 | 89,2% |
| Trechos — Teste (`n=241`) | **BERTimbau base (`lr=2e-5`)** | **0,910** | **91,3%** |
| Perguntas de FAQ (`n=394`) | BERTimbau (domínio cruzado) | 0,448 | 63,2% |
| Rotulagem (Kappa de Cohen) | 181 trechos às cegas (pós-congelamento) | **0,858** | — |

Métricas completas, matrizes de confusão, análise de erros e gráficos ficam em `resultados/`.

Para rodar os notebooks localmente, instale o Jupyter (`.venv/bin/pip install jupyter`) e abra com `.venv/bin/jupyter lab`. Para testar o notebook do BERTimbau sem GPU, com uma versão minúscula: `SMOKE=1 .venv/bin/jupyter lab`.
