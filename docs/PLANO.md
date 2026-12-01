# Plano de 3 dias

*Solução em [PROPOSTA.md](PROPOSTA.md). Dataset em [DATASET.md](DATASET.md). Entrega: **11/12/2026**. Deixe pelo menos 1 dia de folga antes do prazo.*

## Papéis

Todos rotulam no Dia 1–2. Cada pessoa apresenta no vídeo a parte que construiu.

| Pessoa | Papel | Responsável por |
|--------|-------|-----------------|
| **P1** | Modelo | `03_bertimbau.ipynb`, hiperparâmetros, envio da proposta ao professor |
| **P2** | Scraping | `seeds.csv`, `scraper.py`, `trechos.py`, publicação do dataset |
| **P3** | Rotulagem e ética | planilha de rotulagem, casos-limite, kappa, LGPD, `DATASHEET.md` |
| **P4** | Assistente | `02_baseline.ipynb`, busca de trechos, `app.py` (Gradio) |
| **P5** | Avaliação e vídeo | `prepare.py`, `01_eda.ipynb`, `04_avaliacao.ipynb`, roteiro e edição |

---

## Dia 1: scraping

*Scraping, trechos e planilha já feitos em 01/12/2026 (ver [README](../README.md)).*

**Manhã**
- [x] (P2 + P4) Navegar nos sites `ufc.br` e montar `seeds.csv`: URL, tema provável e se é FAQ ([DATASET §2](DATASET.md#2-scraping-srcscraperpy))
- [x] (P2) Escrever `scraper.py` e deixá-lo rodando
- [x] (P3) Preparar a planilha de rotulagem e a tabela de casos-limite ([DATASET §5](DATASET.md#5-rotulagem))
- [ ] (P5) Buscar dataset público equivalente e registrar ([DATASET §8](DATASET.md#8-publicação))
- [ ] (P1) Enviar a proposta ao professor; preparar o notebook do BERTimbau com um dataset fictício

**Tarde**
- [x] (P2) `trechos.py`: quebrar as páginas em trechos, pré-rotular e separar as FAQs ([DATASET §4](DATASET.md#4-páginas--trechos-srctrechospy))
- [ ] (todos, 30 min) Olhar as contagens por tema e **congelar os temas**, fundindo os que ficaram pequenos
- [ ] (P3) Subir `data/rotulagem.xlsx` no Google Drive e abrir com o Google Sheets (as abas por pessoa já existem)

**Noite**
- [ ] (todos) Rotular ~360 trechos cada (~1–2 h)

**Checkpoint:** `paginas.jsonl` e `trechos.csv` prontos; temas congelados; rotulagem em andamento.

---

## Dia 2: dataset final e modelos

**Manhã**
- [ ] (todos) Terminar a rotulagem; resolver em grupo as dúvidas (`obs=duvida`)
- [ ] (P3 + 1 voluntário) Kappa em 200 trechos, rotulados de novo às cegas; calcular a taxa de correção do pré-rótulo
- [ ] (P3) Remover dados pessoais ([DATASET §7](DATASET.md#7-ética-e-lgpd))
- [ ] (P5) `prepare.py`: split por página e **congelamento dos splits** ([DATASET §6](DATASET.md#6-divisão-treino--validação--teste-srcpreparepy)); `01_eda.ipynb`

**Tarde**
- [ ] (P4) Baseline TF-IDF + Regressão Logística
- [ ] (P1) Fine-tuning do BERTimbau; busca de `lr` pela validação
- [ ] (P4) Busca do trecho mais parecido dentro do tema, com TF-IDF

**Noite**
- [ ] (P1) Modelo final; escolher o limiar τ na validação; **avaliar no teste uma única vez**
- [ ] (P4) `app.py`: pergunta → tema → trecho + link, ou "não sei"

**Checkpoint:** splits congelados; baseline e BERTimbau avaliados; assistente funcionando.

---

## Dia 3: análise e vídeo

**Manhã**
- [ ] (P5 + P1) `04_avaliacao.ipynb`:
  - matriz de confusão e ~15 erros agrupados por causa;
  - perguntas das FAQs: o classificador acerta o tema? A página certa aparece entre os 3 primeiros resultados?
  - curva de cobertura × acurácia do τ
- [ ] (P2) Publicar o dataset e escrever o README do repositório com instruções para reproduzir
- [ ] (P3) `DATASHEET.md`

**Tarde**
- [ ] (P5) Roteiro e slides (fonte grande, código com zoom ≥ 150%)
- [ ] (todos) Ensaiar uma vez cronometrando e gravar

**Noite**
- [ ] (P5) Editar e conferir: ≤ 10:00, código legível, áudio bom
- [ ] (P1) Upload (YouTube não listado ou Drive) e testar os links numa aba anônima

---

## Roteiro do vídeo (≤ 10 min)

| Tempo | Parte | Quem | Conteúdo |
|-------|-------|------|----------|
| 0:00–1:00 | 1. Problema | P1 | Informação espalhada, a solução (tema + trecho oficial), por que não há dataset, macro-F1 |
| 1:00–3:30 | 2. Dataset | P2 + P3 | Crawler rodando, páginas → trechos, pré-rótulo, rotulagem, taxa de correção, kappa, split por página, LGPD |
| 3:30–6:00 | 3. Modelo com código | P1 + P4 | Notebook rodando: BERTimbau, hiperparâmetros, treino; baseline |
| 6:00–9:00 | 4. Resultados | P5 + P4 | Comparação dos modelos, curvas, matriz de confusão, erros, perguntas das FAQs, **demo ao vivo** |
| 9:00–10:00 | 5. Conclusão | todos | Aprendizados, dificuldades, trabalhos futuros, **contribuição de cada um** |

## Checklist de entrega

- [ ] Problema, relevância e ausência de dataset público (10%)
- [ ] Dataset: scraping, rotulagem, kappa, contagens, split por página, ética (25%)
- [ ] Código legível em execução; arquitetura e hiperparâmetros justificados (25%)
- [ ] Métricas no teste, matriz de confusão, curvas, análise de erros, limitações (25%)
- [ ] Todos aparecem no vídeo; ≤ 10 min; as 5 partes na ordem da SPEC (15%)
- [ ] Links do repositório e do dataset enviados e testados sem login

## Se atrasar, cortar nesta ordem

1. Curva de cobertura × acurácia (fica só o τ escolhido)
2. Métrica "página certa entre os 3 primeiros" das FAQs (fica só a acurácia de tema)
3. Interface Gradio (vira uma célula com `perguntar("...")`)

**Nunca cortar:** rotulagem humana, kappa, split por página, matriz de confusão, análise de erros.
