# Roteiro do Vídeo e Guia de Slides (≤ 10 minutos)

Guia completo para gravação da entrega final (**Trabalho Final de Inteligência Artificial — UFC**), alinhado estritamente à ordem das 5 partes exigida em [SPEC.md](SPEC.md).

---

## Regras de Ouro da Gravação

1. **Duração máxima:** **10:00 minutos** (alvo **9:20–9:40** para margem de segurança).
2. **Ordem obrigatória das 5 partes:** Problema → Dataset → Modelo com código → Resultados → Conclusão.
3. **Todos os 5 integrantes devem participar** (voz e/ou câmera) e declarar suas contribuições na conclusão.
4. **Código legível em execução:** aumente a fonte do Colab/Jupyter/VS Code (**zoom ≥ 150%**) antes de gravar.
5. **Transparência metodológica:** explique claramente que, após o pré-rótulo automático por URL, a revisão dos 1.794 trechos e das FAQs foi feita de forma assistida por LLM seguindo as regras de `DATASET.md`, com validação independente às cegas no Kappa.

---

## 1. Roteiro Cronometrado (5 Integrantes)

### Parte 1 — Explicação do Problema (`0:00 – 1:00`, **P1**)
- **Tela:** Slides 1 e 2.
- **O que falar:**
  - *Problema:* Vestibulandos, calouros e alunos da UFC têm dúvidas recorrentes (SISU, matrícula, auxílios da PRAE, SIGAA, bibliotecas), mas as informações estão espalhadas em dezenas de subdomínios oficiais.
  - *Solução:* Um assistente que classifica o tema da pergunta com um modelo treinado e recupera o **trecho oficial mais relevante** com o link da página — sem inventar respostas (e dizendo "não sei" quando a confiança é baixa).
  - *Por que não existe dataset público:* Verificamos em **10/12/2026** no **Kaggle, Hugging Face, UCI e Papers with Code** (`"UFC"`, `"Universidade Federal do Ceará"`, `"university website classification portuguese"`). No Kaggle/HF, "UFC" retorna bases de MMA; no HF há apenas corpora web gerais em português (CrawlPT, BrWaC). Não há base pública de trechos dos sites da UFC rotulados por tema.
  - *Tarefa e métrica:* Classificação multiclasse de texto (**8 temas**) avaliada por **macro-F1** (dá peso igual a classes maiores e menores) + acurácia.

---

### Parte 2a — Coleta e Pré-processamento (`1:00 – 2:15`, **P2**)
- **Tela:** Slides 3 e 4 + mostrar rapidamente `src/scraper.py` e `src/trechos.py` (zoom ≥ 150%).
- **O que falar:**
  - *Scraping (`01/12/2026`):* Raspamos **2.095 páginas** de **11 sites oficiais** (`*.ufc.br`: PROGRAD, SISU, PRAE, PRPPG, PREX, Estágios, Bibliotecas, UFCInfra, Ouvidoria, STI e Portal) via `wp-sitemap.xml` e crawl interno, respeitando `robots.txt` e intervalo de 1 s por domínio; redes sociais e PDFs ficaram de fora.
  - *Extração e limpeza:* Texto extraído com `trafilatura`, segmentado em trechos de **40 a 200 palavras** (mediana **165**, P95 **198** — o que justifica `MAX_LEN = 256` tokens no BERTimbau), removendo menus, listas de contatos e duplicatas.
  - *Pré-rótulo e FAQs:* Cada trecho ganhou um `tema_previsto` por regras de URL (`regras_tema.csv`), gerando **1.794 trechos**. Páginas de FAQ foram separadas em `faq_perguntas.csv` (**394 pares** após congelamento), **nunca entrando no treino**.

---

### Parte 2b — Rotulagem, Splits por Página e Ética/LGPD (`2:15 – 3:30`, **P3**)
- **Tela:** Slides 5 e 6 + `notebooks/01_eda.ipynb` (gráficos de distribuição e splits).
- **O que falar:**
  - *Rotulagem e qualidade:* Os 1.794 trechos passaram por revisão assistida seguindo a tabela de casos-limite de `DATASET.md`. Foram **descartados 65** trechos ruins (listas de links, texto em inglês, fragmentos), deixando **1.729 válidos** (0 dúvidas pendentes).
  - *Taxa de correção do pré-rótulo:* **18,0%** (**311 trechos** corrigidos — ex.: páginas da PRPPG sobre IC eram `pesquisa_extensao` e não `pos_graduacao`; pedidos de documento no SIGAA eram `vida_academica`), provando que a URL sozinha erra bastante.
  - *Kappa de Cohen (às cegas):* Uma 2ª passagem independente em 199 trechos (sem ver URL nem pré-rótulo) alcançou **Kappa = 0,862** (191 válidos) antes do congelamento e **0,858** (181 válidos) após o congelamento — concordância excelente.
  - *Congelamento de temas:* Pela regra de ≥ 80 trechos, fundimos `estagio` (41) em `vida_academica` e removemos `outros` (44), fechando **1.685 trechos** em **8 temas** (mantendo `pos_graduacao` com 73 trechos).
  - *Splits sem vazamento:* `StratifiedGroupKFold` **agrupado por URL** + remoção de **65 quase-duplicatas** (cosseno TF-IDF > 0,9) do treino: **1.138 treino / 241 validação / 241 teste** (`0` URLs em comum).
  - *Ética/LGPD:* `paginas.jsonl` não vai para o repositório; listas nominais foram ignoradas; mascaramos `[NOME]` (383 ocorrências em 288 trechos), `[EMAIL]` (278) e `[TELEFONE]` (100).

---

### Parte 3a — Modelo Principal: BERTimbau com Código (`3:30 – 5:00`, **P1**)
- **Tela:** Slide 7 + `notebooks/03_bertimbau.ipynb` executado no Colab (zoom ≥ 150%, mostrar células de hiperparâmetros, loop de treino com busca de `lr` e outputs).
- **O que falar:**
  - *Arquitetura:* Fine-tuning do **BERTimbau base** (`neuralmind/bert-base-portuguese-cased`), um Transformer pré-treinado em português brasileiro, com cabeça linear de classificação para os 8 temas.
  - *Hiperparâmetros:* `MAX_LEN = 256`, `batch_size = 16`, AdamW com `weight_decay = 0,01`, *warmup* de 10% e *early stopping* (paciência 2 pela macro-F1 de validação).
  - *Seleção na validação:* Testamos `lr ∈ {2e-5, 3e-5, 5e-5}` olhando **só a validação**. `lr = 2e-5` venceu com **macro-F1 = 0,879** na época 4 (contra `0,877` em `3e-5` e `0,873` em `5e-5`). Só então avaliamos o melhor modelo **uma única vez** no teste.

---

### Parte 3b — Baseline e Arquitetura do Assistente (`5:00 – 6:00`, **P4**)
- **Tela:** `notebooks/02_baseline.ipynb` + `src/assistente.py` (zoom ≥ 150%).
- **O que falar:**
  - *Baseline:* **TF-IDF (unigramas e bigramas) + Regressão Logística** com `class_weight="balanced"`. Na validação testamos `C ∈ {0.3, 1, 3, 10, 30}` e `C = 1` venceu (`macro-F1 = 0,895`).
  - *Fluxo do assistente (`src/assistente.py`):* Recebe a pergunta → o BERTimbau prevê `(tema, confiança)` → se `confiança < τ` (`0,40`), responde `"Não sei responder isso com segurança"` → senão, busca via similaridade TF-IDF **apenas nos trechos e FAQs daquele tema** e devolve o texto oficial + URL.

---

### Parte 4a — Análise de Resultados, Erros e FAQs (`6:00 – 7:45`, **P5**)
- **Tela:** Slides 8, 9, 10 e 11 (curvas, matrizes de confusão, tabela de erros e gráficos das FAQs).
- **O que falar:**
  - *Teste de trechos (`n=241`):* Baseline obteve **macro-F1 = 0,901** (acurácia **89,2%**); o **BERTimbau** superou com **macro-F1 = 0,910** e **acurácia = 91,3%** (acima da meta de 0,80), com ganhos fortes em `pesquisa_extensao` (`0,845 → 0,909`), `institucional` (`0,886 → 0,928`) e `ingresso` (`0,909 → 0,933`).
  - *Curvas e matriz (`bertimbau_curvas.png`, `bertimbau_test_matriz.png`):* Loss converge até a época 4 sem overfitting severo.
  - *Análise dos 15 erros (`bertimbau_test_erros.csv`):* Agrupam-se em 3 causas:
    1. **Fronteira `ingresso × vida_academica` (5 casos):** páginas do SISU sobre solicitação/ativação de matrícula misturam os dois temas.
    2. **Trechos multi-tema (6 casos):** ex.: manual de acessibilidade no site da PREX, seminário de Biblioteconomia, resoluções do CONSUNI sobre ENEM.
    3. **Vocabulário de TI × outros serviços (4 casos):** menções a `SIGAA` ou `CAFe/CAPES` puxam para `sistemas_ti` ou `bibliotecas`.
  - *Avaliação externa nas 394 FAQs reais:* A acurácia cai de **91,3%** (trechos formais) para **63,2%** (`weighted F1 = 0,671`; `macro-F1 = 0,448` porque `assistencia_estudantil` não tem FAQs). Na busca, filtrar pelo tema perfeito sobe `acerto@3` de **0,335** para **0,396**, mas os erros nas perguntas curtas derrubam para **0,244** — mostrando o impacto do **deslocamento de domínio** (trechos longos vs. perguntas curtas).
  - *Limiar `τ = 0,40` (`limiar.png`):* Deixa passar no máximo 25% das perguntas fora do escopo enquanto responde **75%** das FAQs com **75%** de acerto de tema.

---

### Parte 4b — Demo ao Vivo no Gradio (`7:45 – 9:00`, **P4**)
- **Tela:** Navegador em `http://localhost:7860` após rodar `.venv\Scripts\python src/app.py` (zoom legível).
- **Ações (clicar nos 5 botões de exemplo já configurados em `src/app.py`):**
  1. `"esqueci minha senha do sigaa"` → **Acerto** (`sistemas_ti`, ~75%, retorna resposta oficial da STI).
  2. `"quando sai a lista de espera do sisu?"` → **Acerto** (`ingresso`, ~73%, retorna FAQ do Banco de Suplentes).
  3. `"como solicitar auxílio moradia estudantil na prae?"` → **Acerto** (`assistencia_estudantil`, ~88%, retorna Edital da PRAE).
  4. `"estou com livro emprestado da biblioteca, posso me inscrever no sisu?"` → **Erro ilustrativo!** (`bibliotecas`, ~90% em vez de `ingresso` — comentar que a menção a "livro emprestado" dominou a atenção do modelo).
  5. `"quem ganhou a copa do mundo de 2002?"` → **Fora do escopo** (~22% < 40%) → `"Não sei responder isso com segurança..."`.

---

### Parte 5 — Conclusão e Contribuições (`9:00 – 10:00`, **Todos os 5**)
- **Tela:** Slide 12 (cada integrante fala ~10–12 s).
- **Pontos-chave:**
  - *Aprendizados:* Um dataset bem curado e separado por página evita métricas ilusórias; modelos lineares com TF-IDF já são baselines fortes, mas o BERTimbau generaliza melhor em classes sobrepostas (`pesquisa_extensao`, `institucional`); avaliar em FAQs reais revelou o desafio real de perguntas curtas.
  - *Trabalhos futuros:* Incluir perguntas curtas/sintéticas no treino, coletar FAQs de assistência estudantil, usar busca semântica (*embeddings*) em vez de TF-IDF e atualizar o índice periodicamente.
  - *Contribuição de cada integrante (1 frase por pessoa):* P1 (BERTimbau, hiperparâmetros e submissão), P2 (coleta/FAQs, busca pública e publicação), P3 (rotulagem, Kappa, LGPD e Datasheet), P4 (baseline, assistente e demo Gradio), P5 (splits, EDA, avaliação de erros, slides e edição).

---

## 2. Guia Slide por Slide (12 Slides)

| Slide | Parte | Título Sugerido | Conteúdo / Imagem de `resultados/` |
|---:|---|---|---|
| 1 | 1 | **Assistente da UFC: do Problema ao Modelo** | Nome do projeto, disciplina (IA — UFC), os 5 integrantes |
| 2 | 1 | **O Problema, Solução e Lacuna de Dados** | Fluxo pergunta → tema → trecho + link; busca em Kaggle/HF/UCI/PwC (10/12/2026); métrica `macro-F1` |
| 3 | 2a | **Coleta Oficial (`ufc.br`) e Pré-processamento** | 11 sites, 2.095 páginas, `trafilatura`, 1.794 trechos (40–200 palavras) + 394 FAQs separadas; `resultados/eda_tamanho_trechos.png` |
| 4 | 2b | **Rotulagem, Kappa e Congelamento de Temas** | 65 descartados, 18,0% de correção do pré-rótulo, **Kappa = 0,862 → 0,858**, fusão `estagio → vida_academica`; `resultados/eda_distribuicao_temas.png` |
| 5 | 2b | **Splits Sem Vazamento e Ética (LGPD)** | Split por URL (`1.138 / 241 / 241`), 65 quase-duplicatas removidas, `[NOME]` (383), `[EMAIL]` (278), `[TELEFONE]` (100); `resultados/eda_splits.png` |
| 6 | 3a/3b | **Modelos: Baseline vs. BERTimbau + Assistente** | TF-IDF + Reg. Logística (`C=1`) vs. BERTimbau (`lr=2e-5`, `MAX_LEN=256`, early stopping) + diagrama do limiar `τ=0,40` |
| 7 | 3a | *(Transição para tela do código ao vivo)* | Notebooks `03_bertimbau.ipynb` e `02_baseline.ipynb` em execução |
| 8 | 4a | **Resultados no Teste: BERTimbau vs. Baseline** | Tabela comparativa (`0,901 / 89,2%` vs. **`0,910 / 91,3%`**) + `resultados/bertimbau_curvas.png` |
| 9 | 4a | **Matriz de Confusão e Análise de Erros** | `resultados/bertimbau_test_matriz.png` + resumo das 3 causas dos 15 erros |
| 10 | 4a | **Generalização para Perguntas Reais (FAQs)** | Acurácia `63,2%`, `acerto@3` (`0,335` / `0,244` / `0,396`) + `resultados/faq_perguntas_matriz.png` |
| 11 | 4a | **Calibração do Limiar "Não Sei" (`τ = 0,40`)** | 75% cobertura × 75% acerto + `resultados/limiar.png` |
| 12 | 5 | **Conclusões, Trabalhos Futuros e Equipe** | Principais aprendizados, limitações e contribuição dos 5 integrantes |

---

## 3. Checklist Final Antes de Enviar

- [ ] Vídeo tem **≤ 10:00 min** e segue as **5 partes na ordem exata**.
- [ ] **Todos os 5 integrantes** falam/aparecem no vídeo e citam sua contribuição.
- [ ] Código em execução aparece com fonte grande e legível (**zoom ≥ 150%**).
- [ ] **Demo Gradio** (`python src/app.py`) exibida sem travamentos.
- [ ] Repositório GitHub está **público** (com `docs/DATASHEET.md`, `data/dataset.csv`, `data/splits/`, `notebooks/` e `resultados/`).
- [ ] Link do vídeo (YouTube não listado ou Drive) e link do repositório testados **em aba anônima sem login**.
