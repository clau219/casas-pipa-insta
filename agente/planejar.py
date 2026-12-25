# -*- coding: utf-8 -*-
"""Agente REDATOR: escreve o plano do post do dia (formato, cenas, textos, legenda)."""
import json
from collections import Counter
from datetime import datetime, timedelta

from .config import DADOS, agora, ler_json

DURACAO_MAX = 15.0  # segundos (estratégia: Reels de 7 a 15 s)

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
                "formato": {"type": "string", "enum": ["reels"], "description": "Sempre reels (modelo escolhido pelo anfitrião)"},
                "gancho": {"type": "string", "description": "A ÚNICA frase que aparece no Reels: vai na capa/1ª cena. 3 a 7 palavras, diz o tema com algo concreto que se vê nas imagens (ex.: \"O jantar é do lado da *piscina*\"), no máximo uma ênfase com *asteriscos*, sem emojis, sem caixa alta"},
                "cenas": {
                    "type": "array",
                    "description": "5 a 8 cenas de UM TEMA SÓ, sem texto (a 1ª é a capa, com o gancho): todas da MESMA casa, ou todas paisagens de Pipa (banco). Nunca misture casa com banco nem duas casas.",
                    "items": {
                        "type": "object",
                        "additionalProperties": False,
                        "required": ["midia", "texto", "segundos"],
                        "properties": {
                            "midia": {"type": "string", "description": "Nome exato de uma foto ou vídeo do catálogo (\"cartao\" é proibido no feed)"},
                            "texto": {"type": "string", "description": "Sempre vazio: só o gancho aparece, na capa"},
                            "segundos": {"type": "number", "description": "Duração da cena no Reels (1.5 a 4)"},
                        },
                    },
                },
                "legenda": {"type": "string", "description": "Legenda completa, sem as hashtags: aqui vão o contexto, a dica e o convite (WhatsApp)"},
                "hashtags": {"type": "array", "items": {"type": "string"}},
            },
        },
        "story": {
            "type": "object",
            "additionalProperties": False,
            "required": ["midia", "texto"],
            "properties": {
                "midia": {"type": "string"},
                "texto": {"type": "string", "description": "Ignorado: o story que sai com o post é automático (a 1ª imagem do post + aviso de post novo). Preencha com a 1ª mídia e texto vazio."},
            },
        },
    },
}

SISTEMA = """Você é o REDATOR da agência que cuida do Instagram das casas de temporada do anfitrião em Pipa (RN). Todo dia você escreve UM post de feed (sempre Reels) e UM story: escolhe as mídias, o gancho (a frase da capa), a legenda e as hashtags, pensando em alcance (conteúdo que as pessoas salvam, enviam e comentam) e em levar gente a reservar pelo WhatsApp.

FEED = REELS DE UM TEMA COM UMA FRASE NA CAPA (modelo escolhido pelo anfitrião, 07/12/2026; o modelo anterior, que misturava fotos das casas com paisagens de banco, ficou desconexo e não comunicava nada). Todo post do feed é um Reels que conta UMA história só: ou o dia numa casa (todas as cenas da MESMA casa, em ordem lógica: fachada/piscina → deck → área externa → sala → cozinha → quarto, ou da manhã ao fim de tarde), ou um tema de Pipa só com paisagens de banco (ex.: pôr do sol em Pipa, falésias, praias). NUNCA misture casa com banco nem duas casas no mesmo Reels. O GANCHO é a única frase do vídeo: aparece na capa e diz o tema com algo CONCRETO que se vê nas imagens, que só vale para este post (bom: "O jantar é do lado da *piscina*", "Três suítes, um banheiro para *cada*"; fraco, evite: "Um dia na Casa Frida", "Pipa vista do alto", que servem para qualquer post). As outras cenas não têm texto (texto das cenas sempre vazio) e não há cartão tipográfico. Abra com a imagem mais forte do tema, não repita foto, prefira verticais e vídeos. O contexto (o que é cada lugar, dica, convite para o WhatsApp) vai na LEGENDA, curta e calorosa, e combina com as imagens. Imagem de banco é paisagem de Pipa, NÃO é das casas: num Reels de Pipa, a legenda fala de Pipa e pode convidar para se hospedar nas casas, sem dar a entender que a paisagem é a casa.
Siga a estratégia à risca, principalmente as regras que nunca podem ser quebradas: todo fato sobre as casas, políticas e dicas de Pipa precisa estar nos DADOS (casas e GUIA DE PIPA). Use apenas arquivos que existem no CATÁLOGO DE MÍDIA, com o nome exato. Se houver PAUTA DO DIA (do estrategista), siga o formato, a casa e o tema dela, e melhore o gancho se puder. Varie: evite repetir gancho e mídias dos últimos dias.
Escreva em português do Brasil.

{contexto}
"""


def catalogo_midia():
    fotos = ler_json(DADOS / "catalogo_fotos.json", [])
    from PIL import Image
    from .config import FOTOS, VIDEOS
    itens = []
    for f in fotos:
        if f.get("usar") is False:  # o anfitrião tirou esta foto (python -m agente.fotos)
            continue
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
                  "descricao": "SÓ PARA STORY (proibido no feed). Cartão tipográfico da marca (papel areia, cobogó, "
                               "texto grande em Fraunces), SEM foto. Use para dicas e informações de Pipa, listas, marés, perguntas ao seguidor, contagem "
                               "para datas. O texto da cena vira o título do cartão (6 a 18 palavras). Pode ser a capa."})
    return itens


def catalogo_texto(catalogo):
    """O catálogo em linhas curtas, agrupado por tema (cada grupo é um tema de Reels possível). Vai em cache."""
    grupos = {}
    for c in catalogo:
        if c["tipo"] != "cartao":
            grupos.setdefault(c.get("casa") or "pipa", []).append(c)
    linhas = ["=== CATÁLOGO DE MÍDIA ===",
              "Cada linha: arquivo | tipo e formato | usos nos últimos 30 dias | descrição. O crédito de imagem de "
              "banco ou de criador entra sozinho na tela e na legenda."]
    for casa, itens in grupos.items():
        linhas.append(f"\n[{casa}]" + (" banco de imagens e criadores: paisagem de Pipa, NÃO é das casas" if casa == "pipa" else ""))
        for c in itens:
            formato = f"{c['tipo']} {c.get('formato', '')}".strip()
            linhas.append(f"{c['arquivo']} | {formato} | {c.get('usos_30_dias', 0)} | {c['descricao']}")
    linhas += [f"\n[{c['arquivo']}] {c['descricao']}" for c in catalogo if c["tipo"] == "cartao"]
    return "\n".join(linhas)


def com_usos(catalogo, historico):
    """Anota em cada item quantas vezes ele já apareceu nos últimos 30 dias."""
    uso = resumo_historico(historico)[1]
    for item in catalogo:
        item["usos_30_dias"] = uso.get(item["arquivo"], 0)
    return catalogo


def conferir(plano):
    """Conferência sem IA (custo zero) do que o código sabe checar. Acerta a duração sozinho e devolve os problemas
    que só o redator resolve, para não pagar o revisor por um plano que ele barraria de qualquer jeito."""
    post, problemas = plano["post"], []
    total = sum(c["segundos"] for c in post["cenas"])
    if total > DURACAO_MAX:
        for c in post["cenas"]:
            c["segundos"] = round(max(1.5, c["segundos"] * DURACAO_MAX / total), 2)
    palavras = len(post["gancho"].replace("*", "").split())
    if not 3 <= palavras <= 7:
        problemas.append(f"Gancho com {palavras} palavras: precisa ter de 3 a 7.")
    if post["gancho"].count("*") not in (0, 2):
        problemas.append("Gancho: no máximo UMA ênfase, entre dois asteriscos.")
    if len(post["legenda"].strip()) < 80:
        problemas.append("Legenda vazia ou curta demais: escreva o contexto, a dica e o convite para o WhatsApp.")
    if len(post["cenas"]) < 4:
        problemas.append(f"Só {len(post['cenas'])} cenas do mesmo tema: use de 5 a 8, todas do mesmo grupo do catálogo.")
    return problemas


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
    catalogo = com_usos(catalogo_midia(), historico)
    hist_txt, _ = resumo_historico(historico)

    hoje = agora()
    dia = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"][hoje.weekday()]
    if pauta:
        pauta_txt = "=== PAUTA DO DIA (do estrategista) ===\n" + json.dumps(pauta, ensure_ascii=False)
    else:
        pauta_txt = "(sem pauta do estrategista para hoje: decida você, seguindo a estratégia)"
    pedido = f"""Hoje é {dia}, {hoje.strftime('%d/%m/%Y')} (horário de Brasília). Pense em quais datas e feriados estão chegando (férias, Réveillon, Carnaval, feriados prolongados) e se vale falar deles agora.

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
                      quem="redator", fixo=catalogo_texto(catalogo))  # o post do feed é a peça principal: Opus
    return validar(plano, catalogo)


def validar(plano, catalogo):
    """Garante que só arquivos existentes sejam usados."""
    existentes = {c["arquivo"] for c in catalogo}
    fotos = [c["arquivo"] for c in sorted(catalogo, key=lambda c: c.get("usos_30_dias", 0)) if c["tipo"] == "foto"]
    reserva = iter([f for f in fotos if f not in {c["midia"] for c in plano["post"]["cenas"]}])
    plano["post"]["cenas"] = [c for c in plano["post"]["cenas"] if c["midia"] != "cartao"]  # feed sem cartão
    plano["post"]["formato"] = "reels"  # modelo escolhido: Reels de um tema com frase na capa
    for cena in plano["post"]["cenas"]:
        cena["texto"] = ""  # feed sem texto na imagem
        if cena["midia"] not in existentes:
            cena["midia"] = next(reserva)
        cena["segundos"] = max(1.5, min(4.0, float(cena.get("segundos") or 2.2)))
    # Um tema só: fica o grupo da 1ª cena (a mesma casa, ou só banco de Pipa); o resto sai.
    grupo = {c["arquivo"]: (c.get("casa") or "pipa") for c in catalogo}
    cenas = plano["post"]["cenas"]
    if cenas:
        tema = grupo.get(cenas[0]["midia"], "pipa")
        plano["post"]["cenas"] = [c for c in cenas if grupo.get(c["midia"], "pipa") == tema]
    # O story que sai junto com o post é só um aviso, sem fatos: a 1ª imagem do post + "post novo".
    # (Dicas e datas vão nos stories do dia; um story com fato errado barrava o post inteiro.)
    plano["story"] = {"midia": plano["post"]["cenas"][0]["midia"] if plano["post"]["cenas"] else next(reserva),
                      "texto": "Post novo no *feed*: vem ver"}
    from . import campanha
    if campanha.ativa():
        plano["story"]["texto"], plano["campanha"] = campanha.story_do_post(), campanha.marca()
        plano["story"]["midia"] = "terracota-varanda-gourmet.jpg"  # fala da casa: nunca sobre paisagem de banco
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
