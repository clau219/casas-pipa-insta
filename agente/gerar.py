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

from .config import DADOS, HISTORICO, RAIZ, SAIDA, agora, gravar_json, ler_json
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


POST_HOJE = DADOS / "post-hoje.json"
PREVIAS = RAIZ / "relatorios" / "previas"


def _previas_post(plano, pasta):
    """Imagens leves do post (capa/quadros do Reels ou slides) para a programação do dia."""
    from PIL import Image
    from . import renderizar as R
    destino = PREVIAS / agora().date().isoformat()
    destino.mkdir(parents=True, exist_ok=True)
    for velho in destino.glob("post-*.jpg"):
        velho.unlink()
    pecas, fontes = plano["pecas"], []
    if pecas["post"]["formato"] == "reels":
        fontes.append(pasta / pecas["post"]["capa"])
        t = 0.0
        for i, c in enumerate(plano["post"]["cenas"]):
            seg = float(c["segundos"])
            if i:
                q = pasta / f"_previa{i:02d}.jpg"
                R.rodar(["-ss", f"{t + seg * 0.6:.2f}", "-i", pasta / "reels.mp4", "-frames:v", "1", "-q:v", "3", q])
                fontes.append(q)
            t += seg - R.TRANSICAO
    else:
        fontes += [pasta / n for n in pecas["post"]["arquivos"]]
    fontes = fontes[:10]
    st = pecas["story"]
    if st["video"]:
        q = pasta / "_previa_story.jpg"
        R.rodar(["-ss", "2", "-i", pasta / st["arquivo"], "-frames:v", "1", "-q:v", "3", q])
        fontes.append(q)
    else:
        fontes.append(pasta / st["arquivo"])
    saida = []
    for i, f in enumerate(fontes):
        im = Image.open(f).convert("RGB")
        im.thumbnail((540, 960))
        alvo = destino / f"post-{i + 1:02d}.jpg"
        im.save(alvo, quality=82)
        saida.append(alvo.relative_to(RAIZ).as_posix())
    for q in pasta.glob("_previa*.jpg"):
        q.unlink()
    return saida


def _plano_da_manha(historico):
    """Post montado e aprovado de manhã para hoje, se ainda não foi publicado."""
    salvo = ler_json(POST_HOJE) or {}
    hoje = agora().date().isoformat()
    if salvo.get("data") != hoje:
        return None
    if any(h.get("do_plano") == hoje for h in historico):
        return None  # já saiu hoje (ex.: execução manual): a equipe faz outro
    return salvo["plano"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exemplo", action="store_true")
    ap.add_argument("--manha", action="store_true", help="monta o post das 18h de manhã e gera as prévias")
    ap.add_argument("--pedido", default=os.environ.get("PEDIDO_EXTRA", ""))
    a = ap.parse_args()

    historico = ler_json(HISTORICO, [])
    if not a.manha:
        atualizar_metricas(historico)
        gravar_json(HISTORICO, historico)

    manha = None if (a.exemplo or a.pedido or a.manha) else _plano_da_manha(historico)
    if a.exemplo:
        plano = EXEMPLO
        _renderizar(plano)
        ata = ["Plano de exemplo (sem a equipe de IA)."]
    elif manha:
        plano = manha
        ata = plano.pop("ata", []) + ["Post montado e aprovado de manhã (é o que está na programação do dia)."]
        _renderizar(plano)
        plano["do_plano"] = agora().date().isoformat()
    else:
        extra = f"Instrução extra do anfitrião para hoje: {a.pedido}\n" if a.pedido else ""
        plano, ata = agencia(historico, extra)

    plano["ata"] = ata
    plano["gerado_em"] = agora().isoformat()
    if a.manha:
        plano["previas"] = _previas_post(plano, SAIDA)
        gravar_json(POST_HOJE, {"data": agora().date().isoformat(),
                                "plano": {k: v for k, v in plano.items() if k != "pecas"}})
        print(f"Post das 18h pronto: {plano['post']['formato']} · \"{plano['post']['gancho']}\"")
        return
    gravar_json(SAIDA / "plano.json", plano)
    (SAIDA / "index.html").write_text("<!doctype html><title>midia</title>", encoding="utf-8")
    (SAIDA / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    print(f"Plano: {plano['post']['formato']} · {plano['pilar']} · \"{plano['post']['gancho']}\"")
    print(f"Arquivos em {SAIDA}")


if __name__ == "__main__":
    main()
