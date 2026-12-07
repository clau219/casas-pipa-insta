# -*- coding: utf-8 -*-
"""Agente REDATOR: escreve o plano do post do dia (formato, cenas, textos, legenda)."""
import json
from collections import Counter
from datetime import datetime, timedelta

from .config import DADOS, agora, ler_json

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
                            "midia": {"type": "string", "description": "Nome exato de um arquivo do catálogo, ou \"cartao\" para um cartão tipográfico sem foto"},
                            "texto": {"type": "string", "description": "Texto na tela (pode ser vazio), máx. 7 palavras (em cena \"cartao\": 6 a 18 palavras, nunca vazio), sem emojis; no máximo UMA ênfase com *asteriscos*"},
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

SISTEMA = """Você é o REDATOR da agência que cuida do Instagram das casas de temporada do anfitrião em Pipa (RN). Todo dia você escreve UM post de feed (Reels, carrossel ou foto) e UM story: escolhe as mídias, o gancho, os textos de tela, a legenda e as hashtags, pensando em alcance (conteúdo que as pessoas salvam, enviam e comentam) e em levar gente a reservar pelo WhatsApp.

Siga a estratégia à risca, principalmente as regras que nunca podem ser quebradas: todo fato sobre as casas, políticas e dicas de Pipa precisa estar nos DADOS (casas e GUIA DE PIPA). Não temos fotos de Pipa (só das casas): para falar de Pipa use o CARTÃO tipográfico (midia "cartao") ou combine a dica com uma foto da casa que faça sentido (ex.: pôr do sol → varanda). Use apenas arquivos que existem no CATÁLOGO DE MÍDIA, com o nome exato. Se houver PAUTA DO DIA (do estrategista), siga o formato, a casa e o tema dela, e melhore o gancho se puder. Varie: evite repetir gancho e mídias dos últimos dias.
Escreva em português do Brasil.

{contexto}
"""


def catalogo_midia():
    fotos = ler_json(DADOS / "catalogo_fotos.json", [])
    from PIL import Image
    from .config import FOTOS, VIDEOS
    itens = []
    for f in fotos:
        item = {"arquivo": f["arquivo"], "tipo": "foto", "casa": f["casa"], "descricao": f["descricao"]}
        try:
            w, h = Image.open(FOTOS / f["arquivo"]).size
            orient = "vertical" if h > w * 1.1 else ("horizontal" if w > h * 1.1 else "quadrada")
            item["formato"] = f"{orient} {w}x{h}" + (" (baixa resolução: evite em story e capa de Reels)" if max(w, h) < 1000 else "")
        except OSError:
            pass
        itens.append(item)
    for v in sorted(VIDEOS.glob("*")):
        if v.suffix.lower() not in (".mp4", ".mov", ".m4v"):
            continue
        desc_arq = v.with_suffix(".txt")
        desc = desc_arq.read_text(encoding="utf-8").strip() if desc_arq.exists() else v.stem.replace("-", " ")
        itens.append({"arquivo": v.name, "tipo": "video", "casa": "", "descricao": desc})
    from .terceiros import autorizados
    for nome, t in sorted(autorizados().items()):
        itens.append({"arquivo": nome, "tipo": "video" if nome.lower().endswith((".mp4", ".mov", ".m4v")) else "foto",
                      "casa": "", "descricao": t.get("descricao", ""), "credito": t["autor"],
                      "origem": ("banco de imagens livre: paisagem de Pipa, NÃO é das casas" if t.get("fonte")
                                 else "criador parceiro (autorizado)") + "; o crédito entra sozinho na tela e na legenda"})
    itens.append({"arquivo": "cartao", "tipo": "cartao", "casa": "",
                  "descricao": "Cartão tipográfico da marca (papel areia, cobogó, texto grande em Fraunces), SEM foto. "
                               "Use para dicas e informações de Pipa, listas, marés, perguntas ao seguidor, contagem "
                               "para datas. O texto da cena vira o título do cartão (6 a 18 palavras). Pode ser a capa."})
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


def planejar(historico, extra="", pauta=None, correcoes=None, anterior=None):
    """Redator: escreve o plano do dia. Com `correcoes`, reescreve `anterior` atendendo à equipe."""
    from .config import MODELO
    from .ia import contexto_marca, perguntar
    catalogo = catalogo_midia()
    hist_txt, uso = resumo_historico(historico)
    for item in catalogo:
        item["usos_30_dias"] = uso.get(item["arquivo"], 0)

    hoje = agora()
    dia = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"][hoje.weekday()]
    if pauta:
        pauta_txt = "=== PAUTA DO DIA (do estrategista) ===\n" + json.dumps(pauta, ensure_ascii=False)
    else:
        pauta_txt = "(sem pauta do estrategista para hoje: decida você, seguindo a estratégia)"
    pedido = f"""Hoje é {dia}, {hoje.strftime('%d/%m/%Y')} (horário de Brasília). Pense em quais datas e feriados estão chegando (férias, Réveillon, Carnaval, feriados prolongados) e se vale falar deles agora.

=== CATÁLOGO DE MÍDIA (usos_30_dias = quantas vezes já apareceu) ===
{json.dumps(catalogo, ensure_ascii=False)}

=== HISTÓRICO DOS ÚLTIMOS POSTS (com métricas quando já existem) ===
{hist_txt}

{pauta_txt}
{extra}
Planeje o post e o story de hoje."""
    if correcoes:
        pedido += f"""

=== SUA VERSÃO ANTERIOR ===
{json.dumps(anterior, ensure_ascii=False)}

=== CORREÇÕES PEDIDAS PELA EQUIPE (atenda TODAS) ===
{correcoes}

Reescreva o plano completo corrigindo esses pontos e mantendo o que estava bom."""

    plano = perguntar(SISTEMA.format(contexto=contexto_marca()), pedido, ESQUEMA, esforco="high", modelo=MODELO,
                      quem="redator")  # o post do feed é a peça principal: Opus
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
