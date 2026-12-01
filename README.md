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

## Modelos e assistente

| passo | onde | o que faz |
|-------|------|-----------|
| 6. Separar treino/validação/teste | `.venv/bin/python src/prepare.py` | `data/splits/`, por página. Usa `data/dataset.csv` se existir; senão, os palpites automáticos (modo **provisório**) |
| 7. Baseline | `notebooks/02_baseline.ipynb` | TF-IDF + regressão logística → `modelos/baseline.joblib` |
| 8. BERTimbau | `notebooks/03_bertimbau.ipynb` no **Colab com GPU T4** | fine-tuning → `modelos/bertimbau/` (baixe o zip no fim do notebook e descompacte na raiz do projeto) |
| 9. Avaliação com perguntas reais | `notebooks/04_avaliacao.ipynb` | perguntas das FAQs, qualidade da busca, escolha do limiar do "não sei" |
| 10. Assistente | `.venv/bin/python src/app.py` | interface em http://localhost:7860 (BERTimbau se existir, senão baseline) |

Métricas, matrizes de confusão e gráficos ficam em `resultados/`.

**Enquanto a revisão não termina**, tudo roda com os palpites automáticos. Esses números servem só para testar o código. Quando a revisão acabar: rode `src/consolidar.py` e `src/prepare.py` e execute os notebooks de novo, sem mudar mais nada.

Para rodar os notebooks localmente, instale o Jupyter (`.venv/bin/pip install jupyter`) e abra com `.venv/bin/jupyter lab`. Para testar o notebook do BERTimbau sem GPU, com uma versão minúscula: `SMOKE=1 .venv/bin/jupyter lab`.
