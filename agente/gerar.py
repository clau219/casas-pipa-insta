# -*- coding: utf-8 -*-
"""Etapa 1 (o dia da agência): métricas → redator → revisor → arte → diretor de arte, tudo em saida/.

    python -m agente.gerar                 # completo (precisa de ANTHROPIC_API_KEY)
    python -m agente.gerar --exemplo       # sem IA, usa um plano de exemplo (teste de renderização)
    python -m agente.gerar --pedido "..."  # instrução extra só para hoje
"""
import argparse
import os
import shutil
import sys

from .config import HISTORICO, SAIDA, agora, gravar_json, ler_json
from .renderizar import renderizar

EXEMPLO = {
    "pilar": "Tour de uma casa",
    "porque": "Plano de exemplo para testar a renderização.",
    "post": {
        "formato": "reels",
        "gancho": "Uma casa com piscina a uma trilha do *Madeiro*",
        "cenas": [
            {"midia": "terracota-piscina.jpg", "texto": "", "segundos": 2.2},
            {"midia": "terracota-varanda-gourmet.jpg", "texto": "Varanda gourmet ao lado da *piscina*", "segundos": 2.2},
            {"midia": "terracota-sala-cozinha.jpg", "texto": "Sala aberta para o *jardim*", "segundos": 2.2},
            {"midia": "terracota-quarto-casal.jpg", "texto": "Quartos com *ar-condicionado*", "segundos": 2.2},
            {"midia": "terracota-jardim.jpg", "texto": "Até *7 pessoas*", "segundos": 2.6},
        ],
        "legenda": "Teste de legenda.",
        "hashtags": ["#pipa", "#praiadapipa"],
    },
    "story": {"midia": "frida-piscina.jpg", "texto": "Bom dia de *Pipa*"},
}


def atualizar_metricas(historico):
    if not os.environ.get("IG_ACCESS_TOKEN"):
        return
    from .instagram import Instagram
    ig = Instagram()
    for h in historico[-20:]:
        if h.get("media_id") and not h.get("excluido"):
            try:
                h["metricas"] = ig.metricas(h["media_id"])
            except Exception as e:  # métricas nunca podem travar o post do dia
                print(f"aviso: métricas de {h['media_id']}: {e}", file=sys.stderr)


def _renderizar(plano):
    if SAIDA.exists():
        shutil.rmtree(SAIDA)
    plano["pecas"] = renderizar(plano, SAIDA)


def agencia(historico, extra="", rodadas=3):
    """O dia da agência: redator escreve → revisor confere → arte é produzida → diretor de arte aprova.
    Reprovou? O redator reescreve com as correções. O revisor tem poder de veto; o diretor de arte não
    trava o post na última rodada (só registra o aviso)."""
    from .diretor_arte import avaliar
    from .estrategista import pauta_de_hoje
    from .planejar import catalogo_midia, planejar
    from .revisor import revisar

    catalogo = catalogo_midia()
    pauta = pauta_de_hoje()
    pedidos_arte = []
    ata = [f"Estrategista: {'pauta do dia — ' + pauta['tema'] if pauta else 'sem pauta para hoje; redator decidiu'}"]
    plano = planejar(historico, extra, pauta)
    ata.append(f"Redator: {plano['post']['formato']} · \"{plano['post']['gancho']}\"")
    for rodada in range(1, rodadas + 1):
        ultima = rodada == rodadas
        rev = revisar(plano, catalogo)
        if not rev["aprovado"]:
            ata.append(f"Revisor (rodada {rodada}): REPROVOU — " + " | ".join(rev["problemas"]))
            if ultima:
                raise RuntimeError("O revisor barrou a publicação: " + " | ".join(rev["problemas"]))
            plano = planejar(historico, extra, pauta, correcoes="\n".join(f"- {p}" for p in rev["problemas"]), anterior=plano)
            ata.append(f"Redator reescreveu: \"{plano['post']['gancho']}\"")
            continue
        ata.append(f"Revisor (rodada {rodada}): aprovou" + (" — obs.: " + " | ".join(rev["problemas"]) if rev["problemas"] else ""))

        _renderizar(plano)
        arte = avaliar(plano, SAIDA, catalogo, pedidos_arte)
        if arte["aprovado"] or ultima:
            situacao = "aprovou" if arte["aprovado"] else "NÃO aprovou, mas é a última rodada: segue com aviso"
            ata.append(f"Diretor de arte (rodada {rodada}): {situacao}, nota {arte['nota']}/10"
                       + (" — " + " | ".join(arte["problemas"]) if arte["problemas"] else ""))
            return plano, ata
        pedidos_arte = arte["problemas"]
        ata.append(f"Diretor de arte (rodada {rodada}): pediu ajustes, nota {arte['nota']}/10 — " + " | ".join(arte["problemas"]))
        plano = planejar(historico, extra, pauta, correcoes="\n".join(f"- {p}" for p in arte["problemas"]), anterior=plano)
        ata.append(f"Redator reescreveu: \"{plano['post']['gancho']}\"")
    raise RuntimeError("A agência não chegou a um post aprovado")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exemplo", action="store_true")
    ap.add_argument("--pedido", default=os.environ.get("PEDIDO_EXTRA", ""))
    a = ap.parse_args()

    historico = ler_json(HISTORICO, [])
    atualizar_metricas(historico)
    gravar_json(HISTORICO, historico)

    if a.exemplo:
        plano = EXEMPLO
        _renderizar(plano)
        ata = ["Plano de exemplo (sem a equipe de IA)."]
    else:
        extra = f"Instrução extra do anfitrião para hoje: {a.pedido}\n" if a.pedido else ""
        plano, ata = agencia(historico, extra)

    plano["ata"] = ata
    plano["gerado_em"] = agora().isoformat()
    gravar_json(SAIDA / "plano.json", plano)
    (SAIDA / "index.html").write_text("<!doctype html><title>midia</title>", encoding="utf-8")
    (SAIDA / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    print(f"Plano: {plano['post']['formato']} · {plano['pilar']} · \"{plano['post']['gancho']}\"")
    print(f"Arquivos em {SAIDA}")


if __name__ == "__main__":
    main()
