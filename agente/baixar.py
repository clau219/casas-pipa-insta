# -*- coding: utf-8 -*-
"""Baixa vídeos de Pipa do Instagram — SÓ de criadores que já autorizaram por escrito.

Uso (no seu computador; o Instagram costuma bloquear servidores do GitHub):

    python -m agente.baixar listar
    python -m agente.baixar URL_DO_REELS --descricao "vista aérea da Baía dos Golfinhos" \
        --prova pesquisa/autorizacoes/sergio_drone93.png

    # criador ainda não marcado como autorizado em dados/criadores.json:
    python -m agente.baixar URL --descricao "..." --autorizado-em 2026-12-08 --prova pesquisa/autorizacoes/x.png

O que o agente faz:
1. Descobre o @autor do post (sem baixar nada ainda).
2. Recusa se o perfil é de hospedagem/concorrente, ou se não há autorização registrada (status "autorizado"
   em dados/criadores.json, ou --autorizado-em + --prova apontando para o print da conversa).
3. Baixa para midia/terceiros/ com nome descritivo e registra em dados/terceiros.json.
   A partir daí a agência usa o vídeo com o crédito "@autor" na tela e na legenda, sozinha.

Precisa de: pip install yt-dlp
"""
import argparse
import re
import sys
import unicodedata
from datetime import date

from .config import DADOS, RAIZ, TERCEIROS, gravar_json, ler_json

CRIADORES = DADOS / "criadores.json"
REGISTRO = DADOS / "terceiros.json"


def _yt():
    try:
        import yt_dlp  # noqa: F401
        return yt_dlp
    except ImportError:
        sys.exit("Falta o yt-dlp. Rode:  pip install yt-dlp")


def _slug(txt, n=40):
    txt = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", txt).strip("-")[:n].strip("-")


def _criadores():
    return {c["perfil"].lower().lstrip("@"): c
            for c in (ler_json(CRIADORES, {}) or {}).get("criadores", [])}


def _info(url, cookies_browser):
    yt = _yt()
    opts = {"quiet": True, "skip_download": True, "noplaylist": True}
    if cookies_browser:
        opts["cookiesfrombrowser"] = (cookies_browser,)
    try:
        with yt.YoutubeDL(opts) as y:
            info = y.extract_info(url, download=False)
    except yt.utils.DownloadError as e:
        dica = "" if cookies_browser else " Se o post abre no navegador, tente de novo com --cookies chrome (ou edge)."
        sys.exit(f"O Instagram não entregou o vídeo ({str(e).splitlines()[0][:160]}).{dica} Nada foi baixado.")
    if info.get("_type") == "playlist":  # carrossel: pega o primeiro vídeo
        info = next((e for e in info.get("entries") or [] if e.get("vcodec") not in (None, "none")), info)
    return info


def _autor(info):
    for k in ("channel", "uploader_id", "uploader"):
        v = (info.get(k) or "").strip().lstrip("@")
        if v and " " not in v:
            return v.lower()
    return ""


def baixar(url, descricao, autorizado_em=None, prova=None, nome=None, cookies_browser=None, autor_esperado=None):
    info = _info(url, cookies_browser)
    autor = _autor(info)
    if autor_esperado and autor and autor != autor_esperado.lower().lstrip("@"):
        sys.exit(f"O post é de @{autor}, não de {autor_esperado}. Nada foi baixado.")
    autor = autor or (autor_esperado or "").lower().lstrip("@")
    if not autor:
        sys.exit("Não consegui descobrir o @autor do post. Nada foi baixado.")
    c = _criadores().get(autor, {})

    if c.get("hospedagem"):
        sys.exit(f"@{autor} é perfil de hospedagem/reservas (concorrente). Nada foi baixado.")

    if not autorizado_em:
        if c.get("status") == "autorizado" and c.get("autorizado_em"):
            autorizado_em = c["autorizado_em"]
            prova = prova or c.get("prova")
        else:
            sys.exit(f"@{autor} não tem autorização registrada (status em criadores.json: "
                     f"{c.get('status', 'não listado')}).\n"
                     "Peça antes (modelo em pesquisa/pedido-de-autorizacao.md). Quando o criador disser sim, "
                     "salve o print em pesquisa/autorizacoes/ e rode de novo com --autorizado-em AAAA-MM-DD "
                     "--prova CAMINHO_DO_PRINT. Nada foi baixado.")
    try:
        date.fromisoformat(autorizado_em)
    except ValueError:
        sys.exit("--autorizado-em precisa ser AAAA-MM-DD.")
    if not prova or not (RAIZ / prova).is_file():
        sys.exit(f"Falta o print da autorização (--prova). Salve em pesquisa/autorizacoes/ e passe o caminho. "
                 f"Recebido: {prova!r}. Nada foi baixado.")

    reg = ler_json(REGISTRO, {}) or {}
    midias = reg.setdefault("midias", [])
    pid = info.get("id") or ""
    if any(m.get("post_id") == pid for m in midias if pid):
        sys.exit(f"Este post ({pid}) já está em terceiros.json.")

    base = nome or f"{_slug(descricao)}-{autor}"
    TERCEIROS.mkdir(parents=True, exist_ok=True)
    yt = _yt()
    opts = {"quiet": True, "noplaylist": True, "outtmpl": str(TERCEIROS / (base + ".%(ext)s")),
            "format": "best[ext=mp4]/best", "merge_output_format": "mp4"}
    if cookies_browser:
        opts["cookiesfrombrowser"] = (cookies_browser,)
    with yt.YoutubeDL(opts) as y:
        y.download([info.get("webpage_url") or url])
    arquivo = next((p.name for p in TERCEIROS.glob(base + ".*")), None)
    if not arquivo:
        sys.exit("O download não gerou arquivo.")

    midias.append({"arquivo": arquivo, "autor": "@" + autor, "descricao": descricao,
                   "autorizado_em": autorizado_em, "como": "direct", "prova": prova,
                   "origem": info.get("webpage_url") or url, "post_id": pid,
                   "baixado_em": date.today().isoformat(), "status": "pendente"})
    gravar_json(REGISTRO, reg)

    lista = ler_json(CRIADORES, {}) or {}
    for cr in lista.get("criadores", []):
        if cr["perfil"].lower().lstrip("@") == autor:
            cr.update(status="autorizado", autorizado_em=autorizado_em, prova=prova)
            gravar_json(CRIADORES, lista)
            break

    print(f"OK: midia/terceiros/{arquivo} (@{autor}, autorizado em {autorizado_em}). Ficou PENDENTE: aprove na triagem (python -m agente.triagem).")


def listar():
    cs = (ler_json(CRIADORES, {}) or {}).get("criadores", [])
    for c in sorted(cs, key=lambda c: (c.get("hospedagem", False), c.get("status") != "autorizado",
                                         c.get("prioridade", 9))):
        marca = "BLOQUEADO" if c.get("hospedagem") else c.get("status", "?")
        print(f"{c['perfil']:<22} {marca:<15} {c.get('tema', '')}")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url", help="link do Reels/post, ou 'listar'")
    ap.add_argument("--descricao", help="o que aparece no vídeo (a agência usa para escolher)")
    ap.add_argument("--autorizado-em", help="data da autorização AAAA-MM-DD")
    ap.add_argument("--prova", help="print da autorização, relativo a INSTAGRAM/")
    ap.add_argument("--nome", help="nome do arquivo sem extensão (opcional)")
    ap.add_argument("--autor", help="@ do criador, se o Instagram não informar (confere com o post)")
    ap.add_argument("--cookies", help="navegador logado no Instagram, se pedir login: chrome, edge, firefox")
    a = ap.parse_args()
    if a.url == "listar":
        return listar()
    if not a.descricao:
        ap.error("--descricao é obrigatória")
    baixar(a.url, a.descricao, a.autorizado_em, a.prova, a.nome, a.cookies, a.autor)


if __name__ == "__main__":
    main()
