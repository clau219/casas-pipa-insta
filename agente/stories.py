# -*- coding: utf-8 -*-
"""Stories avulsos ao longo do dia (manhã, almoço, tarde), além do story que sai com o post das 18h.

    python -m agente.stories gerar            # redator de stories → revisor → arte, em saida/
    python -m agente.stories gerar --exemplo  # sem IA (teste de renderização)
    MIDIA_URL=https://... python -m agente.stories publicar
"""
import json
import os
import shutil
import sys

from .config import HISTORICO, SAIDA, agora, gravar_json, ler_json

TIPOS = {
    "bom-dia": "Bom dia de Pipa: uma foto bonita da casa (piscina, varanda, jardim) com uma frase leve de manhã.",
    "dica-de-pipa": "Uma dica do GUIA DE PIPA ou das dicas dos DADOS (praia, maré, pôr do sol, restaurante, bar), "
                    "de preferência em cartão tipográfico.",
    "detalhe-da-casa": "Um detalhe que encanta numa das casas (cobogó, cozinha, quarto, rede), com foto.",
    "disponibilidade": "Uma casa e um período LIVRES no CALENDÁRIO (pode ter 'a partir de R$ X' exato) + WhatsApp.",
    "pergunta": "Uma pergunta para o seguidor responder por mensagem (praia ou piscina? com quem você viria?). "
                "Não há figurinha de enquete: peça para responder o story.",
    "contagem": "Contagem para uma data que está chegando (Réveillon, férias, Carnaval), com o que ainda está livre.",
}

ESQUEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["tipo", "porque", "midia", "texto"],
    "properties": {
        "tipo": {"type": "string", "enum": list(TIPOS)},
        "porque": {"type": "string", "description": "Uma frase: por que este story agora"},
        "midia": {"type": "string", "description": "Nome exato de um arquivo do catálogo ou \"cartao\""},
        "texto": {"type": "string", "description": "Texto na tela, sem emojis, no máximo UMA ênfase com *asteriscos*: "
                                                   "com foto até 12 palavras; em \"cartao\" de 6 a 18 palavras"},
    },
}

SISTEMA = """Você é o REDATOR DE STORIES da agência que cuida do Instagram das casas de temporada em Pipa (RN). \
O objetivo dos stories é deixar o perfil sempre presente para os seguidores ao longo do dia: leves, variados, \
úteis e bonitos. Cada execução produz UM story. Tipos possíveis:
{tipos}

Regras: siga a estratégia (nunca invente fato, preço ou disponibilidade; fatos de Pipa só do GUIA DE PIPA e das \
dicas dos DADOS; preço e datas só do CALENDÁRIO). Não repita o tipo nem a mídia dos stories que já saíram hoje e \
evite repetir os de ontem. Não temos fotos de Pipa, só das casas: para falar de Pipa use "cartao". Fotos marcadas \
como baixa resolução não servem para story. Escreva em português do Brasil, tom caloroso e direto.

{contexto}
"""

EXEMPLO = {"tipo": "dica-de-pipa", "porque": "exemplo", "midia": "cartao",
           "texto": "Em Pipa, a *maré* manda no roteiro: confira a tábua antes de sair."}


def _turno(h):
    return "manhã" if h < 11 else ("almoço" if h < 14 else "tarde")


def _stories_recentes(historico, dias=2):
    limite = agora().date().toordinal() - dias + 1
    out = []
    for h in historico:
        if h.get("tipo") != "story":
            continue
        try:
            from datetime import date
            d = date.fromisoformat(h["data"][:10])
        except (KeyError, ValueError):
            continue
        if d.toordinal() >= limite:
            out.append(f"- {h['data'][:16].replace('T', ' ')} | {h.get('pilar')} | mídia: {', '.join(h.get('midias', []))} "
                       f"| texto: \"{h.get('gancho')}\"")
    return "\n".join(out) or "(nenhum)"


def planejar_story(historico, extra="", correcoes=None, anterior=None):
    from .estrategista import pauta_de_hoje
    from .ia import contexto_marca, perguntar
    from .planejar import catalogo_midia
    catalogo = catalogo_midia()
    hoje = agora()
    dia = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"][hoje.weekday()]
    pauta = pauta_de_hoje()
    pedido = f"""Agora: {dia}, {hoje.strftime('%d/%m/%Y %H:%M')} (Brasília) — story da {_turno(hoje.hour)}.

=== CATÁLOGO DE MÍDIA ===
{json.dumps(catalogo, ensure_ascii=False)}

=== STORIES DE ONTEM E DE HOJE ===
{_stories_recentes(historico)}

=== POST DE FEED DE HOJE (sai às 18h; o story pode conversar com ele, sem repetir) ===
{json.dumps(pauta, ensure_ascii=False) if pauta else "(sem pauta)"}
{extra}
Planeje o story."""
    if correcoes:
        pedido += f"""

=== SUA VERSÃO ANTERIOR ===
{json.dumps(anterior, ensure_ascii=False)}

=== CORREÇÕES DO REVISOR (atenda TODAS) ===
{correcoes}"""
    sistema = SISTEMA.format(tipos="\n".join(f"- {k}: {v}" for k, v in TIPOS.items()), contexto=contexto_marca())
    st = perguntar(sistema, pedido, ESQUEMA)
    existentes = {c["arquivo"] for c in catalogo}
    if st["midia"] not in existentes:
        st["midia"] = "cartao"
    return st, catalogo


def agencia_story(historico, extra="", rodadas=3):
    from .revisor import revisar
    st, catalogo = planejar_story(historico, extra)
    ata = [f"Redator de stories: {st['tipo']} · \"{st['texto']}\""]
    for rodada in range(1, rodadas + 1):
        plano = {"pilar": f"story: {st['tipo']}", "post": {"formato": "nenhum", "cenas": []},
                 "story": {"midia": st["midia"], "texto": st["texto"]}}
        rev = revisar(plano, catalogo)
        if rev["aprovado"]:
            ata.append(f"Revisor (rodada {rodada}): aprovou" + (" — obs.: " + " | ".join(rev["problemas"]) if rev["problemas"] else ""))
            return st, ata
        ata.append(f"Revisor (rodada {rodada}): REPROVOU — " + " | ".join(rev["problemas"]))
        if rodada == rodadas:
            raise RuntimeError("O revisor barrou o story: " + " | ".join(rev["problemas"]))
        st, _ = planejar_story(historico, extra, "\n".join(f"- {p}" for p in rev["problemas"]), st)
        ata.append(f"Redator reescreveu: \"{st['texto']}\"")


def gerar(exemplo=False, pedido=""):
    from .renderizar import story
    historico = ler_json(HISTORICO, [])
    if exemplo:
        st, ata = dict(EXEMPLO), ["Story de exemplo (sem IA)."]
    else:
        extra = f"Instrução extra do anfitrião: {pedido}\n" if pedido else ""
        st, ata = agencia_story(historico, extra)
    if SAIDA.exists():
        shutil.rmtree(SAIDA)
    SAIDA.mkdir(parents=True)
    nome = "story-" + agora().strftime("%Y%m%d-%H%M")
    st["peca"] = story(st["midia"], st["texto"], SAIDA, nome)
    st["ata"] = ata
    st["gerado_em"] = agora().isoformat()
    gravar_json(SAIDA / "story.json", st)
    (SAIDA / "index.html").write_text("<!doctype html><title>midia</title>", encoding="utf-8")
    (SAIDA / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    print(f"Story: {st['tipo']} · {st['midia']} · \"{st['texto']}\"")


def publicar():
    from .instagram import Instagram
    from .publicar import esperar_no_ar
    base = os.environ["MIDIA_URL"].rstrip("/")
    st = ler_json(SAIDA / "story.json")
    if not st:
        sys.exit("saida/story.json não encontrado — rode 'gerar' antes.")
    url = f"{base}/{st['peca']['arquivo']}"
    esperar_no_ar(url)
    r = Instagram().story(url, video=st["peca"]["video"])
    historico = ler_json(HISTORICO, [])
    historico.append({"data": agora().isoformat(), "tipo": "story", "formato": "story",
                      "pilar": f"story: {st['tipo']}", "gancho": st["texto"],
                      "midias": [st["midia"]], "media_id": r["media_id"]})
    gravar_json(HISTORICO, historico)
    print("Story publicado")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    acao = sys.argv[1] if len(sys.argv) > 1 else "gerar"
    if acao == "publicar":
        publicar()
    else:
        gerar("--exemplo" in sys.argv, os.environ.get("PEDIDO_EXTRA", ""))
