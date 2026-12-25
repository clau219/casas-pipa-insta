# -*- coding: utf-8 -*-
"""Agente DIRETOR DE ARTE: olha as peças já renderizadas (como imagens) e aprova ou pede ajustes."""
import json
from pathlib import Path

from . import renderizar as R
from .ia import imagem, perguntar

ESQUEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["aprovado", "nota", "problemas", "trocas", "problema_no_texto"],
    "properties": {
        "aprovado": {"type": "boolean"},
        "nota": {"type": "integer", "description": "Qualidade visual geral de 1 a 10"},
        "problemas": {
            "type": "array",
            "description": "Cada problema: qual peça/cena, o que está ruim e a correção concreta "
                           "(ex.: 'cena 3: trocar a foto por azul-varanda.jpg', 'gancho longo demais: encurtar')",
            "items": {"type": "string"},
        },
        "trocas": {
            "type": "array",
            "description": "Trocas de foto que resolvem os problemas (aplicadas direto, sem passar pelo redator). "
                           "Vazio se nenhuma cena precisa de outra foto.",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["cena", "midia"],
                "properties": {
                    "cena": {"type": "integer", "description": "Número da cena (a capa é a cena 1)"},
                    "midia": {"type": "string", "description": "Nome exato de um arquivo do CATÁLOGO que ainda não está no Reels"},
                },
            },
        },
        "problema_no_texto": {"type": "boolean", "description": "true só se a frase da capa ou o texto precisa ser reescrito"},
    },
}

SISTEMA = """Você é o DIRETOR DE ARTE da agência que cuida do Instagram "Casas em Pipa". O layout é \
automático (identidade "modernismo tropical": papel areia, cobogó, Fraunces, uma cor por casa); você \
não muda o design, você julga se ESTE post ficou bonito e eficaz, olhando as imagens reais das peças.

O FEED É UM REELS DE UM TEMA (decisão do anfitrião): fotos de UMA casa, ou só paisagens de Pipa, em sequência, com UMA frase (o gancho) só na capa/1ª cena, em letras claras sobre a parte de baixo da foto; as outras cenas não têm texto. Foto horizontal também enche a tela (a câmera desliza): confira se o assunto não ficou cortado.
Reprove (aprovado=false) se houver algo que um bom diretor de arte não deixaria sair:
- no Reels: foto escura, borrada, torta, sem graça, de baixa resolução, mal recortada (assunto cortado) ou repetida; cenas que não parecem do mesmo tema; capa que não é a imagem mais forte do tema; frase da capa ilegível, cortada ou que não combina com a foto; sequência sem ritmo ou sem lógica;
- no story: texto ilegível (branco sobre área clara, cortado, encostando na borda, quebra feia de linha) ou foto que não mostra o que o texto diz.
Detalhes de gosto não reprovam: aprove e, se quiser, liste sugestões.
Para trocar foto, cite o nome exato de um arquivo do CATÁLOGO, de preferência vertical e sem a marca de \
baixa resolução, e preencha "trocas". Seja curto e concreto.
A cena 1 é igual à capa de propósito, o story repete a 1ª foto do post de propósito e o crédito das imagens de \
banco é obrigatório: nada disso é problema.

Contexto fixo: @casafridapipa é o perfil único das 3 casas (Terracota, Frida e Azul) e aparece em todas as \
peças, isso está certo. Se você já pediu ajustes numa rodada anterior, seja coerente com o que pediu: não \
peça de volta uma foto que você mesmo mandou trocar."""


def _grupo(item):
    return item.get("casa") or "pipa"


def do_tema(plano, catalogo):
    """Mídias que podem entrar neste Reels: as do mesmo grupo da 1ª cena (a mesma casa, ou só Pipa)."""
    primeira = plano["post"]["cenas"][0]["midia"]
    tema = next((_grupo(c) for c in catalogo if c["arquivo"] == primeira), "pipa")
    return [c for c in catalogo if c["tipo"] != "cartao" and _grupo(c) == tema]


def aplicar_trocas(plano, trocas, catalogo):
    """Troca as fotos pedidas (só do mesmo tema, sem repetir). Devolve a lista do que mudou."""
    cenas = plano["post"]["cenas"]
    validas = {c["arquivo"] for c in do_tema(plano, catalogo)}
    feitas = []
    for t in trocas:
        n, nova = t["cena"], t["midia"]
        if 1 <= n <= len(cenas) and nova in validas and nova not in {c["midia"] for c in cenas}:
            feitas.append(f"cena {n}: {cenas[n - 1]['midia']} → {nova}")
            cenas[n - 1]["midia"] = nova
    return feitas


def _quadros_reels(plano, pasta):
    """Extrai um quadro de cada cena do Reels, no instante em que ela está inteira na tela."""
    video = pasta / "reels.mp4"
    cenas, quadros = plano["post"]["cenas"], []
    for i, (c, t) in enumerate(zip(cenas, R.instantes(cenas))):
        destino = pasta / f"_quadro{i + 1:02d}.jpg"
        R.rodar(["-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-q:v", "3", destino])
        quadros.append((f"cena {i + 1} ({c['midia']})", destino))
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
    cat = [{k: c.get(k) for k in ("arquivo", "descricao", "formato")} for c in do_tema(plano, catalogo)]
    antes = ("\nO QUE VOCÊ JÁ PEDIU NA RODADA ANTERIOR:\n" + "\n".join(f"- {p}" for p in pedidos_anteriores) + "\n"
             if pedidos_anteriores else "")
    conteudo.append({"type": "text", "text": f"""{antes}Formato: {fmt}. Gancho: {plano['post']['gancho']}
Cenas planejadas: {json.dumps(plano['post']['cenas'], ensure_ascii=False)}
Story: {json.dumps(plano['story'], ensure_ascii=False)}

CATÁLOGO DE MÍDIA do mesmo tema, disponível para trocas:
{json.dumps(cat, ensure_ascii=False)}

Avalie as peças acima."""})
    try:
        return perguntar(SISTEMA, conteudo, ESQUEMA, esforco="medium", quem="diretor de arte")
    finally:
        for q in pasta.glob("_quadro*.jpg"):
            q.unlink()
