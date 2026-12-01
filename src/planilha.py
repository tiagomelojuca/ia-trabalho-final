"""Gera data/rotulagem.xlsx a partir de data/trechos.csv.

Abas:
- LEIA-ME: instruções, temas e casos-limite
- m1 ... m5: trechos de cada integrante, com o tema já pré-preenchido
- kappa: 200 trechos para rotular de novo às cegas (sem pré-rótulo)

A planilha pode ser aberta no Excel/LibreOffice ou importada no Google Sheets.

Uso: python src/planilha.py [--forcar]
"""
import argparse
import csv
import random
from collections import defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

RAIZ = Path(__file__).resolve().parent.parent
TRECHOS = RAIZ / "data/trechos.csv"
SAIDA = RAIZ / "data/rotulagem.xlsx"

INTEGRANTES = ["m1", "m2", "m3", "m4", "m5"]
N_KAPPA = 200

TEMAS = [
    ("ingresso", "SISU, ENEM, transferência, mudança de curso, vagas remanescentes, cotas, resultados"),
    ("vida_academica", "matrícula, calendário, trancamento, histórico, declarações, diploma, colação"),
    ("assistencia_estudantil", "auxílios (moradia, alimentação), bolsas da PRAE, restaurante universitário, residência, saúde mental"),
    ("pesquisa_extensao", "PIBIC, monitoria, PET, projetos e bolsas de extensão, eventos científicos"),
    ("pos_graduacao", "mestrado, doutorado, seleções e bolsas de pós"),
    ("estagio", "estágio obrigatório e não obrigatório, termo de compromisso"),
    ("bibliotecas", "empréstimo, renovação, horários, acervo, normalização"),
    ("sistemas_ti", "SIGAA, e-mail institucional, Wi-Fi, senhas"),
    ("institucional", "cursos e campi, reitoria, conselhos, transparência, ouvidoria, transporte, localização"),
    ("outros", "notícias e eventos sem relação com os temas acima, textos genéricos"),
]

CASOS_LIMITE = [
    ("restaurante universitário", "assistencia_estudantil"),
    ("prazo de matrícula", "vida_academica"),
    ("bolsa de auxílio da PRAE", "assistencia_estudantil"),
    ("bolsa de PIBIC, monitoria ou extensão", "pesquisa_extensao"),
    ("bolsa de mestrado ou doutorado", "pos_graduacao"),
    ("pedir documento pelo SIGAA", "vida_academica"),
    ("notícia de pesquisa da UFC", "pesquisa_extensao"),
    ("notícia de evento cultural ou esportivo", "outros"),
    ("página descrevendo um curso de graduação", "institucional"),
]

INSTRUCOES = [
    "COMO REVISAR",
    "",
    "1. Abra a aba com o seu id (m1 a m5).",
    "2. Leia o trecho (coluna texto). A coluna tema já vem com um palpite automático, tirado da seção do site.",
    "3. Se o palpite estiver certo, não mexa. Se estiver errado, escolha o tema correto na lista.",
    "4. Marque descartar = sim se o trecho não faz sentido sozinho: menu, lista de links, texto cortado,",
    "   lista de nomes de pessoas, texto em outra língua.",
    "5. Em dúvida: escolha o melhor palpite e marque obs = duvida. Resolvemos juntos no fim do dia.",
    "   Trecho com dois temas: escolha o predominante e marque obs = multi.",
    "6. Rotule pelo ASSUNTO do trecho, não pelo site de onde veio.",
    "7. Nomes de pessoas já foram trocados por [NOME]. Se ainda achar nome de ALUNO no texto, marque descartar = sim",
    "   (nomes de servidores no exercício do cargo, como um pró-reitor, podem ficar).",
    "",
    "ABA kappa (2ª rotulagem, às cegas)",
    "Cada trecho tem a coluna aba_original. Rotule só os trechos que NÃO são da sua aba.",
    "Não consulte a aba original nem o palpite automático: escolha o tema só lendo o texto.",
    "",
    "Tempo estimado: 10 a 20 segundos por trecho, 1 a 2 horas por pessoa.",
]


def estilo_cabecalho(ws):
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="305496")
    ws.freeze_panes = "A2"


def lista(ws_listas, col, valores):
    for i, v in enumerate(valores, 1):
        ws_listas.cell(row=i, column=col, value=v)
    letra = ws_listas.cell(row=1, column=col).column_letter
    return f"listas!${letra}$1:${letra}${len(valores)}"


def aba_rotulos(wb, nome, linhas, colunas, larguras, validacoes):
    ws = wb.create_sheet(nome)
    ws.append(colunas)
    for linha in linhas:
        ws.append([linha.get(c, "") for c in colunas])
    estilo_cabecalho(ws)
    for col, larg in larguras.items():
        ws.column_dimensions[col].width = larg
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for col, formula in validacoes.items():
        dv = DataValidation(type="list", formula1=formula, allow_blank=True)
        dv.add(f"{col}2:{col}{len(linhas) + 1}")
        ws.add_data_validation(dv)
    return ws


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--forcar", action="store_true", help="sobrescreve uma planilha existente")
    if SAIDA.exists() and not ap.parse_args().forcar:
        raise SystemExit(f"{SAIDA.name} já existe e pode ter revisões. Use --forcar para sobrescrever.")
    with TRECHOS.open(encoding="utf-8") as f:
        trechos = list(csv.DictReader(f))
    rng = random.Random(42)

    # distribui os trechos entre os integrantes (já vêm embaralhados)
    for i, t in enumerate(trechos):
        t["aba_original"] = INTEGRANTES[i % len(INTEGRANTES)]

    # amostra de kappa estratificada pelo tema previsto
    por_tema = defaultdict(list)
    for t in trechos:
        por_tema[t["tema_previsto"]].append(t)
    kappa = []
    for tema, ts in por_tema.items():
        k = round(N_KAPPA * len(ts) / len(trechos))
        kappa.extend(rng.sample(ts, min(k, len(ts))))
    rng.shuffle(kappa)

    wb = Workbook()
    leia = wb.active
    leia.title = "LEIA-ME"
    for linha in INSTRUCOES:
        leia.append([linha])
    leia.append([])
    leia.append(["TEMAS", "inclui"])
    for t in TEMAS:
        leia.append(list(t))
    leia.append([])
    leia.append(["CASOS-LIMITE: trecho sobre...", "tema"])
    for c in CASOS_LIMITE:
        leia.append(list(c))
    leia.column_dimensions["A"].width = 45
    leia.column_dimensions["B"].width = 110
    for row in leia.iter_rows():
        if row[0].value in ("COMO REVISAR", "TEMAS", "CASOS-LIMITE: trecho sobre...") or str(row[0].value).startswith("ABA kappa"):
            row[0].font = Font(bold=True)

    ws_listas = wb.create_sheet("listas")
    f_tema = lista(ws_listas, 1, [t for t, _ in TEMAS])
    f_sim = lista(ws_listas, 2, ["sim", "nao"])
    f_obs = lista(ws_listas, 3, ["duvida", "multi"])
    f_quem = lista(ws_listas, 4, INTEGRANTES)
    ws_listas.sheet_state = "hidden"

    larguras = {"A": 6, "B": 90, "C": 22, "D": 11, "E": 14, "F": 12, "G": 40}
    for m in INTEGRANTES:
        linhas = [{**t, "tema": t["tema_previsto"], "rotulador": m}
                  for t in trechos if t["aba_original"] == m]
        aba_rotulos(wb, m, linhas, ["id", "texto", "tema", "descartar", "obs", "rotulador", "url"],
                    larguras, {"C": f_tema, "D": f_sim, "E": f_obs})

    aba_rotulos(wb, "kappa", kappa, ["id", "texto", "tema_b", "rotulador_b", "aba_original"],
                {"A": 6, "B": 90, "C": 22, "D": 12, "E": 13}, {"C": f_tema, "D": f_quem})

    wb.move_sheet("listas", offset=len(wb.sheetnames))
    wb.save(SAIDA)
    print(f"{SAIDA.relative_to(RAIZ)}: {len(trechos)} trechos em {len(INTEGRANTES)} abas, {len(kappa)} na aba kappa")


if __name__ == "__main__":
    main()
