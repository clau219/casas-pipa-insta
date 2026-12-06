# -*- coding: utf-8 -*-
"""Tábua de marés de Pipa: dados oficiais da Marinha do Brasil (Porto de Natal, a referência usada para Pipa)
e o story diário das 07h00 com a identidade da marca.

Os dados vêm das Tábuas das Marés do Centro de Hidrografia da Marinha (marinha.mil.br/chm → Tábuas de Maré →
"22 - PORTO DE NATAL"). Uma vez por ano, baixe o PDF do ano seguinte e importe:

    python -m agente.mares importar "22 - PORTO DE NATAL ... - 2027.pdf"   # grava dados/mares/natal-2027.json
    python -m agente.mares hoje                                           # mostra as marés de hoje
    python -m agente.mares story [AAAA-MM-DD]                             # gera saida-mares/mares.jpg para conferir
"""
import json
import math
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from .config import DADOS, RAIZ, agora

PASTA = DADOS / "mares"
FONTE = "Marinha do Brasil · Porto de Natal"
MESES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro",
         "Outubro", "Novembro", "Dezembro"]
DIAS = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sábado", "Domingo"]


# ---------------- dados ----------------
def importar(pdf):
    """Lê o PDF da Marinha (texto extraível) e grava dados/mares/natal-AAAA.json."""
    import pypdf
    texto = "\n".join(p.extract_text() for p in pypdf.PdfReader(str(pdf)).pages)
    ano = int(re.search(r"PORTO DE NATAL.*?(\d{4})", texto).group(1))
    norm = {m.lower().replace("ç", "c"): i + 1 for i, m in enumerate(MESES)}
    mes, dia, dias = 0, None, {}
    for linha in texto.splitlines():
        t = linha.strip()
        chave = t.lower().replace("ç", "c").replace("�", "c")
        if chave in norm or (len(t) in (4, 5) and chave.startswith("mar") and t.endswith("o")):
            mes = norm.get(chave, 3)
            continue
        if re.fullmatch(r"\d{2}", t) and mes and int(t) <= 31:  # (números de página ficam de fora)
            dia = date(ano, mes, int(t)).isoformat()
            dias.setdefault(dia, [])
            continue
        m = re.fullmatch(r"(\d{2})(\d{2})\s+(-?\d+[.,]\d+)", t)
        if m and dia:
            dias[dia].append([f"{m.group(1)}:{m.group(2)}", float(m.group(3).replace(",", "."))])
    total = (date(ano + 1, 1, 1) - date(ano, 1, 1)).days
    if len(dias) != total or any(not v for v in dias.values()):
        raise ValueError(f"PDF lido pela metade: {len(dias)} de {total} dias")
    PASTA.mkdir(parents=True, exist_ok=True)
    destino = PASTA / f"natal-{ano}.json"
    destino.write_text(json.dumps({"fonte": FONTE, "ano": ano, "fuso": "UTC-3",
                                   "dias": dict(sorted((k, sorted(v)) for k, v in dias.items()))},
                                  ensure_ascii=False, indent=0), encoding="utf-8")
    return destino, len(dias)


def _ano(a):
    arq = PASTA / f"natal-{a}.json"
    return json.loads(arq.read_text(encoding="utf-8"))["dias"] if arq.exists() else {}


def extremos(d):
    """Lista [(datetime, altura, 'alta'|'baixa')] do dia d, com o último de ontem e o primeiro de amanhã
    (para o desenho da curva). Levanta erro se não houver dados do dia."""
    dados = {**_ano(d.year - 1), **_ano(d.year), **_ano(d.year + 1)} if d.month in (1, 12) else _ano(d.year)
    if d.isoformat() not in dados:
        raise LookupError(f"Sem tábua de marés para {d}: importe o PDF da Marinha de {d.year}")
    seq = []
    for k in ((d - timedelta(days=1)).isoformat(), d.isoformat(), (d + timedelta(days=1)).isoformat()):
        for hora, alt in dados.get(k, []):
            seq.append((datetime.fromisoformat(f"{k}T{hora}"), alt))
    seq.sort()
    out = []
    for i, (t, a) in enumerate(seq):
        viz = [seq[j][1] for j in (i - 1, i + 1) if 0 <= j < len(seq)]
        out.append((t, a, "alta" if all(a > v for v in viz) else "baixa"))
    return out


def do_dia(d):
    return [x for x in extremos(d) if x[0].date() == d]


# ---------------- arte ----------------
def _br(alt):
    return f"{alt:.2f}".replace(".", ",") + " m"


def _hora(t):
    return t.strftime("%Hh%M")


def resumo(d):
    """Texto curto para histórico/aviso: 'baixa 08h23 (0,49 m) · alta 14h40 (2,15 m) …'."""
    return " · ".join(f"{tp} {_hora(t)} ({_br(a)})" for t, a, tp in do_dia(d))


def story(d, pasta, arquivo="mares"):
    """Story 1080x1920 da tábua de marés do dia: minimalista, na identidade Casas em Pipa
    (fundo areia liso, uma linha fina de maré, horários em serifa, muito respiro)."""
    from PIL import Image, ImageDraw
    from . import marca as M
    from .renderizar import W, H

    ext = extremos(d)
    hoje = [x for x in ext if x[0].date() == d]
    cor, cor2, fio = M.AZUL, M.TERRACOTA, (225, 216, 204)
    S = 2  # superamostragem: linhas finas e lisas
    img = Image.new("RGB", (W * S, H * S), M.AREIA)
    d_ = ImageDraw.Draw(img)
    x = 110 * S
    larg = W * S - 2 * x

    # cabeçalho
    M.rotulo(d_, x, 250 * S, "Praia da Pipa · Tábua de marés", 24 * S, cor2, peso=600)
    d_.text((x, 300 * S), "Marés de hoje", font=M.serifa(96 * S, 480), fill=M.TINTA)
    d_.text((x, 425 * S), f"{DIAS[d.weekday()].split('-')[0].lower()}, {d.day} de {MESES[d.month - 1].lower()}",
            font=M.serifa(40 * S, 420, True), fill=M.TINTA_2)

    # curva: uma linha fina, sem moldura
    px0, px1, py0, py1 = x, x + larg, 600 * S, 820 * S
    inicio = datetime.combine(d, datetime.min.time())
    amin = min(a for _, a, _ in ext)
    amax = max(a for _, a, _ in ext)

    def nivel(t):
        for (t0, a0, _), (t1, a1, _) in zip(ext, ext[1:]):
            if t0 <= t <= t1:
                f = (t - t0) / (t1 - t0)
                return a0 + (a1 - a0) * (1 - math.cos(math.pi * f)) / 2
        return ext[0][1] if t < ext[0][0] else ext[-1][1]

    def ponto(t, a):
        fx = (t - inicio).total_seconds() / 86400
        return px0 + fx * (px1 - px0), py1 - (a - amin) / (amax - amin) * (py1 - py0)

    d_.line([(px0, py1 + 70 * S), (px1, py1 + 70 * S)], fill=fio, width=2 * S)
    pts = [ponto(inicio + timedelta(minutes=m), nivel(inicio + timedelta(minutes=m))) for m in range(0, 1441, 4)]
    d_.line(pts, fill=cor, width=4 * S, joint="curve")
    fh = M.sans(22 * S, 500)
    for h in (0, 6, 12, 18, 24):
        hx = px0 + h / 24 * (px1 - px0)
        rot = f"{h:02d}h"
        tx = min(max(hx - d_.textlength(rot, font=fh) / 2, px0), px1 - d_.textlength(rot, font=fh))
        d_.text((tx, py1 + 88 * S), rot, font=fh, fill=M.TINTA_2)
    for t, a, tp in hoje:
        X, Y = ponto(t, a)
        r = 9 * S
        d_.ellipse([X - r, Y - r, X + r, Y + r], fill=cor if tp == "alta" else cor2)

    # lista: uma linha por maré, separadas por fios
    y = 1060 * S
    passo = 132 * S
    ftp, fhora, falt = M.sans(24 * S, 600), M.serifa(80 * S, 440), M.sans(34 * S, 500)
    d_.line([(x, y), (x + larg, y)], fill=fio, width=2 * S)
    for t, a, tp in hoje:
        c = cor if tp == "alta" else cor2
        meio = y + passo / 2
        M.rotulo(d_, x, meio - 14 * S, tp, 24 * S, c, peso=600)
        hora = _hora(t)
        d_.text((x + 230 * S, meio - 52 * S), hora, font=fhora, fill=M.TINTA)
        alt = _br(a)
        d_.text((x + larg - d_.textlength(alt, font=falt), meio - 20 * S), alt, font=falt, fill=M.TINTA_2)
        y += passo
        d_.line([(x, y), (x + larg, y)], fill=fio, width=2 * S)

    # rodapé discreto
    d_.text((x, y + 70 * S), "Baía dos Golfinhos pela areia: só na maré baixa.", font=M.serifa(34 * S, 420, True),
            fill=M.TINTA)
    d_.text((x, 1760 * S), "Fonte: Marinha do Brasil · Porto de Natal", font=M.sans(20 * S, 500), fill=M.TINTA_2)
    img = img.resize((W, H), Image.LANCZOS).convert("RGBA")
    img.alpha_composite(M.simbolo(56, M.TERRACOTA, M.AREIA), (W - 110 - 56, 1742))
    img = img.convert("RGB")
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    img.save(pasta / f"{arquivo}.jpg", quality=93)
    return {"arquivo": f"{arquivo}.jpg", "video": False}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    acao = sys.argv[1] if len(sys.argv) > 1 else "hoje"
    if acao == "importar":
        destino, n = importar(sys.argv[2])
        print(f"{n} dias gravados em {destino.relative_to(RAIZ)}")
    elif acao == "previa":  # miniatura para a programação do dia
        from PIL import Image
        d = agora().date()
        pasta = RAIZ / "relatorios" / "previas" / d.isoformat()
        story(d, pasta, "mares")
        im = Image.open(pasta / "mares.jpg")
        im.thumbnail((540, 960))
        im.save(pasta / "mares.jpg", quality=82)
        print(pasta / "mares.jpg")
    elif acao == "story":
        d = date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else agora().date()
        print(story(d, RAIZ / "saida-mares"))
    else:
        d = date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else agora().date()
        print(d, "·", resumo(d))


if __name__ == "__main__":
    main()
