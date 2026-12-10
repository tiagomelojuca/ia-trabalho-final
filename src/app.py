"""Interface web do assistente (Gradio).

Uso: python src/app.py   → abre em http://localhost:7860
Com --share, o Gradio gera um link público temporário (útil no Colab).
"""
import os
import sys

os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")  # sem isso o Gradio pode travar sem internet

import gradio as gr  # noqa: E402

from assistente import Assistente  # noqa: E402

assistente = Assistente()
NOME_MODELO = type(assistente.clf).__name__.replace("Classificador", "")

EXEMPLOS = [
    "esqueci minha senha do sigaa",
    "quando sai a lista de espera do sisu?",
    "como solicitar auxílio moradia estudantil na prae?",
    "estou com livro emprestado da biblioteca, posso me inscrever no sisu?",
    "quem ganhou a copa do mundo de 2002?",
]


def responder(pergunta, limiar):
    assistente.limiar = limiar
    r = assistente.responder(pergunta)
    cabecalho = f"**Tema:** `{r['tema']}` · **confiança:** {r['confianca']:.0%}"
    if not r["sabe"]:
        return f"{cabecalho}\n\n🤷 {r['resposta']}"
    partes = [cabecalho, ""]
    for i, f in enumerate(r["fontes"], 1):
        partes.append(f"**{i}.** {f['texto']}\n\n🔗 [{f['url']}]({f['url']})\n")
    return "\n".join(partes)


with gr.Blocks(title="Assistente UFC") as demo:
    gr.Markdown(f"# Assistente UFC\nResponde com trechos dos sites oficiais da UFC. Classificador: **{NOME_MODELO}**.")
    pergunta = gr.Textbox(label="Sua pergunta", placeholder="ex.: como peço auxílio moradia?")
    limiar = gr.Slider(0, 1, value=assistente.limiar, step=0.05, label="Limiar de confiança (abaixo dele: 'não sei')")
    botao = gr.Button("Perguntar", variant="primary")
    saida = gr.Markdown()
    gr.Examples(EXEMPLOS, inputs=pergunta)
    botao.click(responder, [pergunta, limiar], saida)
    pergunta.submit(responder, [pergunta, limiar], saida)

if __name__ == "__main__":
    demo.launch(share="--share" in sys.argv)
