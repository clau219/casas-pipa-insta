# -*- coding: utf-8 -*-
"""Pede ao Claude o plano do post do dia (formato, cenas, textos, legenda)."""
import json
from collections import Counter
from datetime import datetime, timedelta

import anthropic

from .config import ESTRATEGIA, DADOS, MODELO, agora, ler_json

ESQUEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["pilar", "porque", "post", "story"],
    "properties": {
        "pilar": {"type": "string", "description": "Pilar de conteúdo da estratégia"},
        "porque": {"type": "string", "description": "Uma frase: por que este post hoje"},
        "post": {
            "type": "object",
            "additionalProperties": False,
            "required": ["formato", "gancho", "cenas", "legenda", "hashtags"],
            "properties": {
                "formato": {"type": "string", "enum": ["reels", "carrossel", "foto"]},
                "gancho": {"type": "string", "description": "Texto da capa / primeiros 2 segundos, máx. 8 palavras, sem emojis; marque UMA ênfase com *asteriscos*"},
                "cenas": {
                    "type": "array",
                    "description": "reels: 4 a 7 cenas (a 1ª é a capa); carrossel: capa + 2 a 8 slides; foto: 1. A cartela/slide final de reserva é automática.",
                    "items": {
                        "type": "object",
                        "additionalProperties": False,
                        "required": ["midia", "texto", "segundos"],
                        "properties": {
                            "midia": {"type": "string", "description": "Nome exato de um arquivo do catálogo"},
                            "texto": {"type": "string", "description": "Texto na tela (pode ser vazio), máx. 7 palavras, sem emojis; no máximo UMA ênfase com *asteriscos*"},
                            "segundos": {"type": "number", "description": "Duração da cena no Reels (1.5 a 4)"},
                        },
                    },
                },
                "legenda": {"type": "string", "description": "Legenda completa, sem as hashtags"},
                "hashtags": {"type": "array", "items": {"type": "string"}},
            },
        },
        "story": {
            "type": "object",
            "additionalProperties": False,
            "required": ["midia", "texto"],
            "properties": {
                "midia": {"type": "string"},
                "texto": {"type": "string", "description": "Texto na tela, máx. 12 palavras, sem emojis; no máximo UMA ênfase com *asteriscos*"},
            },
        },
    },
}

SISTEMA = """Você é o social media das casas de temporada do anfitrião em Pipa (RN). Todo dia você \
planeja UM post de feed (Reels, carrossel ou foto) e UM story para o Instagram, pensando em alcance \
(conteúdo que as pessoas salvam, enviam e comentam) e em levar gente a reservar pelo WhatsApp.

Siga a estratégia abaixo à risca, principalmente as regras que nunca podem ser quebradas: todo fato \
sobre as casas, políticas e dicas de Pipa precisa estar nos DADOS. Use apenas arquivos que existem no \
CATÁLOGO DE MÍDIA, com o nome exato. Varie: evite repetir pilar, gancho e mídias dos últimos dias, e \
aprenda com as métricas do histórico (o que teve mais alcance, salvamentos e compartilhamentos).
Escreva em português do Brasil.

=== ESTRATÉGIA ===
{estrategia}

=== DADOS DAS CASAS ===
{dados}
"""


def catalogo_midia():
    fotos = ler_json(DADOS / "catalogo_fotos.json", [])
    itens = [{"arquivo": f["arquivo"], "tipo": "foto", "casa": f["casa"], "descricao": f["descricao"]} for f in fotos]
    from .config import VIDEOS
    for v in sorted(VIDEOS.glob("*")):
        if v.suffix.lower() not in (".mp4", ".mov", ".m4v"):
            continue
        desc_arq = v.with_suffix(".txt")
        desc = desc_arq.read_text(encoding="utf-8").strip() if desc_arq.exists() else v.stem.replace("-", " ")
        itens.append({"arquivo": v.name, "tipo": "video", "casa": "", "descricao": desc})
    return itens


def resumo_historico(historico, dias=30):
    limite = (agora() - timedelta(days=dias)).isoformat()
    recentes = [h for h in historico if h.get("data", "") >= limite]
    uso = Counter(m for h in recentes for m in h.get("midias", []))
    linhas = []
    for h in recentes[-30:]:
        met = h.get("metricas") or {}
        met_txt = ", ".join(f"{k}={v}" for k, v in met.items() if v is not None) or "sem métricas ainda"
        linhas.append(f"- {h['data'][:10]} | {h.get('formato')} | {h.get('pilar')} | gancho: \"{h.get('gancho')}\" | {met_txt}")
    return ("\n".join(linhas) or "(nenhum post ainda — este é o primeiro)"), uso


def planejar(historico, extra=""):
    estrategia = ESTRATEGIA.read_text(encoding="utf-8")
    dados = (DADOS / "casas.json").read_text(encoding="utf-8")
    catalogo = catalogo_midia()
    hist_txt, uso = resumo_historico(historico)
    for item in catalogo:
        item["usos_30_dias"] = uso.get(item["arquivo"], 0)

    hoje = agora()
    dia = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"][hoje.weekday()]
    pedido = f"""Hoje é {dia}, {hoje.strftime('%d/%m/%Y')} (horário de Brasília). Pense em quais datas e \
feriados estão chegando (férias, Réveillon, Carnaval, feriados prolongados) e se vale falar deles agora.

=== CATÁLOGO DE MÍDIA (usos_30_dias = quantas vezes já apareceu) ===
{json.dumps(catalogo, ensure_ascii=False)}

=== HISTÓRICO DOS ÚLTIMOS POSTS (com métricas quando já existem) ===
{hist_txt}

{extra}
Planeje o post e o story de hoje."""

    client = anthropic.Anthropic()
    resposta = client.beta.messages.create(
        model=MODELO,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=SISTEMA.format(estrategia=estrategia, dados=dados),
        output_config={"effort": "high", "format": {"type": "json_schema", "schema": ESQUEMA}},
        messages=[{"role": "user", "content": pedido}],
    )
    if resposta.stop_reason == "refusal":
        raise RuntimeError(f"O modelo recusou o pedido: {resposta.stop_details}")
    if resposta.stop_reason == "max_tokens":
        raise RuntimeError("Resposta cortada (max_tokens)")
    texto = next(b.text for b in resposta.content if b.type == "text")
    plano = json.loads(texto)
    return validar(plano, catalogo)


def validar(plano, catalogo):
    """Garante que só arquivos existentes sejam usados."""
    existentes = {c["arquivo"] for c in catalogo}
    fotos = [c["arquivo"] for c in sorted(catalogo, key=lambda c: c.get("usos_30_dias", 0)) if c["tipo"] == "foto"]
    reserva = iter(fotos)
    for cena in plano["post"]["cenas"]:
        if cena["midia"] not in existentes:
            cena["midia"] = next(reserva)
        cena["segundos"] = max(1.5, min(4.0, float(cena.get("segundos") or 2.2)))
    if plano["story"]["midia"] not in existentes:
        plano["story"]["midia"] = next(reserva)
    fmt = plano["post"]["formato"]
    cenas = plano["post"]["cenas"]
    if fmt == "foto":
        plano["post"]["cenas"] = cenas[:1]
    else:
        plano["post"]["cenas"] = cenas[:10]
    if fmt == "carrossel" and len(plano["post"]["cenas"]) < 2:
        plano["post"]["formato"] = "foto"
    if not plano["post"]["cenas"]:
        raise RuntimeError("Plano sem cenas")
    return plano
