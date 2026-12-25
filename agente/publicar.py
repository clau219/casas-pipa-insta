# -*- coding: utf-8 -*-
"""Etapa 2: publica no Instagram o que a etapa 1 gerou e registra no histórico.

A Meta baixa as mídias de um link público, então antes desta etapa a pasta saida/
precisa estar no ar (o workflow publica no GitHub Pages) e MIDIA_URL apontar para ela.

    MIDIA_URL=https://usuario.github.io/repo  python -m agente.publicar
"""
import os
import sys
import time

import requests

from .config import HISTORICO, SAIDA, agora, gravar_json, ler_json
from .instagram import Instagram


def esperar_no_ar(url, limite=600):
    inicio = time.time()
    while time.time() - inicio < limite:
        try:
            if requests.head(url, timeout=20, allow_redirects=True).status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(10)
    raise RuntimeError(f"Mídia não ficou disponível: {url}")


def main():
    base = os.environ["MIDIA_URL"].rstrip("/")
    plano = ler_json(SAIDA / "plano.json")
    if not plano:
        sys.exit("saida/plano.json não encontrado — rode a etapa gerar antes.")
    pecas = plano["pecas"]
    url = lambda nome: f"{base}/{nome}"

    todos = list(pecas["post"]["arquivos"]) + [pecas["story"]["arquivo"]]
    if pecas["post"].get("capa"):
        todos.append(pecas["post"]["capa"])
    for nome in todos:
        esperar_no_ar(url(nome))

    post = plano["post"]
    from .terceiros import creditos_da_legenda
    cred = creditos_da_legenda([c["midia"] for c in post["cenas"]])
    legenda = post["legenda"].strip() + ("\n\n" + cred if cred else "") + "\n\n" + " ".join(post["hashtags"])
    ig = Instagram()
    fmt = pecas["post"]["formato"]
    if fmt == "reels":
        res = ig.reels(url("reels.mp4"), legenda, url(pecas["post"]["capa"]))
    elif fmt == "carrossel":
        res = ig.carrossel([("foto", url(n)) for n in pecas["post"]["arquivos"]], legenda)
    else:
        res = ig.foto(url(pecas["post"]["arquivos"][0]), legenda)
    print(f"Post publicado: {res.get('permalink')}")

    historico = ler_json(HISTORICO, [])
    historico.append({
        "data": agora().isoformat(),
        "tipo": "post",
        "formato": fmt,
        "pilar": plano["pilar"],
        "gancho": post["gancho"],
        "legenda": post["legenda"][:300],
        "midias": [c["midia"] for c in post["cenas"]],
        "media_id": res["media_id"],
        "permalink": res.get("permalink"),
        "do_plano": plano.get("do_plano"),
        **({"ideia": plano["ideia"]} if plano.get("ideia") else {}),
    })
    gravar_json(HISTORICO, historico)  # grava já, caso o story falhe

    try:
        st = pecas["story"]
        r2 = ig.story(url(st["arquivo"]), video=st["video"])
        historico.append({"data": agora().isoformat(), "tipo": "story", "formato": "story",
                          "pilar": "story", "gancho": plano["story"]["texto"],
                          "midias": [plano["story"]["midia"]], "media_id": r2["media_id"]})
        gravar_json(HISTORICO, historico)
        print("Story publicado")
    except Exception as e:
        print(f"aviso: story não publicado: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
