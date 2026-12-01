# Proposta: Assistente da UFC a partir dos sites oficiais

*Requisitos em [SPEC.md](SPEC.md). Dataset em [DATASET.md](DATASET.md). Cronograma em [PLANO.md](PLANO.md).*

## 1. Problema

Vestibulandos, calouros e alunos têm dúvidas recorrentes sobre a UFC: ingresso, matrícula, auxílios, SIGAA... A informação oficial existe, mas está espalhada em dezenas de sites de pró-reitorias, bibliotecas e setores.

Propomos um assistente que recebe uma pergunta e devolve **o trecho oficial que trata do assunto**, com o link da página.

## 2. Solução

**Os dados vêm só dos sites oficiais da UFC, por scraping. O trabalho manual da equipe é rotular.**

```
                 sites oficiais ufc.br
                        │ scraping
                        ▼
          trechos de texto (parágrafos das páginas)
                        │ rotulagem por tema (equipe)
                        ▼
            dataset: (trecho, tema)  ──► treino do classificador

pergunta ──► classificador de tema (BERTimbau) ──► (tema, confiança)
               │
               ├─ confiança < τ ──► "Não sei responder isso. Veja ufc.br."
               │
               └─ senão ──► busca, entre os trechos desse tema, o mais parecido com a pergunta
                              └─► mostra o trecho + link da página oficial
```

- **Modelo treinado:** um classificador que diz o **tema** de um texto sobre a UFC. São ~10 temas, definidos em [DATASET.md](DATASET.md#3-temas).
- **Dataset:** trechos das páginas oficiais, rotulados por tema. Um rótulo automático, tirado da seção do site, acelera o trabalho: a equipe só confirma ou corrige.
- **Assistente:** usa o classificador para descobrir o tema da pergunta e depois busca o trecho mais parecido dentro desse tema. A resposta é o próprio texto oficial, com link. A equipe não escreve nenhuma resposta, e o assistente não inventa nada.

**Tarefa:** classificação multiclasse de texto (~10 classes).

**Por que não existe dataset público:** não há base de textos da UFC rotulados por tema. É preciso verificar e registrar isso ([DATASET.md §8](DATASET.md#8-publicação)).

## 3. Modelos

| Modelo | Papel |
|--------|-------|
| TF-IDF + Regressão Logística | Baseline, para medir o ganho do Transformer |
| **BERTimbau base** (`neuralmind/bert-base-portuguese-cased`) com fine-tuning | **Modelo principal** |

O BERTimbau é um Transformer pré-treinado em português brasileiro, permitido pela SPEC.

**Hiperparâmetros iniciais:**

| parâmetro | valor |
|-----------|-------|
| `max_len` | 256 tokens |
| `batch_size` | 16 |
| `lr` | 3e-5 (testar também 2e-5 e 5e-5) |
| épocas | até 5, com *early stopping* pela macro-F1 de validação |
| *warmup* | 10% dos passos |
| *weight decay* | 0,01 |

Roda no Colab com GPU T4.

## 4. Avaliação

**No teste de trechos** (medida principal):
- macro-F1 (métrica principal);
- acurácia e F1 por classe;
- matriz de confusão;
- curvas de loss e macro-F1 por época;
- análise de ~15 erros reais, agrupados por causa:
  - trecho com mais de um tema;
  - rótulo errado;
  - temas próximos.

**Com perguntas reais** (análise extra, sem trabalho manual):
- As páginas de FAQ raspadas já trazem pares de pergunta e resposta prontos.
- Essas páginas **ficam fora do treino**. As perguntas delas servem para medir:
  - se o classificador acerta o tema de uma **pergunta**, mesmo tendo sido treinado com **trechos**;
  - se o assistente encontra a resposta certa: a página correta aparece entre os 3 primeiros resultados?
- É a parte mais interessante da discussão no vídeo: o modelo aprendeu com texto formal; ele funciona com perguntas?

**Limiar τ:** escolhido na validação, a partir da curva de cobertura (% de perguntas respondidas) × acurácia das respondidas.

**Meta:** macro-F1 ≥ 0,80 no teste de trechos, com o BERTimbau acima do baseline. O conjunto de teste é usado **uma única vez**, com o modelo já escolhido.

## 5. Demo

Interface em **Gradio** no Colab. No vídeo, mostrar 4–5 perguntas ao vivo:
- perguntas que o assistente acerta;
- uma em que ele erra;
- uma fora do escopo, que deve receber "não sei".

## 6. Repositório

```
data/
  raw/seeds.csv           # sites raspados
  raw/regras_tema.csv     # regras de pré-rótulo por URL
  raw/paginas.jsonl       # saída do scraper (fora do git: tem nomes de pessoas)
  trechos.csv             # trechos com pré-rótulo
  rotulagem.xlsx          # planilha de revisão
  dataset.csv             # trechos rotulados (gerado por consolidar.py)
  splits/                 # train.csv, val.csv, test.csv, info.json
  faq_perguntas.csv       # perguntas das páginas de FAQ (avaliação extra)
src/
  scraper.py              # crawler
  trechos.py              # páginas → trechos + pré-rótulo + anonimização
  planilha.py             # trechos → planilha de revisão
  consolidar.py           # planilha revisada → dataset.csv + taxa de correção + kappa
  prepare.py              # split por página
  avaliacao.py            # métricas e gráficos padronizados
  classificador.py        # interface comum: baseline ou BERTimbau
  assistente.py           # pergunta → tema → busca de trechos
  app.py                  # interface Gradio
notebooks/
  02_baseline.ipynb
  03_bertimbau.ipynb      # notebook mostrado no vídeo (Colab)
  04_avaliacao.ipynb      # perguntas das FAQs, busca, limiar τ
modelos/                  # baseline.joblib; bertimbau/ (fora do git)
resultados/               # métricas e gráficos
docs/
```

## 7. Riscos

| Risco | Mitigação |
|-------|-----------|
| Poucos trechos em algum tema | Acrescentar páginas daquele setor; fundir com o tema mais próximo |
| Pré-rótulo da seção do site errado com frequência | A rotulagem humana corrige; reportar no vídeo a taxa de correção |
| Classificador treinado com trechos erra perguntas curtas | Isso já é medido pelas perguntas das FAQs e vira discussão; trabalho futuro: incluir perguntas no treino |
| Páginas bloqueadas pelo `robots.txt` ou com estrutura irregular | Respeitar o bloqueio e usar outras páginas; extração genérica com `trafilatura` |
