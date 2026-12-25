# -*- coding: utf-8 -*-
"""Etapa 1 (o dia da agência): métricas → redator → revisor → arte → diretor de arte, tudo em saida/.
É 1 post de feed por dia, às 18h00 (decisão do anfitrião, 25/12/2026; antes eram 2). Para voltar a 2: POSTS aqui
e a AGENDA do despertador.

    python -m agente.gerar                 # completo (precisa de ANTHROPIC_API_KEY)
    python -m agente.gerar --exemplo       # sem IA, usa um plano de exemplo (teste de renderização)
    python -m agente.gerar --pedido "..."  # instrução extra só para hoje
    python -m agente.gerar --manha         # de manhã: monta e aprova o post do dia, com prévias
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


class Reprovado(RuntimeError):
    """A equipe não chegou a um post aprovado."""


def agencia(historico, extra="", usar_pauta=True):
    """O dia da agência. Se há uma ideia aprovada no Hub, ela é a pauta; se a equipe não conseguir um post bom com
    ela, a ideia sai da fila e o dia segue com a pauta normal."""
    from . import campanha, ideias
    ideia = ideias.pauta() if usar_pauta and not extra and not campanha.ativa() else None
    if ideia:
        try:
            plano, ata = _equipe(historico, extra, ideia)
            plano["ideia"] = ideia["ideia"]
            return plano, ata
        except Reprovado as e:  # só reprovação da equipe tira a ideia da fila; falha técnica sobe
            print(f"aviso: ideia aprovada não virou post: {e}", file=sys.stderr)
            ideias.barrar(ideia["ideia"], e)
    from .estrategista import pauta_de_hoje
    return _equipe(historico, extra, pauta_de_hoje() if usar_pauta else None, usar_pauta=usar_pauta)


def _equipe(historico, extra, pauta, rodadas=4, usar_pauta=True):
    """O dia da agência: redator escreve → revisor confere → arte é produzida → diretor de arte aprova.
    Reprovou? O redator reescreve com as correções. O revisor tem poder de veto; o diretor de arte não
    trava o post na última rodada (só registra o aviso)."""
    from .diretor_arte import aplicar_trocas, avaliar
    from .planejar import catalogo_midia, conferir, planejar, validar
    from .revisor import revisar

    catalogo = catalogo_midia()
    pedidos_arte = []
    ata = [f"Estrategista: {('ideia aprovada — ' if pauta.get('ideia') else 'pauta do dia — ') + pauta['tema'] if pauta else ('sem pauta para hoje; redator decidiu' if usar_pauta else 'post extra do dia; redator decidiu')}"]
    plano = planejar(historico, extra, pauta)
    ata.append(f"Redator: {plano['post']['formato']} · \"{plano['post']['gancho']}\"")
    for rodada in range(1, rodadas + 1):
        ultima = rodada == rodadas
        basicos = conferir(plano)  # sem IA: o que o código já sabe que está errado não paga o revisor
        rev = {"aprovado": False, "problemas": basicos} if basicos else revisar(plano, catalogo)
        if not rev["aprovado"]:
            ata.append(f"Revisor (rodada {rodada}): REPROVOU — " + " | ".join(rev["problemas"]))
            if ultima:
                raise Reprovado("O revisor barrou a publicação: " + " | ".join(rev["problemas"]))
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
        trocas = [] if arte["problema_no_texto"] else aplicar_trocas(plano, arte["trocas"], catalogo)
        if trocas:  # só foto: troca direto, sem pagar uma reescrita (o revisor confere de novo a legenda)
            plano = validar(plano, catalogo)
            ata.append("Fotos trocadas: " + " | ".join(trocas))
            continue
        plano = planejar(historico, extra, pauta, correcoes="\n".join(f"- {p}" for p in arte["problemas"]), anterior=plano)
        ata.append(f"Redator reescreveu: \"{plano['post']['gancho']}\"")
    raise Reprovado("A agência não chegou a um post aprovado")


POST_HOJE = DADOS / "post-hoje.json"
PREVIAS = RAIZ / "relatorios" / "previas"
POSTS = ["18:00"]  # horários dos posts de feed (Brasília)


def _slot_post():
    s = os.environ.get("POST_SLOT", "")
    if s in POSTS:
        return s
    return POSTS[0] if agora().hour < 15 else POSTS[-1]


def _extra_do_slot(slot, salvos):
    """O post das 12h30 é o 'extra' do dia: tema, pilar e mídias diferentes do das 18h."""
    if slot != "12:30":
        return ""
    from . import campanha
    from .estrategista import pauta_de_hoje
    outro = (salvos.get("18:00") or {}).get("post")
    pauta = pauta_de_hoje()
    sobre = (f"gancho \"{outro['gancho']}\", mídias {[c['midia'] for c in outro['cenas']]}" if outro
             else (f"pauta \"{pauta['tema']}\"" if pauta else "ainda não definido"))
    if campanha.ativa():
        p = campanha.pauta("12:30")
        return (f"Este é o POST DAS 12h30 da campanha; o outro sai às 18h00 ({sobre}). Tema deste: \"{p['tema']}\" "
                f"(grupo de imagens: {p['casa']}). Use capa e ângulo diferentes do das 18h.\n")
    return ("Este é o POST DAS 12h30, o primeiro dos dois posts de feed de hoje (o outro sai às 18h00: "
            f"{sobre}). Faça um post com TEMA, PILAR e MÍDIAS diferentes do das 18h. Bom horário para Pipa "
            "(pilares Viver Pipa ou Segredo local) e para conteúdo leve de salvar/compartilhar.\n")


def _previas_post(plano, pasta, slot):
    """Imagens leves do post (capa/quadros do Reels ou slides + o story) para a programação do dia."""
    from PIL import Image
    from . import renderizar as R
    destino = PREVIAS / agora().date().isoformat()
    destino.mkdir(parents=True, exist_ok=True)
    pref = "post-" + slot.replace(":", "")
    for velho in destino.glob(f"{pref}-*.jpg"):
        velho.unlink()
    pecas, fontes = plano["pecas"], []
    if pecas["post"]["formato"] == "reels":
        fontes.append(pasta / pecas["post"]["capa"])
        for i, t in enumerate(R.instantes(plano["post"]["cenas"])):
            if i:
                q = pasta / f"_previa{i:02d}.jpg"
                R.rodar(["-ss", f"{t:.2f}", "-i", pasta / "reels.mp4", "-frames:v", "1", "-q:v", "3", q])
                fontes.append(q)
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
        alvo = destino / f"{pref}-{i + 1:02d}.jpg"
        im.save(alvo, quality=82)
        saida.append(alvo.relative_to(RAIZ).as_posix())
    for q in pasta.glob("_previa*.jpg"):
        q.unlink()
    return saida


def _salvos_hoje():
    salvo = ler_json(POST_HOJE) or {}
    if salvo.get("data") != agora().date().isoformat():
        return {}
    if "plano" in salvo and "posts" not in salvo:  # formato antigo (só o post das 18h)
        return {"18:00": salvo["plano"]}
    return salvo.get("posts", {})


def _plano_da_manha(historico, slot):
    """Post montado e aprovado de manhã para este horário, se ainda não foi publicado."""
    hoje = agora().date().isoformat()
    if any(h.get("do_plano") == f"{hoje} {slot}" for h in historico):
        return None  # já saiu (ex.: execução manual): a equipe faz outro
    from .campanha import vencido
    plano = _salvos_hoje().get(slot)
    return None if vencido(plano) else plano  # casa alugada: a equipe faz outro


def _montar_manha(historico, pedido=""):
    """De manhã: monta e aprova os posts do dia (18h primeiro, que segue a pauta; depois 12h30, diferente)."""
    hoje = agora().date().isoformat()
    salvos = _salvos_hoje()
    for slot in sorted(POSTS, reverse=True):
        if slot in salvos:
            print(f"Post das {slot} já montado hoje: mantido.")
            continue
        if slot < agora().strftime("%H:%M"):
            print(f"Post das {slot}: horário já passou.")
            continue
        try:
            extra = _extra_do_slot(slot, salvos) + (f"Instrução extra do anfitrião para hoje: {pedido}\n" if pedido else "")
            plano, ata = agencia(historico, extra, usar_pauta=(slot == "18:00"))
        except Exception as e:  # um post barrado não derruba o outro
            print(f"aviso: post das {slot} não montado: {e}", file=sys.stderr)
            continue
        plano["ata"], plano["slot"], plano["gerado_em"] = ata, slot, agora().isoformat()
        plano["previas"] = _previas_post(plano, SAIDA, slot)
        salvos[slot] = {k: v for k, v in plano.items() if k != "pecas"}
        gravar_json(POST_HOJE, {"data": hoje, "posts": salvos})
        print(f"Post das {slot} pronto: {plano['post']['formato']} · \"{plano['post']['gancho']}\"")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exemplo", action="store_true")
    ap.add_argument("--manha", action="store_true", help="monta os posts do dia de manhã e gera as prévias")
    ap.add_argument("--pedido", default=os.environ.get("PEDIDO_EXTRA", ""))
    a = ap.parse_args()

    historico = ler_json(HISTORICO, [])
    if a.manha:
        return _montar_manha(historico)
    atualizar_metricas(historico)
    gravar_json(HISTORICO, historico)

    slot = _slot_post()
    manha = None if (a.exemplo or a.pedido) else _plano_da_manha(historico, slot)
    if a.exemplo:
        plano = EXEMPLO
        _renderizar(plano)
        ata = ["Plano de exemplo (sem a equipe de IA)."]
    elif manha:
        plano = manha
        ata = plano.pop("ata", []) + [f"Post montado e aprovado de manhã para as {slot} (é o que está na programação do dia)."]
        _renderizar(plano)
    else:
        extra = _extra_do_slot(slot, _salvos_hoje())
        extra += f"Instrução extra do anfitrião para hoje: {a.pedido}\n" if a.pedido else ""
        plano, ata = agencia(historico, extra, usar_pauta=(slot == "18:00"))

    plano["slot"] = slot
    plano["do_plano"] = f"{agora().date().isoformat()} {slot}"
    plano["ata"] = ata
    plano["gerado_em"] = agora().isoformat()
    gravar_json(SAIDA / "plano.json", plano)
    (SAIDA / "index.html").write_text("<!doctype html><title>midia</title>", encoding="utf-8")
    (SAIDA / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    print(f"Plano ({slot}): {plano['post']['formato']} · {plano['pilar']} · \"{plano['post']['gancho']}\"")
    print(f"Arquivos em {SAIDA}")


if __name__ == "__main__":
    main()
