# Dataset: Trechos dos sites oficiais da UFC rotulados por tema

*Como construir o dataset, passo a passo. Contexto em [PROPOSTA.md](PROPOSTA.md).*

## 1. Resumo

| | |
|---|---|
| **Conteúdo** | Trechos de texto (parágrafos) das páginas oficiais da UFC, cada um com 1 de ~10 temas |
| **Origem** | 100% scraping de sites `ufc.br` |
| **Trabalho manual** | Rotular: confirmar ou corrigir um rótulo automático |
| **Meta** | ≥ 1.500 trechos rotulados, ≥ 80 por tema (a SPEC pede no mínimo 1.000 textos) |
| **Esforço** | ~300 trechos por pessoa; ~1–2 h cada |

Fluxo:
1. Raspar os sites.
2. Quebrar as páginas em trechos.
3. Gerar o pré-rótulo de cada trecho a partir da seção do site.
4. A equipe confirma ou corrige os rótulos.
5. Separar treino, validação e teste.

## 2. Scraping (`src/scraper.py`)

### Escopo

- **Só sites oficiais** no domínio `ufc.br` e subdomínios:
  - portal e notícias;
  - pró-reitorias (graduação, assuntos estudantis, pesquisa e pós-graduação, extensão);
  - bibliotecas;
  - restaurante universitário;
  - páginas de ingresso;
  - páginas de FAQ dos setores.
- **Redes sociais ficam de fora.** Os termos de uso proíbem scraping e os comentários têm dados pessoais.
- **PDFs ficam de fora.** São trabalhosos de extrair e não são necessários.

### Sites raspados

`data/raw/seeds.csv` lista os 11 sites. Colunas:

| coluna | descrição |
|--------|-----------|
| `site` | nome curto |
| `modo` | `sitemap` (WordPress) ou `crawl` (segue links) |
| `inicio` | sitemap ou página inicial |
| `tema_semente` | tema padrão das páginas do site (seção 3) |
| `max_paginas`, `max_posts` | quantas páginas fixas sortear e quantas notícias recentes pegar |

| Site | Endereço | Tema padrão |
|------|----------|-------------|
| PROGRAD | prograd.ufc.br | `vida_academica` |
| SISU | sisu.ufc.br | `ingresso` |
| PRAE | prae.ufc.br | `assistencia_estudantil` |
| PRPPG | prppg.ufc.br | `pos_graduacao` |
| PREX | prex.ufc.br | `pesquisa_extensao` |
| Estágios | estagios.ufc.br | `estagio` |
| Bibliotecas | biblioteca.ufc.br | `bibliotecas` |
| UFCInfra | ufcinfra.ufc.br | `institucional` |
| Ouvidoria | ouvidoria.ufc.br | `institucional` |
| STI | sti.ufc.br | `sistemas_ti` |
| Portal | www.ufc.br | `institucional` |

### Como o crawler funciona

1. **Lista de páginas:** quase todos os sites são WordPress e publicam um sitemap (`wp-sitemap.xml`) com todas as páginas. O crawler sorteia até `max_paginas` páginas fixas e pega as `max_posts` notícias mais recentes, só em português. Os sites sem sitemap (STI e portal) são percorridos seguindo links internos, com profundidade máxima de 2.
2. **Boa conduta:**
   - checa o `robots.txt` e respeita o que ele proibir;
   - espera 1 s entre requisições a um mesmo site (até 6 sites em paralelo);
   - usa um User-Agent identificado.
3. **Extração:** baixa com `requests` e tira o texto principal com `trafilatura`, que já remove menu e rodapé.
4. **Saída:** `data/raw/paginas.jsonl`, uma página por linha, com os campos `url`, `site`, `titulo`, `texto`, `tema_semente` e `data_coleta`. Se for interrompido, o crawler retoma de onde parou.

**Este arquivo não vai para o repositório** (está no `.gitignore`). É a coleta bruta e contém nomes de pessoas citadas nas páginas. Quem quiser reproduzir o trabalho roda o `scraper.py`. Só os trechos já anonimizados são publicados (seção 7).

Resultado da coleta de 01/12/2026: **2.095 páginas**.

## 3. Temas

Os temas são poucos e amplos de propósito: rotular fica rápido e a concordância entre rotuladores fica alta. A lista abaixo é a inicial. Ela é **congelada no Dia 1, depois de olhar o que o scraping trouxe**: um tema com menos de 80 trechos é fundido com o mais próximo.

| Tema | Inclui |
|------|--------|
| `ingresso` | SISU, ENEM, transferência, vagas remanescentes, cotas, resultados |
| `vida_academica` | matrícula, calendário, trancamento, histórico, declarações, diploma, colação |
| `assistencia_estudantil` | auxílios (moradia, alimentação), bolsas da PRAE, restaurante universitário, residência |
| `pesquisa_extensao` | PIBIC, monitoria, projetos e bolsas de extensão, PET, eventos científicos |
| `pos_graduacao` | mestrado, doutorado, seleções e bolsas de pós |
| `estagio` | estágio obrigatório e não obrigatório, termo de compromisso |
| `bibliotecas` | empréstimo, renovação, horários, acervo, normalização |
| `sistemas_ti` | SIGAA, e-mail institucional, Wi-Fi, senhas |
| `institucional` | cursos e campi, reitoria, conselhos, transparência, contatos, localização |
| `outros` | notícias e eventos sem relação com os temas acima, textos genéricos |

## 4. Páginas → trechos (`src/trechos.py`)

1. **Pré-rotular a página:** `data/raw/regras_tema.csv` associa trechos de URL a temas, e o padrão mais específico vence. Por exemplo, `iniciacao-cientifica` → `pesquisa_extensao`, mesmo dentro do site da PRPPG. Sem regra, vale o tema padrão do site.
2. **Ignorar páginas:** as regras com tema `_ignorar` descartam páginas inteiras: intimações, listas de premiados e bolsistas, contatos, fichas de curso com nomes da coordenação e páginas internas dos sites.
3. **Remover linhas repetidas** em muitas páginas (avisos de cookies, rodapés que escaparam).
4. **Separar as páginas de FAQ** (URL com `perguntas-frequentes`, `faq` ou `duvidas-frequentes`):
   - elas **não entram** nos trechos;
   - os pares (pergunta, resposta) vão para `data/faq_perguntas.csv`;
   - esse arquivo serve para a avaliação com perguntas reais (PROPOSTA §4).
5. **Quebrar** o texto por parágrafo e juntar parágrafos vizinhos até formar trechos de **40 a 200 palavras**. Cada página contribui com no máximo 6 trechos.
6. **Descartar:**
   - trechos de baixa qualidade (tabelas vazias, listas de links);
   - listas de contatos (2 ou mais e-mails ou telefones);
   - duplicatas.
7. **Anonimizar:**
   - e-mails, telefones e CPFs avulsos viram `[EMAIL]`, `[TELEFONE]` e `[CPF]` (regex);
   - nomes de pessoas viram `[NOME]`, com reconhecimento de entidades do spaCy (`pt_core_news_md`). Só são mascarados nomes com 2 ou mais palavras e sem vocabulário institucional, porque o modelo às vezes confunde termos como "Auxílio Moradia" ou "Anexo I" com pessoas. Quando o NER emenda o nome no texto seguinte ("Fulana de Tal DIVISÃO DE..."), só a parte com cara de nome é mascarada;
   - nomes depois de um cargo ("Chefe:", "Diretora:", "Coordenador(a):", "Autor:", "Fonte:", "Prof.", "Profª.", "Dr." etc.) também viram `[NOME]`, mesmo quando o NER não os reconhece;
   - um nome achado em um trecho é mascarado em todos os trechos em que aparecer;
   - nomes de lugares que homenageiam pessoas ("Campus do Pici Prof. Prisco Bezerra", "Biblioteca de Ciências da Saúde Professor Jurandir Marães Picanço", "Auditório Profª. Elidihara Trigueiro Guimarães") ficam no texto: nomeiam o lugar, não tratam de dados da pessoa;
   - trechos com mais de 3 nomes são listas de pessoas e são descartados;
   - as respostas de `faq_perguntas.csv` passam pela mesma limpeza.
8. **Amostrar:** sortear 1.800 trechos, equilibrando os temas.

Saída: `data/trechos.csv`, com as colunas `id`, `texto`, `url`, `site`, `tema_previsto` e `data_coleta`.

**Resultado de 01/12/2026:** 2.248 trechos candidatos, 542 nomes mascarados, 65 listas de pessoas descartadas, 1.800 trechos na amostra (315 deles com `[NOME]`) e 395 perguntas de FAQ.

**Revisão LGPD de 01/12/2026:** uma varredura dos arquivos publicados achou nomes que a primeira versão do mascaramento deixou passar (diretores e chefes de setor, coordenadores de projeto, autores de trabalhos premiados, uma lista de servidores). A detecção foi corrigida como descrito acima e reaplicada nos trechos já sorteados, sem refazer a amostra, para não perder a rotulagem em andamento: 21 trechos ganharam `[NOME]` e 6 viraram listas de pessoas e saíram da amostra (ids 561, 572, 904, 1411, 1482 e 1628), que ficou com **1.794 trechos**. A planilha `rotulagem.xlsx`, os splits e o baseline foram regenerados. A varredura não achou e-mails, telefones ou CPFs sem máscara.

| tema previsto | trechos na amostra | perguntas de FAQ |
|---------------|-------------------:|-----------------:|
| `ingresso` | 259 | 158 |
| `vida_academica` | 260 | 110 |
| `assistencia_estudantil` | 260 | 0 |
| `pesquisa_extensao` | 259 | 6 |
| `bibliotecas` | 208 | 55 |
| `institucional` | 215 | 0 |
| `pos_graduacao` | 146 | 30 |
| `sistemas_ti` | 145 | 13 |
| `estagio` | 46 | 23 |
| `outros` | 2 | 0 |

Dois temas pedem atenção:
- **`estagio`:** só 46 trechos, porque o site de estágios é pequeno. Se continuar abaixo de 80 depois da revisão, fundir com `vida_academica`.
- **`outros`:** quase vazio, porque nenhum site tem esse tema como padrão. Os revisores devem mover para `outros` as notícias de eventos sem relação com os demais temas. Se terminar com menos de 80, o tema é eliminado.

## 5. Rotulagem

### Como

A planilha `data/rotulagem.xlsx` já está pronta. Ela foi gerada por `src/planilha.py`.

| aba | conteúdo |
|-----|----------|
| `LEIA-ME` | instruções, temas e casos-limite |
| `m1` … `m5` | 360 trechos por integrante; a coluna `tema` já vem com o palpite automático, e `tema`, `descartar` e `obs` têm lista suspensa |
| `kappa` | 200 trechos para a segunda rotulagem às cegas (ver "O que medir") |

1. Subir `rotulagem.xlsx` no Google Drive e abrir com o Google Sheets. As listas suspensas são mantidas.
2. Cada integrante abre a sua aba e, para cada trecho, lê, **confirma ou troca** o tema e marca `descartar=sim` se o texto não fizer sentido sozinho: menu, lista de links, texto cortado ou lista de nomes de pessoas.
3. Ao terminar, baixar a planilha como .xlsx (Arquivo > Fazer download > Microsoft Excel), salvar em `data/rotulagem.xlsx` e rodar `python src/consolidar.py`. O script:
   - gera `data/dataset.csv`;
   - calcula a taxa de correção e o kappa;
   - avisa se ainda há dúvidas pendentes.

Confirmar um pré-rótulo leva ~10–20 s, então dá **~1–2 h por pessoa**.

### Regras

- Rotule pelo **assunto principal** do trecho.
- Trecho que mistura temas: escolha o predominante e marque `obs=multi`.
- Em dúvida: dê o melhor palpite e marque `obs=duvida`. As dúvidas são resolvidas em grupo no fim do dia.

### Casos-limite já decididos

| Trecho sobre... | Tema |
|-----------------|------|
| restaurante universitário | `assistencia_estudantil` |
| prazo de matrícula | `vida_academica` (não é `ingresso`, mesmo sendo de calouro) |
| bolsa de auxílio da PRAE | `assistencia_estudantil` |
| bolsa de PIBIC ou de extensão | `pesquisa_extensao` |
| bolsa de mestrado ou doutorado | `pos_graduacao` |
| pedir documento pelo SIGAA | `vida_academica` (o assunto é o documento, não o sistema) |
| notícia de pesquisa da UFC | `pesquisa_extensao` |
| notícia de evento cultural ou esportivo | `outros` |

Toda decisão nova entra nesta tabela.

### O que medir (entra no vídeo)

- **Taxa de correção do pré-rótulo:** % de trechos em que o tema humano ≠ `tema_previsto`. Mostra quanto o rótulo automático erra e justifica a rotulagem manual.
- **Concordância (kappa):**
  1. A aba `kappa` já traz **200 trechos** sorteados e estratificados por tema.
  2. Uma **segunda pessoa** rotula cada trecho de novo, **sem ver o pré-rótulo nem o rótulo da primeira**. A coluna `aba_original` indica de quem é o trecho; quem rotula não pode ser o dono daquela aba.
  3. O `consolidar.py` calcula o kappa (`sklearn.metrics.cohen_kappa_score`) e lista os pares de temas com mais discordância.
  4. Interpretação: ≥ 0,80 é muito bom; entre 0,60 e 0,80 é aceitável, com discussão dos temas que mais se confundem; abaixo de 0,60, fundir esses temas.

## 6. Divisão treino / validação / teste (`src/prepare.py`)

Trechos da mesma página são muito parecidos. Se fossem para splits diferentes, o modelo "veria" o teste durante o treino. Por isso a divisão é **por página**: todos os trechos de uma mesma URL ficam no mesmo split.

| Split | Proporção | Como |
|-------|----------:|------|
| Treino | 70% | `GroupShuffleSplit` agrupando por `url`, estratificando por tema na medida do possível |
| Validação | 15% | idem |
| Teste | 15% | idem |
| Perguntas das FAQs | à parte | `faq_perguntas.csv`; essas páginas nunca entram no treino |

Conferências:
- todo tema aparece nos 3 splits;
- não há trecho quase idêntico entre treino e teste (similaridade TF-IDF de cosseno > 0,9). Se houver, remover do treino.

**Os splits são congelados no Dia 2:** commit com os arquivos e o hash no README.

## 7. Ética e LGPD

O dataset contém só conteúdo **institucional e público**, sem perguntas nem dados de usuários. Mesmo assim, as páginas citam pessoas, e a LGPD pede que se trate só o necessário (princípio da necessidade, art. 6º, III). O modelo não precisa de nomes para nada.

| Camada | O que é feito |
|--------|---------------|
| Coleta bruta | `paginas.jsonl` fica só localmente (`.gitignore`) e não é publicado |
| Páginas | intimações, listas de premiados, bolsistas, egressos e contatos são ignoradas inteiras (`_ignorar` em `regras_tema.csv`) |
| Trechos | e-mails, telefones e CPF → regex; nomes → spaCy; listas de contatos e de pessoas → descartadas (seção 4) |
| Revisão humana | nome de aluno que escapou → `descartar=sim` |

Fica a critério da revisão o nome de **servidor no exercício do cargo** (ex.: "o pró-reitor X"). É informação funcional pública, e muitos casos são nomes de prédios e auditórios ("Auditório Prof. Fulano").

Outros cuidados:
- O crawler respeita o `robots.txt` e o limite de requisições.
- Citar no dataset que o conteúdo pertence à UFC e informar a URL de origem de cada trecho.

## 8. Publicação

Publicar no **Hugging Face Datasets** (ou no GitHub) com um `docs/DATASHEET.md`:
- **O quê:** tarefa, temas com definições, contagens por tema e por split.
- **Como foi coletado:** sites, período, número de páginas e trechos, regras do crawler.
- **Como foi rotulado:** pré-rótulo, quem rotulou, taxa de correção, kappa.
- **Divisão:** por página, e por quê.
- **Limitações:**
  - os temas refletem a estrutura dos sites;
  - o texto é formal, diferente das perguntas reais;
  - o conteúdo muda com o tempo.

**Busca por dataset público equivalente:** procurar no Kaggle, Hugging Face, UCI e Papers with Code com os termos `UFC`, `Universidade Federal do Ceará` e `university website classification portuguese`. Registrar data e prints.

## 9. Checklist

- [x] `seeds.csv` montado (11 sites)
- [x] `scraper.py` rodado; `paginas.jsonl` com 2.095 páginas
- [x] `trechos.py` rodado: `trechos.csv` (1.800) e `faq_perguntas.csv` (395)
- [x] Planilha `rotulagem.xlsx` gerada
- [ ] Temas congelados (decidir `estagio` e `outros`)
- [ ] Rotulagem concluída e dúvidas resolvidas
- [ ] Temas das perguntas de FAQ (`faq_perguntas.csv`) conferidos
- [ ] Taxa de correção do pré-rótulo calculada
- [ ] Kappa em 200 trechos
- [ ] Dados pessoais removidos
- [ ] ≥ 1.500 trechos rotulados; todo tema com ≥ 80 e presente nos 3 splits
- [ ] Splits por página congelados (commit + hash)
- [ ] Busca por dataset público registrada
- [ ] Dataset publicado + `DATASHEET.md`
