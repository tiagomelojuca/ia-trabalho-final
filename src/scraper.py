"""Raspa os sites oficiais da UFC listados em data/raw/seeds.csv.

Sites WordPress: lista as páginas pelo sitemap (wp-sitemap.xml).
Outros sites: segue links internos a partir da URL inicial.
Saída: data/raw/paginas.jsonl (uma página por linha). Pode ser interrompido
e retomado: URLs já salvas são puladas.

Uso: python src/scraper.py [--sites prae,sisu]
"""
import argparse
import csv
import json
import random
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
import trafilatura
from bs4 import BeautifulSoup

RAIZ = Path(__file__).resolve().parent.parent
SEEDS = RAIZ / "data/raw/seeds.csv"
SAIDA = RAIZ / "data/raw/paginas.jsonl"

USER_AGENT = "ufc-ia-trabalho/1.0 (trabalho academico de IA - UFC)"
ESPERA = 1.0  # segundos entre requisições (por site)
SITES_EM_PARALELO = 6
EXT_IGNORADAS = re.compile(r"\.(pdf|docx?|xlsx?|pptx?|odt|zip|rar|jpe?g|png|gif|svg|mp4|mp3)$", re.I)

sessao = requests.Session()
sessao.headers["User-Agent"] = USER_AGENT
robots = {}
trava = threading.Lock()  # protege o arquivo de saída e o conjunto de URLs feitas


def permitido(url):
    host = urlparse(url).scheme + "://" + urlparse(url).netloc
    if host not in robots:
        rp = RobotFileParser(host + "/robots.txt")
        try:
            rp.read()
        except Exception:
            rp = None
        robots[host] = rp
    rp = robots[host]
    return rp is None or rp.can_fetch(USER_AGENT, url)


def baixar(url):
    time.sleep(ESPERA)
    try:
        r = sessao.get(url, timeout=30)
    except requests.RequestException as e:
        print(f"  erro {url}: {e}")
        return None
    if r.status_code != 200 or "html" not in r.headers.get("Content-Type", "") and "xml" not in r.headers.get("Content-Type", ""):
        return None
    return r


def locs(xml):
    return re.findall(r"<loc>([^<]+)</loc>", xml)


def urls_sitemap(inicio, max_paginas, max_posts, rng):
    """Páginas (amostra de até max_paginas) e posts mais recentes (até max_posts), só em português."""
    indice = baixar(inicio)
    if indice is None:
        return []
    paginas, posts = [], []
    for sm in locs(indice.text):
        if "/pt/" not in sm or "-posts-" not in sm:
            continue  # ignora en/es, categorias, tags e usuários
        r = baixar(sm)
        if r is None:
            continue
        (paginas if "-posts-page-" in sm else posts).extend(locs(r.text))
    paginas = [u for u in paginas if not EXT_IGNORADAS.search(u)]
    rng.shuffle(paginas)
    # o sitemap lista posts do mais antigo ao mais recente
    return paginas[:max_paginas] + posts[-max_posts:] if max_posts else paginas[:max_paginas]


def extrair(html):
    texto = trafilatura.extract(html, include_comments=False, include_tables=True, favor_precision=True)
    meta = trafilatura.extract_metadata(html)
    return texto, (meta.title if meta else None)


def salvar(f, url, html, seed):
    texto, titulo = extrair(html)
    if not texto:
        return False
    linha = json.dumps({
        "url": url,
        "site": seed["site"],
        "titulo": titulo,
        "texto": texto,
        "tema_semente": seed["tema_semente"],
        "data_coleta": date.today().isoformat(),
    }, ensure_ascii=False) + "\n"
    with trava:
        f.write(linha)
        f.flush()
    return True


def rodar_sitemap(seed, f, feitas, rng):
    urls = urls_sitemap(seed["inicio"], int(seed["max_paginas"]), int(seed["max_posts"]), rng)
    print(f"[{seed['site']}] {len(urls)} URLs no sitemap selecionadas")
    n = 0
    for url in urls:
        if url in feitas or not permitido(url):
            continue
        r = baixar(url)
        if r is not None and salvar(f, url, r.text, seed):
            feitas.add(url)
            n += 1
    print(f"[{seed['site']}] {n} páginas salvas")


def rodar_crawl(seed, f, feitas, profundidade_max=2):
    host = urlparse(seed["inicio"]).netloc
    fila, vistas, n = [(seed["inicio"], 0)], {seed["inicio"]}, 0
    while fila and n < int(seed["max_paginas"]):
        url, prof = fila.pop(0)
        if not permitido(url):
            continue
        r = baixar(url)
        if r is None:
            continue
        if url not in feitas and salvar(f, url, r.text, seed):
            feitas.add(url)
            n += 1
        if prof >= profundidade_max:
            continue
        for a in BeautifulSoup(r.text, "html.parser").find_all("a", href=True):
            prox = urljoin(r.url, a["href"]).split("#")[0].split("?")[0].rstrip("/")
            if urlparse(prox).netloc == host and prox not in vistas and not EXT_IGNORADAS.search(prox):
                vistas.add(prox)
                fila.append((prox, prof + 1))
    print(f"[{seed['site']}] {n} páginas salvas (crawl)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sites", help="lista separada por vírgula (padrão: todos)")
    args = ap.parse_args()
    filtro = set(args.sites.split(",")) if args.sites else None

    feitas = set()
    if SAIDA.exists():
        feitas = {json.loads(l)["url"] for l in SAIDA.open(encoding="utf-8")}

    with SEEDS.open(encoding="utf-8") as s:
        seeds = [x for x in csv.DictReader(s) if not filtro or x["site"] in filtro]

    def rodar(seed):
        if seed["modo"] == "sitemap":
            rodar_sitemap(seed, f, feitas, random.Random(42))
        else:
            rodar_crawl(seed, f, feitas)

    # um site por thread: cada site recebe no máximo 1 requisição por segundo
    with SAIDA.open("a", encoding="utf-8") as f, ThreadPoolExecutor(SITES_EM_PARALELO) as ex:
        list(ex.map(rodar, seeds))


if __name__ == "__main__":
    main()
