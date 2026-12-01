"""Transforma data/raw/paginas.jsonl em trechos pré-rotulados.

1. Remove linhas repetidas em muitas páginas (cookies, rodapés).
2. Separa as páginas de FAQ: os pares (pergunta, resposta) vão para
   data/faq_perguntas.csv e essas páginas ficam fora dos trechos.
3. Quebra as demais páginas em trechos de 40 a 200 palavras.
4. Remove trechos de baixa qualidade (tabelas, listas de links) e dados
   pessoais: e-mails, telefones e CPF por regex; nomes de pessoas por NER
   (spaCy, modelo pt_core_news_md). Trechos que são listas de pessoas são descartados.
5. Pré-rotula cada trecho pela URL (data/raw/regras_tema.csv) ou pelo tema do site.
   Páginas com tema `_ignorar` nas regras são descartadas.
6. Sorteia uma amostra equilibrada por tema em data/trechos.csv.

Uso: python src/trechos.py [--total 1800]
"""
import argparse
import csv
import json
import random
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import spacy

RAIZ = Path(__file__).resolve().parent.parent
PAGINAS = RAIZ / "data/raw/paginas.jsonl"
REGRAS = RAIZ / "data/raw/regras_tema.csv"
SAIDA_TRECHOS = RAIZ / "data/trechos.csv"
SAIDA_FAQ = RAIZ / "data/faq_perguntas.csv"

MIN_PALAVRAS, MAX_PALAVRAS = 40, 200
MAX_TRECHOS_POR_PAGINA = 6
FAQ_URL = re.compile(r"perguntas-frequentes|/faq|duvidas-frequentes", re.I)

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
TELEFONE = re.compile(r"\(?\b\d{2}\)?\s?\d{4,5}[-.\s]?\d{4}\b")
CPF = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")

MAX_NOMES = 3  # trecho com mais nomes que isso é uma lista de pessoas: descartado
# O NER às vezes marca termos institucionais como pessoa ("Auxílio Moradia", "Anexo I")
# e às vezes emenda o nome no que vem depois ("Fulana de Tal DIVISÃO DE ...").
# Só a sequência de palavras com cara de nome antes de uma dessas palavras é mascarada.
NAO_NOME = set("""
auxilio auxilios bloco anexo duvidas frequentes cotas endereco curriculo lattes certidao negativa
termo aditivo cum laude magna summa superintendencia pro proreitor proreitora proreitoria professor
professora magisterio superior areas verdes bolsa bolsas outras dificuldades requerimento doutor
honoris causa emerito emerita construtora ltda visitante nacional design departamento curso centro
programa edital portaria resolucao universidade ufc coordenadoria coordenacao secretaria campus
biblioteca restaurante residencia sistema plataforma premio semana encontro mostra seminario
instituto faculdade escola nucleo laboratorio projeto conselho camara comissao divisao setor
secao assessoria fone titulo mudanca busca capes distincao operacionalizacao certificado assistencia
gabinete reitoria ministerio periodo
""".split())
CONECTIVOS = {"de", "da", "do", "dos", "das", "e"}
PALAVRA_NOME = re.compile(r"[A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõçü'’]+$")
_CAP = r"[A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõçü'’]+"
# Cargo seguido de nome, que o NER costuma perder ("Chefe: Fulana de Tal", "Profª. Fulana Tal")
CARGO = re.compile(
    r"(?:\b(?:[Cc]hefe|[Dd]iretora?|[Cc]oordenadora?|[Cc]oordenador\(a\)|[Rr]esponsável|[Aa]utora?"
    r"|[Oo]rientadora?|[Bb]ibliotecária|[Cc]ontato|Fonte|TITULAR|SUPLENTE)\s*:?"
    r"|\b(?:Prof|Profa|Profª|Dr|Dra)\.)\s*"
    rf"({_CAP}(?:\s+(?:(?:de|da|do|dos|das|e)\s+)?{_CAP})+)")
# ...mas "Campus do Pici Prof. Prisco Bezerra" e "Rua Dr. Fulano" são nomes de lugar: ficam
LUGAR = re.compile(r"(?i)\b(campus|av\.|avenida|rua|escola|eemti|instituto|biblioteca|audit[óo]rio"
                   r"|liceu|sala|pra[çc]a|hospital|col[ée]gio|c[áa]tedra|estante|nomead[oa])\s+([\w.]+\s+){0,5}$")
nlp = None


def normalizar(t):
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"\s+", " ", t)).strip()


def carregar_paginas():
    vistas, paginas = set(), []
    for linha in PAGINAS.open(encoding="utf-8"):
        p = json.loads(linha)
        if p["url"] not in vistas:
            vistas.add(p["url"])
            paginas.append(p)
    return paginas


def linhas_repetidas(paginas):
    """Linhas que aparecem em 5+ páginas e em 2%+ delas são boilerplate."""
    cont = Counter()
    for p in paginas:
        cont.update({normalizar(l) for l in p["texto"].splitlines() if l.strip()})
    limite = max(5, int(0.02 * len(paginas)))
    return {l for l, n in cont.items() if n >= limite}


def carregar_regras():
    with REGRAS.open(encoding="utf-8") as f:
        regras = [(r["padrao"].lower(), r["tema"]) for r in csv.DictReader(f) if r["padrao"]]
    return sorted(regras, key=lambda r: -len(r[0]))  # padrão mais específico primeiro


def tema_previsto(pagina, regras):
    url = pagina["url"].lower()
    for padrao, tema in regras:
        if padrao in url:
            return tema
    return pagina["tema_semente"]


def baixa_qualidade(texto):
    """Tabelas vazias, listas de links e textos com pouca letra."""
    letras = sum(c.isalpha() for c in texto) / len(texto)
    return letras < 0.65 or texto.count("|") > 8 or texto.count("(link externo)") + texto.count("(PDF") > 3


def anonimizar(texto):
    """Devolve o texto sem dados pessoais, ou None se for uma lista de contatos."""
    if len(EMAIL.findall(texto)) >= 2 or len(TELEFONE.findall(texto)) >= 2:
        return None
    texto = EMAIL.sub("[EMAIL]", texto)
    texto = CPF.sub("[CPF]", texto)
    return TELEFONE.sub("[TELEFONE]", texto)


def nome_no_inicio(palavras):
    """Quantas das (texto, início, fim) iniciais formam um nome de 2+ palavras (0 se não formam)."""
    n = 0
    for i, (p, _, _) in enumerate(palavras):
        if p.lower() in CONECTIVOS and n:
            continue
        if not PALAVRA_NOME.match(p) or normalizar(p) in NAO_NOME:
            break
        n = i + 1
    return n if sum(p.lower() not in CONECTIVOS for p, _, _ in palavras[:n]) >= 2 else 0


def spans_de_nomes(doc):
    """Posições (início, fim) dos nomes de pessoas no texto: entidades PER do NER e nomes após um cargo."""
    spans = []
    for e in doc.ents:
        if e.label_ == "PER":
            palavras = [(t.text, t.idx, t.idx + len(t.text)) for t in e]
            n = nome_no_inicio(palavras)
            if n:
                spans.append((palavras[0][1], palavras[n - 1][2]))
    for m in CARGO.finditer(doc.text):
        palavras = [(w.group(), m.start(1) + w.start(), m.start(1) + w.end())
                    for w in re.finditer(r"\S+", m.group(1))]
        n = nome_no_inicio(palavras)
        if n:
            spans.append((palavras[0][1], palavras[n - 1][2]))
    unidos = []  # junta spans sobrepostos (o mesmo nome achado pelo NER e pelo cargo)
    for ini, fim in sorted(spans):
        if LUGAR.search(doc.text[max(0, ini - 50):ini]):
            continue
        if unidos and ini <= unidos[-1][1]:
            unidos[-1] = (unidos[-1][0], max(fim, unidos[-1][1]))
        else:
            unidos.append((ini, fim))
    return unidos


def mascarar_nomes(textos):
    """Troca nomes de pessoas por [NOME]. Devolve (texto, nº de nomes) para cada trecho.

    Um nome achado em um trecho é mascarado em todos: o mesmo nome pode aparecer
    em outro trecho sem nada em volta que o denuncie ("o Farmacêutico Fulano Tal").
    """
    global nlp
    if nlp is None:
        nlp = spacy.load("pt_core_news_md", exclude=["parser", "lemmatizer", "morphologizer", "attribute_ruler"])
    por_trecho, achados = [], set()
    for doc in nlp.pipe(textos, batch_size=8):  # lotes pequenos: o modelo usa bastante memória
        nomes = spans_de_nomes(doc)
        achados.update(doc.text[ini:fim] for ini, fim in nomes)
        por_trecho.append((doc.text, nomes))
    outros = re.compile(r"\b(" + "|".join(map(re.escape, sorted(achados, key=len, reverse=True))) + r")\b")
    saida = []
    for texto, nomes in por_trecho:
        for ini, fim in reversed(nomes):
            texto = texto[:ini] + "[NOME]" + texto[fim:]
        texto, n_outros = outros.subn("[NOME]", texto) if achados else (texto, 0)
        saida.append((texto, len(nomes) + n_outros))
    return saida


def quebrar(linhas):
    """Agrupa linhas consecutivas em trechos de MIN a MAX palavras."""
    trechos, atual = [], []
    n_atual = 0
    for linha in linhas:
        palavras = linha.split()
        if len(palavras) > MAX_PALAVRAS:  # parágrafo enorme: quebra por frases
            frases = re.split(r"(?<=[.!?;])\s+", linha)
        else:
            frases = [linha]
        for frase in frases:
            n = len(frase.split())
            if atual and n_atual + n > MAX_PALAVRAS:
                trechos.append(" ".join(atual))
                atual, n_atual = [], 0
            atual.append(frase)
            n_atual += n
    if atual:
        trechos.append(" ".join(atual))
    return [t for t in trechos if MIN_PALAVRAS <= len(t.split()) <= MAX_PALAVRAS]


def extrair_faq(pagina, linhas, tema):
    pares, pergunta, resposta = [], None, []
    for linha in linhas:
        if linha.endswith("?") and len(linha.split()) <= 40:
            if pergunta and resposta:
                pares.append((pergunta, " ".join(resposta)))
            pergunta, resposta = linha.lstrip("-•* ").strip(), []
        elif pergunta:
            resposta.append(linha)
    if pergunta and resposta:
        pares.append((pergunta, " ".join(resposta)))
    return [{"pergunta": q, "resposta": r[:1000], "url": pagina["url"], "tema_previsto": tema}
            for q, r in pares]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--total", type=int, default=1800, help="tamanho da amostra de trechos")
    args = ap.parse_args()
    rng = random.Random(42)

    paginas = carregar_paginas()
    boiler = linhas_repetidas(paginas)
    regras = carregar_regras()

    todos, faq, vistos = [], [], set()
    descartes = Counter()
    for p in paginas:
        linhas = [l.strip() for l in p["texto"].splitlines()
                  if l.strip() and normalizar(l) not in boiler]
        tema = tema_previsto(p, regras)
        if tema == "_ignorar":  # página com dados pessoais ou sem conteúdo útil
            descartes["pagina_ignorada"] += 1
            continue
        if FAQ_URL.search(p["url"]):
            faq.extend(extrair_faq(p, linhas, tema))
            continue
        trechos_pagina = []
        for t in quebrar(linhas):
            if baixa_qualidade(t):
                descartes["baixa_qualidade"] += 1
                continue
            t = anonimizar(t)
            if t is None:
                descartes["contatos"] += 1
                continue
            chave = normalizar(t)
            if chave in vistos:
                descartes["duplicado"] += 1
                continue
            vistos.add(chave)
            trechos_pagina.append(t)
        rng.shuffle(trechos_pagina)
        for t in trechos_pagina[:MAX_TRECHOS_POR_PAGINA]:
            todos.append({"texto": t, "url": p["url"], "site": p["site"],
                          "tema_previsto": tema, "data_coleta": p["data_coleta"]})

    print(f"Mascarando nomes em {len(todos)} trechos (leva alguns minutos)...")
    mascarados = []
    for t, (texto, n_nomes) in zip(todos, mascarar_nomes([t["texto"] for t in todos])):
        if n_nomes > MAX_NOMES:
            descartes["lista_de_pessoas"] += 1
            continue
        descartes["nomes_mascarados"] += n_nomes
        mascarados.append({**t, "texto": texto})
    todos = mascarados

    # amostra equilibrada: divide o total igualmente entre os temas;
    # o que sobrar de temas pequenos vai para os maiores
    por_tema = defaultdict(list)
    for t in todos:
        por_tema[t["tema_previsto"]].append(t)
    for lista in por_tema.values():
        rng.shuffle(lista)
    cotas, restante = {}, args.total
    for i, (tema, lista) in enumerate(sorted(por_tema.items(), key=lambda kv: len(kv[1]))):
        cotas[tema] = min(len(lista), restante // (len(por_tema) - i))
        restante -= cotas[tema]
    amostra = [t for tema, lista in por_tema.items() for t in lista[:cotas[tema]]]
    rng.shuffle(amostra)

    campos = ["id", "texto", "url", "site", "tema_previsto", "data_coleta"]
    with SAIDA_TRECHOS.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        for i, t in enumerate(amostra, 1):
            w.writerow({"id": i, **t})
    respostas = mascarar_nomes([EMAIL.sub("[EMAIL]", TELEFONE.sub("[TELEFONE]", q["resposta"])) for q in faq])
    for q, (texto, _) in zip(faq, respostas):
        q["resposta"] = texto
    with SAIDA_FAQ.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["pergunta", "resposta", "url", "tema_previsto"])
        w.writeheader()
        w.writerows(faq)

    print(f"{len(paginas)} páginas, {len(todos)} trechos candidatos, descartes: {dict(descartes)}")
    print(f"{len(amostra)} trechos em {SAIDA_TRECHOS.name}; {len(faq)} perguntas em {SAIDA_FAQ.name}")
    print("\ntema                     candidatos  amostra")
    for tema in sorted(por_tema):
        print(f"{tema:25s} {len(por_tema[tema]):10d} {cotas[tema]:8d}")


if __name__ == "__main__":
    main()
