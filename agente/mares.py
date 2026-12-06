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
    """Story 1080x1920 da tábua de marés do dia, na identidade Casas em Pipa."""
    from PIL import Image, ImageDraw
    from . import marca as M
    from .renderizar import MARGEM, W, H

    ext = extremos(d)
    hoje = [x for x in ext if x[0].date() == d]
    cor, cor2 = M.AZUL, M.TERRACOTA
    img = Image.new("RGBA", (W, H), M.AREIA + (255,))
    img.alpha_composite(M.cobogo(W, H, 150, M.AREIA_2, M.AREIA))
    img.alpha_composite(Image.new("RGBA", (W, H), M.AREIA + (170,)))
    faixa = int(H * 0.15)
    img.alpha_composite(M.cobogo(W, faixa, 120, cor, M.AREIA), (0, 0))
    img.alpha_composite(M.degrade(W, faixa, 0, faixa, 255, M.AREIA), (0, 0))
    img.alpha_composite(M.simbolo(76, M.TERRACOTA, M.AREIA), (70, 190))
    d_ = ImageDraw.Draw(img)
    x = MARGEM
    M.rotulo(d_, x, 330, "Tábua de marés · Praia da Pipa", 27, cor)
    M.texto_rico(d_, x, 380, "Marés de *hoje*", W - 2 * x, 118, M.TINTA, cor, max_linhas=1)
    d_.text((x, 530), f"{DIAS[d.weekday()]}, {d.day} de {MESES[d.month - 1].lower()}", font=M.sans(40, 560),
            fill=M.TINTA_2)

    # curva do dia (interpolação cosseno entre os extremos: o formato real da maré)
    cx0, cy0, cw, ch = 70, 620, W - 140, 380
    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(card).rounded_rectangle([0, 0, cw - 1, ch - 1], radius=34, fill=M.BRANCO + (235,))
    M.colar_com_sombra(img, card, cx0, cy0, 26, 60)
    d_ = ImageDraw.Draw(img)
    px0, px1, py0, py1 = cx0 + 50, cx0 + cw - 50, cy0 + 70, cy0 + ch - 70
    inicio = datetime.combine(d, datetime.min.time())
    amin = min(a for _, a, _ in ext) - 0.1
    amax = max(a for _, a, _ in ext) + 0.1

    def nivel(t):
        for (t0, a0, _), (t1, a1, _) in zip(ext, ext[1:]):
            if t0 <= t <= t1:
                f = (t - t0) / (t1 - t0)
                return a0 + (a1 - a0) * (1 - math.cos(math.pi * f)) / 2
        return ext[0][1] if t < ext[0][0] else ext[-1][1]

    def ponto(t, a):
        fx = (t - inicio).total_seconds() / 86400
        return px0 + fx * (px1 - px0), py1 - (a - amin) / (amax - amin) * (py1 - py0)

    pts = [ponto(inicio + timedelta(minutes=m), nivel(inicio + timedelta(minutes=m))) for m in range(0, 1441, 6)]
    area = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(area).polygon(pts + [(px1, py1 + 20), (px0, py1 + 20)], fill=cor + (40,))
    img.alpha_composite(area)
    d_ = ImageDraw.Draw(img)
    d_.line(pts, fill=cor, width=7, joint="curve")
    fh = M.sans(24, 600)
    for h in (0, 6, 12, 18, 24):
        hx = px0 + h / 24 * (px1 - px0)
        rot = f"{h:02d}h" if h < 24 else "24h"
        d_.text((hx - d_.textlength(rot, font=fh) / 2, py1 + 30), rot, font=fh, fill=M.TINTA_2)
    for t, a, tp in hoje:
        X, Y = ponto(t, a)
        c = cor if tp == "alta" else cor2
        d_.ellipse([X - 13, Y - 13, X + 13, Y + 13], fill=M.BRANCO, outline=c, width=6)
        lab = _hora(t)
        f = M.sans(26, 700)
        ly = Y - 52 if tp == "alta" else Y + 22
        d_.text((min(max(X - d_.textlength(lab, font=f) / 2, cx0 + 20), cx0 + cw - 20 - d_.textlength(lab, font=f)), ly),
                lab, font=f, fill=c)

    # lista
    y = 1050
    fhora, falt = M.serifa(88, 560), M.sans(44, 560)
    for t, a, tp in hoje:
        c = cor if tp == "alta" else cor2
        M.selo(d_, x, y + 26, "maré alta" if tp == "alta" else "maré baixa", c, 26)
        d_.text((x + 330, y), _hora(t), font=fhora, fill=M.TINTA)
        d_.text((W - x - d_.textlength(_br(a), font=falt), y + 28), _br(a), font=falt, fill=M.TINTA_2)
        y += 118
    M.onda(d_, x, y + 10, 140, cor, 6, 50, 5)
    M.texto_rico(d_, x, y + 50, "Baía dos Golfinhos pela areia? Só na maré *baixa*.", W - 2 * x, 46, M.TINTA, cor2,
                 max_linhas=2)
    d_.text((x, 1700), f"Fonte: {FONTE} (referência para Pipa)", font=M.sans(24, 500), fill=M.TINTA_2)
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(pasta / f"{arquivo}.jpg", quality=93)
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
