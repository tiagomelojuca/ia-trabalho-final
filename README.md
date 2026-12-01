# Assistente da UFC

Trabalho final de Inteligência Artificial (UFC). Um classificador de tema treinado com trechos dos sites oficiais da UFC, usado por um assistente que responde com o trecho oficial mais relevante.

- [docs/PROPOSTA.md](docs/PROPOSTA.md): o problema e a solução
- [docs/DATASET.md](docs/DATASET.md): como o dataset é construído
- [docs/PLANO.md](docs/PLANO.md): cronograma e papéis

## Preparar o ambiente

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
| 4. Revisão humana | Google Sheets | `rotulagem.xlsx` revisada |
| 5. Consolidar | `.venv/bin/python src/consolidar.py` | `rotulagem.xlsx` → `data/dataset.csv` + taxa de correção e kappa |

Os passos 1 a 3 já foram executados em 01/12/2026. O `paginas.jsonl` **não vai para o repositório**: tem nomes de pessoas (LGPD). Para regenerá-lo, rode o passo 1. **Não rode o passo 3 de novo depois que a revisão começar**: com `--forcar`, ele sobrescreve a planilha.
