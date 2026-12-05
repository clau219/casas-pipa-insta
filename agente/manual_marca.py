# -*- coding: utf-8 -*-
"""Gera marca/manual.png (painel da identidade) e marca/exemplos/*.jpg.

    python -m agente.manual_marca
"""
from pathlib import Path

from PIL import Image, ImageDraw

from . import marca as M
from . import renderizar as R
from .config import RAIZ

PASTA = RAIZ / "marca"


def painel():
    Wd, Hd = 2400, 4150
    img = Image.new("RGBA", (Wd, Hd), M.AREIA + (255,))
    d = ImageDraw.Draw(img)
    X = 140

    # cabeçalho
    img.alpha_composite(M.cobogo(Wd, 300, 150, M.TERRACOTA, M.AREIA), (0, 0))
    img.alpha_composite(M.degrade(Wd, 300, 0, 300, 255, M.AREIA), (0, 0))
    M.rotulo(d, X, 330, "MANUAL DE IDENTIDADE  ·  INSTAGRAM", 30, M.TERRACOTA)
    M.texto_rico(d, X, 390, "Casas em *Pipa* — modernismo tropical", 1900, 120, M.TINTA, M.TERRACOTA, peso=480)
    M.texto_rico(d, X, 560, "Cobogó, cor forte e luz do fim de tarde: a marca nasce da arquitetura das próprias casas.",
                 1900, 54, M.TINTA_2, peso=400)

    # logo
    y = 760
    M.rotulo(d, X, y, "ASSINATURA", 26, M.TINTA_2)
    M.assinatura(img, X, y + 60, 150)
    img.alpha_composite(M.simbolo(150, M.TERRACOTA, M.AREIA), (X + 1150, y + 60))
    img.alpha_composite(M.simbolo(150, M.OCRE, M.AREIA), (X + 1340, y + 60))
    img.alpha_composite(M.simbolo(150, M.AZUL, M.AREIA), (X + 1530, y + 60))
    tile = Image.new("RGBA", (150, 150), M.TINTA + (255,))
    tile.alpha_composite(M.simbolo(150, M.TINTA, M.AREIA))
    img.alpha_composite(tile, (X + 1720, y + 60))

    # cores
    y = 1060
    M.rotulo(d, X, y, "CORES", 26, M.TINTA_2)
    cores = [("Terracota", M.TERRACOTA, "cor-mãe · Casa Terracota"), ("Ocre", M.OCRE, "Casa Frida"),
             ("Azul Pipa", M.AZUL, "Casa Azul"), ("Areia", M.AREIA, "fundo, cartões"),
             ("Tinta", M.TINTA, "texto")]
    for i, (nome, cor, uso) in enumerate(cores):
        x = X + i * 425
        d.rounded_rectangle([x, y + 60, x + 390, y + 300], radius=28, fill=cor, outline=M.AREIA_2, width=3)
        d.text((x, y + 320), nome, font=M.serifa(48, 520), fill=M.TINTA)
        d.text((x, y + 380), "#%02X%02X%02X" % cor, font=M.sans(28, 600), fill=M.TINTA_2)
        d.text((x, y + 420), uso, font=M.sans(28, 450), fill=M.TINTA_2)

    # tipografia
    y = 1580
    M.rotulo(d, X, y, "TIPOGRAFIA", 26, M.TINTA_2)
    M.texto_rico(d, X, y + 60, "Fraunces — títulos, *ênfase* em itálico", 1350, 84, M.TINTA, M.TERRACOTA)
    d.text((X, y + 260), "Inter — rótulos, contador, apoio", font=M.sans(52, 500), fill=M.TINTA)
    M.rotulo(d, X, y + 350, "PRAIA DA PIPA · RN", 30, M.TERRACOTA)
    M.selo(d, X + 520, y + 335, "CASA FRIDA", M.OCRE, 28)
    M.selo(d, X + 860, y + 335, "CASA AZUL", M.AZUL, 28)

    # cobogó
    M.rotulo(d, X + 1500, y, "GRAFISMO: COBOGÓ", 26, M.TINTA_2)
    img.alpha_composite(M.cobogo(620, 300, 100, M.TERRACOTA, M.AREIA), (X + 1500, y + 60))
    img.alpha_composite(M.cobogo(620, 100, 100, M.AZUL, M.AREIA), (X + 1500, y + 380))

    # aplicações
    y = 2080
    M.rotulo(d, X, y, "APLICAÇÕES", 26, M.TINTA_2)
    ex = PASTA / "exemplos"
    linhas = [["reels-capa.jpg", "reels-cena.jpg", "reels-final.jpg", "story.jpg"],
              ["carrossel-capa.jpg", "carrossel-slide.jpg", "carrossel-final.jpg"]]
    yy = y + 60
    for linha in linhas:
        x = X
        for nome in linha:
            p = Image.open(ex / nome).convert("RGBA")
            h = 860
            w = int(p.width * h / p.height)
            M.colar_com_sombra(img, M.cartao_foto(p, w, h, 22), x, yy, 18, 60)
            x += w + 40
        yy += 860 + 60
    img.convert("RGB").save(PASTA / "manual.png", optimize=True)


def exemplos():
    ex = PASTA / "exemplos"
    ex.mkdir(parents=True, exist_ok=True)
    cenas = [{"midia": "frida-piscina.jpg", "texto": "", "segundos": 2.5}]
    R.capa_reels(cenas, "Réveillon em *Pipa*: qual casa combina com você?", ex / "reels-capa.jpg")
    b = R.fundo_foto_cheia(R.abrir_foto("terracota-varanda-gourmet.jpg"), 1).convert("RGBA")
    b.alpha_composite(R.legenda_sobre_foto("Varanda gourmet de frente para a *piscina*", "casa-terracota"))
    b.convert("RGB").save(ex / "reels-cena.jpg", quality=92)
    R.cartela_final().save(ex / "reels-final.jpg", quality=92)
    R.slide_capa("terracota-cobogo.jpg", "5 motivos para trocar o hotel por uma *casa*", ex / "carrossel-capa.jpg", M.TERRACOTA)
    R.slide_interno("azul-piscina.jpg", "Piscina privativa só para o *seu grupo*", ex / "carrossel-slide.jpg", 2, 6)
    R.slide_final(ex / "carrossel-final.jpg")
    R.story("frida-suite-king.jpg", "Bom dia de Pipa! A cama *king* está esperando", ex)


def perfil():
    """Foto de perfil 1080x1080: símbolo terracota centralizado sobre areia (o Instagram recorta em círculo)."""
    img = Image.new("RGBA", (1080, 1080), M.AREIA + (255,))
    img.alpha_composite(M.simbolo(560, M.TERRACOTA, M.AREIA), (260, 260))
    img.convert("RGB").save(PASTA / "perfil.png")


if __name__ == "__main__":
    perfil()
    exemplos()
    painel()
    print(f"ok: {PASTA / 'manual.png'}")
