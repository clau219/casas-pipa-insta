# -*- coding: utf-8 -*-
"""Etapa 1: atualiza métricas, pede o plano ao Claude e renderiza os arquivos em saida/.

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
        "gancho": "Uma casa com piscina a uma trilha do Madeiro",
        "cenas": [
            {"midia": "terracota-piscina.jpg", "texto": "", "segundos": 2.2},
            {"midia": "terracota-varanda-gourmet.jpg", "texto": "Varanda gourmet com mesa para 8", "segundos": 2.2},
            {"midia": "terracota-sala-cozinha.jpg", "texto": "Sala e cozinha abertas para o jardim", "segundos": 2.2},
            {"midia": "terracota-quarto-casal.jpg", "texto": "3 suítes com ar-condicionado", "segundos": 2.2},
            {"midia": "terracota-jardim.jpg", "texto": "Casa Terracota · até 7 pessoas", "segundos": 2.6},
        ],
        "legenda": "Teste de legenda.",
        "hashtags": ["#pipa", "#praiadapipa"],
    },
    "story": {"midia": "frida-piscina.jpg", "texto": "Bom dia de Pipa ☀️"},
}


def atualizar_metricas(historico):
    if not os.environ.get("IG_ACCESS_TOKEN"):
        return
    from .instagram import Instagram
    ig = Instagram()
    for h in historico[-20:]:
        if h.get("media_id"):
            try:
                h["metricas"] = ig.metricas(h["media_id"])
            except Exception as e:  # métricas nunca podem travar o post do dia
                print(f"aviso: métricas de {h['media_id']}: {e}", file=sys.stderr)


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
    else:
        from .planejar import planejar
        extra = f"Instrução extra do anfitrião para hoje: {a.pedido}\n" if a.pedido else ""
        plano = planejar(historico, extra)

    if SAIDA.exists():
        shutil.rmtree(SAIDA)
    pecas = renderizar(plano, SAIDA)
    plano["pecas"] = pecas
    plano["gerado_em"] = agora().isoformat()
    gravar_json(SAIDA / "plano.json", plano)
    (SAIDA / "index.html").write_text("<!doctype html><title>midia</title>", encoding="utf-8")
    (SAIDA / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    print(f"Plano: {plano['post']['formato']} · {plano['pilar']} · \"{plano['post']['gancho']}\"")
    print(f"Arquivos em {SAIDA}")


if __name__ == "__main__":
    main()
