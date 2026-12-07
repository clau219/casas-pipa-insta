# -*- coding: utf-8 -*-
"""Fotos e vídeos de Pipa de bancos PÚBLICOS com licença livre (Pexels e Wikimedia Commons).

    python -m agente.bancos buscar                       # lista o que existe e ainda não foi baixado
    $env:PEXELS_API_KEY = "sua-chave"                     # grátis em https://www.pexels.com/api/
    python -m agente.bancos pexels 28851644 --video --descricao "vista aérea das falésias de Pipa"
    python -m agente.bancos commons "File:Baia golfinhos.jpg" --descricao "Baía dos Golfinhos vista do alto"

Cada item baixado vai para midia/terceiros/ e entra em dados/terceiros.json como PENDENTE, com fonte, licença,
autor e link. Só vai para a agência depois que você aprovar (python -m agente.triagem). Aí ela dá o crédito ("Imagens: Autor / Pexels" na tela, autor + licença na legenda).

Licenças aceitas: Pexels License (uso comercial livre; a API pede crédito ao fotógrafo e ao Pexels) e, no Commons, CC0, domínio público, CC BY e CC BY-SA
(exigem crédito com nome do autor e licença, que a agência põe automaticamente).
Por que só estes dois: Pixabay e Unsplash não têm material que seja de fato de Pipa (busca feita em 06/12/2026).
"""
import argparse
import html
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

from .config import DADOS, TERCEIROS, gravar_json, ler_json

REGISTRO = DADOS / "terceiros.json"
UA_BOT = {"User-Agent": "casas-pipa-media-bot/1.0 (agente de conteudo)"}
COMMONS = "https://commons.wikimedia.org/w/api.php?"
PEXELS = "https://api.pexels.com/"
CATEGORIAS = ["Category:Distrito de Pipa", "Category:Praia de Pipa", "Category:Parque Estadual Mata da Pipa",
              "Category:Santuário Ecológico de Pipa"]
BUSCAS_PEXELS = ["praia da pipa", "pipa beach brazil", "pipa rio grande do norte"]
LICENCAS_OK = re.compile(r"^(CC0|Public domain|PD|CC BY(-SA)? [0-9.]+)", re.I)


def _get(url, headers=UA_BOT):
    """Wikimedia limita rajadas (429): respeita o Retry-After e tenta de novo."""
    for tentativa in range(6):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=300).read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or tentativa == 5:
                raise
            time.sleep(int(e.headers.get("Retry-After") or 0) or 15 * (tentativa + 1))


def _slug(txt, n=50):
    txt = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", txt).strip("-")[:n].strip("-")


def _registro():
    reg = ler_json(REGISTRO, {}) or {}
    reg.setdefault("midias", [])
    return reg


def _ja_tem(reg, pagina):
    return any(m.get("pagina") == pagina for m in reg["midias"])


def _registrar(reg, **item):
    item["baixado_em"] = date.today().isoformat()
    item["status"] = "pendente"   # só entra na agência depois de aprovado em python -m agente.triagem
    reg["midias"].append(item)
    gravar_json(REGISTRO, reg)
    print(f"OK: midia/terceiros/{item['arquivo']}  ({item['autor']} / {item['fonte']}, {item['licenca']}) — pendente de aprovação")


def _comprimir_video(origem, destino, inicio=0, duracao=30):
    """1080p, sem áudio, até 30 s, ~10-20 MB (o repositório é público e o GitHub limita 100 MB).
    inicio/duracao cortam um trecho: um vídeo longo vira várias opções diferentes na triagem."""
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ff, "-y", "-loglevel", "error", "-ss", str(inicio), "-i", str(origem), "-an", "-t", str(min(duracao, 30)),
                    "-vf", "scale='if(gt(iw,ih),-2,1080)':'if(gt(iw,ih),1080,-2)',fps=30",
                    "-c:v", "libx264", "-crf", "24", "-preset", "slow", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", str(destino)], check=True)


# ---------------- Pexels (API oficial; chave grátis em https://www.pexels.com/api/) ----------------

def _pexels(caminho):
    chave = os.environ.get("PEXELS_API_KEY", "").strip()
    if not chave:
        sys.exit("Falta a chave do Pexels. Crie grátis em https://www.pexels.com/api/ e defina PEXELS_API_KEY "
                 "(no PowerShell: $env:PEXELS_API_KEY = \"sua-chave\"). Nada baixado.")
    return json.loads(_get(PEXELS + caminho, {**UA_BOT, "Authorization": chave}))


def pexels(pid, descricao, video=False, nome=None):
    reg = _registro()
    d = _pexels(f"videos/videos/{pid}" if video else f"v1/photos/{pid}")
    pagina = d["url"]
    if _ja_tem(reg, pagina):
        return print(f"já registrado: {pagina}")
    autor = (d.get("user") or {}).get("name") if video else d.get("photographer")
    base = nome or f"{_slug(descricao, 40)}-pexels-{pid}"
    TERCEIROS.mkdir(parents=True, exist_ok=True)
    if video:
        arqs = [f for f in d["video_files"] if f.get("file_type") == "video/mp4" and f.get("width")]
        melhor = min(arqs, key=lambda f: (abs(min(f["width"], f["height"]) - 1080), -(f.get("fps") or 0)))
        bruto = TERCEIROS / f"_{base}.tmp.mp4"
        bruto.write_bytes(_get(melhor["link"]))
        arquivo = base + ".mp4"
        _comprimir_video(bruto, TERCEIROS / arquivo)
        bruto.unlink()
    else:
        arquivo = base + ".jpg"
        (TERCEIROS / arquivo).write_bytes(_get(d["src"]["original"] + "?auto=compress&w=2000"))
    _registrar(reg, arquivo=arquivo, autor=autor or "autor desconhecido", fonte="Pexels", licenca="Pexels License",
               licenca_url="https://www.pexels.com/license/", pagina=pagina, descricao=descricao)


def _pexels_busca():
    achados = {}
    for q in BUSCAS_PEXELS:
        for tipo, rota, chave in (("photo", "v1/search", "photos"), ("video", "videos/search", "videos")):
            d = _pexels(f"{rota}?per_page=80&query={urllib.parse.quote(q)}")
            for it in d.get(chave, []):
                if re.search(r"pipa|tibau", it.get("url", ""), re.I):
                    achados[(tipo, str(it["id"]))] = it["url"]
    return achados


# ---------------- Wikimedia Commons ----------------

def _commons(**p):
    p["format"] = "json"
    return json.loads(_get(COMMONS + urllib.parse.urlencode(p)))


def _limpa(v):
    return html.unescape(re.sub(r"<[^>]+>", "", v or "")).strip()


def _commons_info(titulo):
    d = _commons(action="query", titles=titulo, prop="imageinfo", iiprop="url|size|extmetadata", iiurlwidth=1920)
    p = next(iter(d["query"]["pages"].values()))
    ii = (p.get("imageinfo") or [None])[0]
    if not ii:
        sys.exit(f"Arquivo não encontrado no Commons: {titulo}")
    md = ii.get("extmetadata", {})
    g = lambda k: _limpa(md.get(k, {}).get("value"))  # noqa: E731
    return ii, g("LicenseShortName"), g("LicenseUrl"), g("Artist") or g("Credit")


def commons(titulo, descricao, nome=None, autor_credito=None):
    if not titulo.startswith("File:"):
        titulo = "File:" + titulo
    reg = _registro()
    ii, licenca, lic_url, autor = _commons_info(titulo)
    pagina = ii["descriptionurl"]
    if _ja_tem(reg, pagina):
        return print(f"já registrado: {pagina}")
    if not LICENCAS_OK.match(licenca):
        sys.exit(f"Licença '{licenca}' não aceita (só CC0, domínio público, CC BY, CC BY-SA). Nada baixado.")
    limpo = re.sub(r"^Flickr user:\s*", "", re.sub(r" from .*$", "", re.sub(r"\s+", " ", autor))).strip()[:50]
    autor = autor_credito or limpo or "autor desconhecido"
    base = nome or f"{_slug(descricao, 40)}-commons"
    arquivo = base + ".jpg"
    TERCEIROS.mkdir(parents=True, exist_ok=True)
    (TERCEIROS / arquivo).write_bytes(_get(ii.get("thumburl") or ii["url"]))
    _registrar(reg, arquivo=arquivo, autor=autor, fonte="Wikimedia Commons", licenca=licenca,
               licenca_url=lic_url, pagina=pagina, descricao=descricao)


def _commons_busca():
    vistos, arquivos, pilha = set(), set(), list(CATEGORIAS)
    while pilha:
        c = pilha.pop()
        if c in vistos:
            continue
        vistos.add(c)
        cont = {}
        while True:
            d = _commons(action="query", list="categorymembers", cmtitle=c, cmlimit=500, **cont)
            for m in d["query"]["categorymembers"]:
                if m["ns"] == 14 and len(vistos) < 40:
                    pilha.append(m["title"])
                elif m["ns"] == 6:
                    arquivos.add(m["title"])
            if "continue" not in d:
                break
            cont = {"cmcontinue": d["continue"]["cmcontinue"]}
    return sorted(arquivos)


def buscar():
    reg = _registro()
    paginas = {m.get("pagina", "") for m in reg["midias"]}  # inclui recusados: não oferece de novo
    print("Pexels (licença livre, crédito opcional):")
    for (tipo, pid), slug in sorted(_pexels_busca().items()):
        if slug not in paginas:
            print(f"  {tipo:<5} {pid:<10} {slug}")
    print("\nWikimedia Commons (categorias de Pipa):")
    for t in _commons_busca():
        url = "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(t.replace(" ", "_"))
        if url not in paginas:
            print("  " + t)


def importar(caminho, pagina, autor, descricao, fonte="Pexels", nome=None, inicio=0, duracao=30):
    """Arquivo baixado à mão pelo botão do site (ex.: Pexels com a API fechada). Entra como pendente."""
    origem = Path(caminho)
    if not origem.is_file():
        sys.exit(f"Arquivo não encontrado: {origem}")
    reg = _registro()
    if any(m.get("pagina") == pagina and m.get("inicio", 0) == inicio for m in reg["midias"]):
        return print(f"já registrado: {pagina} (a partir de {inicio}s)")
    pid = re.findall(r"[?&]v=([\w-]+)", pagina) or re.findall(r"(\d+)/?$", pagina)
    base = nome or f"{_slug(descricao, 40)}-{_slug(fonte, 10)}" + (f"-{pid[0]}" if pid else "") + (
        f"-t{inicio}" if inicio else "")
    TERCEIROS.mkdir(parents=True, exist_ok=True)
    if origem.suffix.lower() in (".mp4", ".mov", ".m4v"):
        arquivo = base + ".mp4"
        _comprimir_video(origem, TERCEIROS / arquivo, inicio, duracao)
    else:
        from PIL import Image
        arquivo = base + ".jpg"
        im = Image.open(origem).convert("RGB")
        im.thumbnail((2000, 2000))
        im.save(TERCEIROS / arquivo, quality=88)
    lic = {"Pexels": ("Pexels License", "https://www.pexels.com/license/"),
           # YouTube só com o filtro "Creative Commons" (CC BY 3.0, uso comercial com crédito)
           "YouTube": ("CC BY 3.0", "https://creativecommons.org/licenses/by/3.0/")}.get(fonte, ("", ""))
    _registrar(reg, arquivo=arquivo, autor=autor, fonte=fonte, licenca=lic[0], licenca_url=lic[1],
               pagina=pagina, descricao=descricao, como="download manual",
               **({"inicio": inicio} if inicio else {}))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("buscar")
    p = sub.add_parser("pexels")
    p.add_argument("id")
    p.add_argument("--video", action="store_true")
    p.add_argument("--descricao", required=True)
    p.add_argument("--nome")
    c = sub.add_parser("commons")
    c.add_argument("titulo")
    c.add_argument("--descricao", required=True)
    c.add_argument("--nome")
    c.add_argument("--autor", help="crédito exigido pelo autor, se diferente do campo do Commons")
    m = sub.add_parser("importar", help="arquivo baixado à mão do site (Pexels)")
    m.add_argument("arquivo")
    m.add_argument("--pagina", required=True, help="link da página do vídeo/foto")
    m.add_argument("--autor", required=True)
    m.add_argument("--descricao", required=True)
    m.add_argument("--nome")
    m.add_argument("--fonte", default="Pexels", choices=["Pexels", "YouTube"])
    m.add_argument("--inicio", type=int, default=0, help="segundo onde começa o trecho (vídeo longo → vários trechos)")
    m.add_argument("--duracao", type=int, default=30, help="duração do trecho em segundos (máx. 30)")
    a = ap.parse_args()
    if a.cmd == "importar":
        return importar(a.arquivo, a.pagina, a.autor, a.descricao, fonte=a.fonte, nome=a.nome, inicio=a.inicio, duracao=a.duracao)
    if a.cmd == "buscar":
        buscar()
    elif a.cmd == "pexels":
        pexels(a.id, a.descricao, a.video, a.nome)
    else:
        commons(a.titulo, a.descricao, a.nome, a.autor)


if __name__ == "__main__":
    main()
