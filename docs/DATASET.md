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

### Sementes

`data/raw/seeds.csv` lista os pontos de partida, montados no Dia 1 navegando nos sites. Colunas:

| coluna | exemplo |
|--------|---------|
| `url` | página inicial de um setor |
| `tema_semente` | o tema mais provável daquela seção (seção 3) |
| `faq` | `sim` se for uma página de perguntas frequentes |

### Regras do crawler

1. **Navegação:** seguir só os links internos do mesmo subdomínio, com profundidade máxima de 2 e até ~100 páginas por semente.
2. **Boa conduta:**
   - checar o `robots.txt` (`urllib.robotparser`) e respeitar o que ele proibir;
   - esperar 1 s entre requisições;
   - usar um User-Agent identificado (`ufc-ia-trabalho (contato: <e-mail da equipe>)`).
3. **Extração:** baixar com `requests` e tirar o texto principal com `trafilatura`, que já remove menu e rodapé.
4. **Saída:** `data/raw/paginas.jsonl`, uma página por linha, com os campos `url`, `titulo`, `texto`, `tema_semente`, `faq` e `data_coleta`.

Meta: 300–600 páginas, o suficiente para gerar alguns milhares de trechos.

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

1. **Quebrar** o texto de cada página por parágrafo e juntar parágrafos vizinhos até formar trechos de **40 a 200 palavras**.
2. **Descartar:**
   - trechos com menos de 40 palavras;
   - textos repetidos em muitas páginas (avisos de cookies, rodapés que escaparam);
   - duplicatas exatas.
3. **Pré-rotular:** o `tema_semente` da página vira o `tema_previsto` de cada trecho.
4. **Separar as páginas de FAQ:**
   - elas **não entram** em `trechos.csv`;
   - extrair os pares (pergunta, resposta) para `data/faq_perguntas.csv`, com as colunas `pergunta`, `resposta`, `url` e `tema`;
   - o tema vem do `tema_semente` e é confirmado na rotulagem;
   - esse arquivo serve para a avaliação com perguntas reais (PROPOSTA §4).
5. **Amostrar:** se houver mais trechos do que o necessário, sortear ~1.800 estratificados por `tema_previsto`. Sobra uma folga para os descartes durante a rotulagem.

Saída: `data/trechos.csv`, com as colunas `id`, `texto`, `url`, `tema_previsto` e `data_coleta`.

## 5. Rotulagem

### Como

1. Importar `trechos.csv` numa **planilha compartilhada** (Google Sheets), com uma aba por integrante e ~360 trechos cada.
2. Acrescentar as colunas:
   - `tema`, com lista suspensa dos temas da seção 3, já preenchida com o `tema_previsto`;
   - `descartar` (sim/não);
   - `obs`.
3. Para cada trecho, ler, **confirmar ou trocar** o tema e marcar `descartar=sim` se o texto não fizer sentido sozinho (menu, lista de links, texto cortado).
4. Registrar o próprio id (`m1`…`m5`) na coluna `rotulador`.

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
  1. Sortear **200 trechos**, estratificados por tema.
  2. Uma **segunda pessoa** rotula esses trechos de novo, **sem ver o pré-rótulo nem o rótulo da primeira**.
  3. Calcular o kappa:
     ```python
     from sklearn.metrics import cohen_kappa_score
     cohen_kappa_score(df["tema_a"], df["tema_b"])
     ```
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

- O dataset contém só conteúdo **institucional e público**, sem perguntas nem dados de usuários.
- Mesmo assim, buscar com regex nomes próprios, e-mails e telefones. São comuns em páginas de contato de servidores.
  - Trechos que são só listas de contatos: descartar.
  - Dados pessoais avulsos em outros trechos: trocar por `[NOME]`, `[EMAIL]` etc.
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

- [ ] `seeds.csv` montado
- [ ] `scraper.py` rodado; `paginas.jsonl` com 300+ páginas
- [ ] Temas congelados após ver as contagens
- [ ] `trechos.py` rodado: `trechos.csv` (~1.800) e `faq_perguntas.csv`
- [ ] Rotulagem concluída e dúvidas resolvidas
- [ ] Taxa de correção do pré-rótulo calculada
- [ ] Kappa em 200 trechos
- [ ] Dados pessoais removidos
- [ ] ≥ 1.500 trechos rotulados; todo tema com ≥ 80 e presente nos 3 splits
- [ ] Splits por página congelados (commit + hash)
- [ ] Busca por dataset público registrada
- [ ] Dataset publicado + `DATASHEET.md`
