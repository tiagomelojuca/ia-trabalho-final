# Datasheet: Trechos dos Sites Oficiais da UFC Rotulados por Tema

Documentação técnica e metodológica do dataset construído para o Trabalho Final de Inteligência Artificial (UFC).

---

## 1. Identificação e Propósito

- **Nome:** `ufc-trechos-temas` (Assistente da UFC a partir dos sites oficiais)
- **Tarefa:** Classificação multiclasse de textos em português brasileiro (**8 temas**) + recuperação de trechos oficiais por similaridade para perguntas de usuários.
- **Público-alvo:** Vestibulandos, calouros, discentes de graduação e pós-graduação e comunidade acadêmica da Universidade Federal do Ceará (UFC).
- **Origem e propriedade do conteúdo:** Todos os textos pertencem às páginas públicas institucionais da Universidade Federal do Ceará (`*.ufc.br`). Cada registro preserva o campo `url` original para citação e rastreabilidade.

---

## 2. Composição do Dataset

### Arquivos principais
- `data/dataset.csv`: **1.685 trechos** rotulados e validados, oriundos de **1.073 URLs únicas** e **11 sites** oficiais.
- `data/splits/train.csv`, `val.csv`, `test.csv`: **1.620 trechos** particionados por página (após remoção de **65 quase-duplicatas** do conjunto de treino com similaridade TF-IDF de cosseno `> 0,9`).
- `data/faq_perguntas.csv`: **394 pares (pergunta, resposta)** extraídos exclusivamente de páginas de FAQ, mantidos **fora do treino** para avaliação de generalização em perguntas reais.

### Hashes de integridade dos splits congelados (`data/splits/info.json`)
| Split | Trechos | SHA-256 (12 primeiros dígitos) |
|---|---:|---|
| `train.csv` | 1.138 | `c652c17978e9` |
| `val.csv` | 241 | `245fb6798c67` |
| `test.csv` | 241 | `045bacac1c66` |

### Definições e contagens por tema (8 temas finais)

| Tema | Definição | `dataset.csv` | `train` | `val` | `test` | FAQs (`faq_perguntas.csv`) |
|---|---|---:|---:|---:|---:|---:|
| `pesquisa_extensao` | PIBIC, monitoria, PET, projetos/bolsas de extensão, eventos científicos | 351 | 244 | 51 | 50 | 6 |
| `vida_academica` | Matrícula, calendário, trancamento, histórico, declarações, diploma, colação e estágio | 256 | 158 | 37 | 37 | 142 |
| `ingresso` | SISU, ENEM, transferência, mudança de curso, vagas remanescentes, cotas, resultados | 255 | 162 | 37 | 37 | 142 |
| `institucional` | Cursos e campi, reitoria, conselhos, transparência, ouvidoria, transporte, localização | 236 | 168 | 34 | 33 | 7 |
| `assistencia_estudantil` | Auxílios (moradia, alimentação), bolsas da PRAE, restaurante universitário, residência, saúde mental | 235 | 164 | 33 | 33 | 0 |
| `bibliotecas` | Empréstimo, renovação, horários, acervo, normalização | 193 | 137 | 27 | 28 | 57 |
| `sistemas_ti` | SIGAA, e-mail institucional, Wi-Fi, senhas | 86 | 56 | 12 | 13 | 13 |
| `pos_graduacao` | Mestrado, doutorado, seleções e bolsas de pós-graduação | 73 | 49 | 10 | 10 | 27 |
| **Total** | — | **1.685** | **1.138** | **241** | **241** | **394** |

### Estatísticas de tamanho dos trechos
- **Mínimo:** 30 palavras
- **Mediana:** 165 palavras
- **Média:** 147,8 palavras
- **Percentil 95:** 198 palavras
- **Máximo:** 200 palavras (justificando `MAX_LEN = 256` tokens no BERTimbau).

---

## 3. Coleta (Scraping)

- **Data da coleta:** 01/12/2026 (`src/scraper.py`).
- **Fontes (`data/raw/seeds.csv`):** 11 portais oficiais (`prograd`, `sisu`, `prae`, `prppg`, `prex`, `estagios`, `biblioteca`, `ufcinfra`, `ouvidoria`, `sti`, `www.ufc.br`).
- **Volume coletado:** **2.095 páginas** via `wp-sitemap.xml` (sites WordPress) ou crawl interno com profundidade máxima 2 (`sti` e portal principal).
- **Boas práticas:** verificação e respeito ao `robots.txt`, intervalo de 1 segundo por domínio, *User-Agent* identificado, exclusão de redes sociais e de arquivos PDF, extração de texto limpo com `trafilatura`.
- **Segmentação (`src/trechos.py`):** parágrafos agrupados entre 40 e 200 palavras (máximo de 6 trechos por página), remoção de linhas repetidas/boilerplate, descarte de listas de contatos e separação das páginas de FAQ. Amostra inicial de 1.800 trechos reduzida para **1.794** após revisão adicional de LGPD.

---

## 4. Rotulagem e Controle de Qualidade

1. **Pré-rotulagem automática:** cada trecho recebeu `tema_previsto` via regras de URL (`data/raw/regras_tema.csv`) e tema padrão do site.
2. **Revisão completa (1.794 trechos + 395 FAQs):** conduzida de forma **assistida por modelo de linguagem (LLM)** aplicando estritamente as definições de temas, casos-limite (ex.: RU → `assistencia_estudantil`; prazo de matrícula → `vida_academica`; pedido de documento via SIGAA → `vida_academica`) e critérios de descarte documentados em `docs/DATASET.md` e `src/planilha.py`.
   - **Descartes:** 65 trechos removidos (listas de links, trechos em língua estrangeira, listas nominais de convocações/editais sem contexto útil), restando 1.729 trechos válidos e 0 dúvidas pendentes.
   - **Taxa de correção do pré-rótulo:** **18,0%** (**311** trechos corrigidos), com destaque para `pos_graduacao → pesquisa_extensao` (45), `vida_academica → pesquisa_extensao` (43) e `sistemas_ti → vida_academica` (33). Isso evidencia que o domínio de origem da URL não basta para definir o tema do parágrafo.
3. **2ª passagem independente às cegas (`kappa`):** um avaliador LLM isolado recebeu apenas `id` e `texto` de 199 trechos sorteados estratificadamente (sem `url`, sem `tema_previsto` e sem os rótulos da 1ª passagem).
   - **Cohen's Kappa (antes do congelamento, 191 trechos válidos):** **0,862** (principais pares de discordância: `ingresso × vida_academica` = 9, `pesquisa_extensao × vida_academica` = 5, `institucional × pesquisa_extensao` = 3).
   - **Cohen's Kappa (pós-congelamento, 181 trechos válidos):** **0,858**.
4. **Congelamento dos temas:** seguindo a regra de `docs/DATASET.md` (meta ≥ 80 trechos por tema):
   - `estagio` (41 trechos, 23 FAQs) foi fundido em `vida_academica`;
   - `outros` (44 trechos, 1 FAQ) foi removido;
   - `pos_graduacao` (73 trechos, 27 FAQs) foi mantido como tema próprio por relevância acadêmica e boa representatividade nos 3 splits.

---

## 5. Divisão Treino / Validação / Teste

Implementada em `src/prepare.py`:
- **Agrupamento por página:** `StratifiedGroupKFold` (`n_splits=7`, `random_state=42`) agrupado por `url` (5 partes treino, 1 validação, 1 teste), garantindo **0 URLs compartilhadas** entre os splits.
- **Deduplicação inter-splits:** remoção de **65 trechos** do conjunto de treino com similaridade de cosseno TF-IDF `> 0,9` em relação a `val` ou `test`.
- **Avaliação externa:** `data/faq_perguntas.csv` permanece completamente isolado dos splits de treino/validação/teste.

---

## 6. Ética e Privacidade (LGPD)

- Apenas conteúdo público institucional; nenhum dado ou consulta de usuário real foi coletado.
- A coleta bruta (`data/raw/paginas.jsonl`) permanece fora do controle de versão (`.gitignore`).
- Páginas com listas nominais, intimações, bolsistas, egressos e contatos foram descartadas na origem (`_ignorar` em `regras_tema.csv`).
- Mascaramento automático + revisão LGPD nos **1.685 trechos finais** contabilizou:
  - `[NOME]`: **383 ocorrências** em **288 trechos** (via spaCy `pt_core_news_md` + regex de cargos)
  - `[EMAIL]`: **278 ocorrências** em **278 trechos**
  - `[TELEFONE]`: **100 ocorrências** em **100 trechos**
  - `[CPF]`: **0 ocorrências**

---

## 7. Verificação de Ausência de Dataset Público Equivalente

- **Data da verificação:** 10/12/2026.
- **Plataformas consultadas:** Kaggle, Hugging Face Datasets, UCI Machine Learning Repository e Papers with Code.
- **Termos pesquisados:** `"UFC"`, `"Universidade Federal do Ceará"`, `"university website classification portuguese"`, `"text classification OR FAQ"`.
- **Resultado:**
  - No Kaggle e Hugging Face, buscas por `"UFC"` retornam majoritariamente bases de artes marciais mistas (*Ultimate Fighting Championship*).
  - No Hugging Face existem apenas corpora web genéricos em português (como `eduagarcia/CrawlPT` e `BrWaC`), sem recortes nem rotulagem temática específica dos sites da UFC.
  - Na UCI há apenas bases educacionais portuguesas de ensino secundário (*Student Performance*) ou estatísticas de universidades norte-americanas (*University*).
  - **Conclusão:** Não existe dataset público equivalente de trechos institucionais da UFC rotulados por tema.

---

## 8. Limitações e Trabalhos Futuros

1. **Deslocamento de domínio (trechos formais vs. perguntas curtas):** o classificador foi treinado com parágrafos formais (mediana de 165 palavras) e avaliado em perguntas curtas das FAQs (acurácia de 63,2% e macro-F1 de 0,448 nas 394 FAQs vs. 91,3% / 0,910 no teste de trechos). Como trabalho futuro, incluir perguntas reais/sintéticas no conjunto de treino reduz essa lacuna.
2. **Ausência de FAQs de `assistencia_estudantil`:** nenhuma página da PRAE capturada possuía seção no padrão de FAQ, o que penaliza o macro-F1 nas FAQs quando o modelo prevê essa classe.
3. **Estrutura dos sites vs. taxonomia:** páginas sobre o mesmo assunto (ex.: matrícula do SISU no portal `sisu.ufc.br`) geram confusão natural na fronteira `ingresso × vida_academica`.
4. **Temporalidade:** editais, prazos e regras institucionais mudam semestralmente, exigindo re-scraping periódico para uso em produção.
