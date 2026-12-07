# -*- coding: utf-8 -*-
"""Agente DIRETOR DE ARTE: olha as peças já renderizadas (como imagens) e aprova ou pede ajustes."""
import json
from pathlib import Path

from . import renderizar as R
from .ia import imagem, perguntar

ESQUEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["aprovado", "nota", "problemas"],
    "properties": {
        "aprovado": {"type": "boolean"},
        "nota": {"type": "integer", "description": "Qualidade visual geral de 1 a 10"},
        "problemas": {
            "type": "array",
            "description": "Cada problema: qual peça/cena, o que está ruim e a correção concreta "
                           "(ex.: 'cena 3: trocar a foto por azul-varanda.jpg', 'gancho longo demais: encurtar')",
            "items": {"type": "string"},
        },
    },
}

SISTEMA = """Você é o DIRETOR DE ARTE da agência que cuida do Instagram "Casas em Pipa". O layout é \
automático (identidade "modernismo tropical": papel areia, cobogó, Fraunces, uma cor por casa); você \
não muda o design, você julga se ESTE post ficou bonito e eficaz, olhando as imagens reais das peças.

O FEED É UM REELS DE UM TEMA (decisão do anfitrião): fotos de UMA casa, ou só paisagens de Pipa, em sequência, com UMA frase (o gancho) só na capa/1ª cena, no painel areia do topo; as outras cenas não têm texto.
Reprove (aprovado=false) se houver algo que um bom diretor de arte não deixaria sair:
- no Reels: foto escura, borrada, torta, sem graça, de baixa resolução, mal recortada (assunto cortado) ou repetida; cenas que não parecem do mesmo tema; capa que não é a imagem mais forte do tema; frase da capa ilegível, cortada ou que não combina com a foto; sequência sem ritmo ou sem lógica;
- no story: texto ilegível (branco sobre área clara, cortado, encostando na borda, quebra feia de linha) ou foto que não mostra o que o texto diz.
Detalhes de gosto não reprovam: aprove e, se quiser, liste sugestões.
Para trocar foto, cite o nome exato de um arquivo do CATÁLOGO, de preferência vertical e sem a marca de \
baixa resolução. Seja curto e concreto.

Contexto fixo: @casafridapipa é o perfil único das 3 casas (Terracota, Frida e Azul) e aparece em todas as \
peças, isso está certo. Se você já pediu ajustes numa rodada anterior, seja coerente com o que pediu: não \
peça de volta uma foto que você mesmo mandou trocar."""


def _quadros_reels(plano, pasta):
    """Extrai um quadro do meio de cada cena do Reels."""
    video = pasta / "reels.mp4"
    quadros, t = [], 0.0
    for i, c in enumerate(plano["post"]["cenas"]):
        seg = float(c["segundos"])
        destino = pasta / f"_quadro{i + 1:02d}.jpg"
        R.rodar(["-ss", f"{t + seg * 0.6:.2f}", "-i", video, "-frames:v", "1", "-q:v", "3", destino])
        quadros.append((f"cena {i + 1} ({c['midia']})", destino))
        t += seg - R.TRANSICAO
    return quadros


def avaliar(plano, pasta, catalogo, pedidos_anteriores=None):
    pasta = Path(pasta)
    pecas = plano["pecas"]
    fmt = pecas["post"]["formato"]
    if fmt == "reels":
        imagens = [("capa do Reels (aparece na grade do perfil, recortada em 3:4)", pasta / pecas["post"]["capa"])]
        imagens += _quadros_reels(plano, pasta)
    else:
        imagens = [(f"slide {i + 1}", pasta / n) for i, n in enumerate(pecas["post"]["arquivos"])]
    st = pecas["story"]
    if not st["video"]:
        imagens.append(("story", pasta / st["arquivo"]))

    conteudo = []
    for rotulo, arq in imagens:
        if Path(arq).exists():
            conteudo += [{"type": "text", "text": f"[{rotulo}]"}, imagem(arq)]
    cat = [{k: c.get(k) for k in ("arquivo", "casa", "descricao", "formato")} for c in catalogo]
    antes = ("\nO QUE VOCÊ JÁ PEDIU NA RODADA ANTERIOR:\n" + "\n".join(f"- {p}" for p in pedidos_anteriores) + "\n"
             if pedidos_anteriores else "")
    conteudo.append({"type": "text", "text": f"""{antes}Formato: {fmt}. Gancho: {plano['post']['gancho']}
Cenas planejadas: {json.dumps(plano['post']['cenas'], ensure_ascii=False)}
Story: {json.dumps(plano['story'], ensure_ascii=False)}

CATÁLOGO DE MÍDIA disponível para trocas:
{json.dumps(cat, ensure_ascii=False)}

Avalie as peças acima."""})
    try:
        return perguntar(SISTEMA, conteudo, ESQUEMA, esforco="medium", quem="diretor de arte")
    finally:
        for q in pasta.glob("_quadro*.jpg"):
            q.unlink()
