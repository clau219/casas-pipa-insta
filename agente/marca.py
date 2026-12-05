# -*- coding: utf-8 -*-
"""Identidade visual "Casas em Pipa" — modernismo tropical.

Tudo que é desenhado (cores, fontes, logo, cobogó, textos) sai daqui, para que Reels,
carrosséis, stories e o manual da marca fiquem sempre iguais. Ver marca/MANUAL.md.
"""
import math
import re

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from .config import FONTES

# ---------------- cores ----------------
AREIA = (250, 246, 240)       # fundo "papel"
AREIA_2 = (241, 232, 220)     # areia mais funda (cartões, cobogó suave)
TINTA = (35, 26, 21)          # texto principal
TINTA_2 = (106, 92, 82)       # texto secundário
TERRACOTA = (176, 74, 38)     # cor-mãe da marca
TERRACOTA_ESC = (140, 58, 29)
OCRE = (201, 138, 27)         # Casa Frida (amarelo dos móveis, sol)
AZUL = (42, 101, 133)         # Casa Azul (fachada, piscina)
BRANCO = (255, 255, 255)

CASAS = {
    "casa-terracota": {"nome": "Casa Terracota", "cor": TERRACOTA},
    "casa-frida": {"nome": "Casa Frida", "cor": OCRE, "texto": (150, 98, 12)},
    "casa-azul": {"nome": "Casa Azul", "cor": AZUL},
}
MARCA = "Casas em Pipa"
LOCAL = "PRAIA DA PIPA · RN"
ARROBA = "@casafridapipa"
WHATSAPP = "(84) 99111-8864"


def casa_da_midia(nome):
    """terracota-piscina.jpg -> casa-terracota (pelo prefixo do arquivo)."""
    pref = (nome or "").split("-")[0].lower()
    chave = f"casa-{pref}"
    return chave if chave in CASAS else ""


def cor_da_casa(chave, padrao=TERRACOTA):
    return CASAS.get(chave, {}).get("cor", padrao)


def cor_texto_da_casa(chave, padrao=TERRACOTA):
    """Versão da cor com contraste suficiente para texto sobre areia."""
    return CASAS.get(chave, {}).get("texto", cor_da_casa(chave, padrao))


# ---------------- fontes ----------------
_cache = {}


def _var(arquivo, tamanho, eixos):
    chave = (arquivo, tamanho, tuple(eixos))
    if chave not in _cache:
        f = ImageFont.truetype(str(FONTES / arquivo), tamanho)
        try:
            f.set_variation_by_axes(list(eixos))
        except (OSError, ValueError):
            pass
        _cache[chave] = f
    return _cache[chave]


def serifa(tamanho, peso=520, italico=False):
    """Fraunces (títulos). Eixos: opsz, wght, SOFT, WONK."""
    arq = "Fraunces-Italic[SOFT,WONK,opsz,wght].ttf" if italico else "Fraunces[SOFT,WONK,opsz,wght].ttf"
    return _var(arq, tamanho, [min(144, max(9, tamanho)), peso, 50, 0])


def sans(tamanho, peso=600):
    """Inter (rótulos, apoio)."""
    return _var("Inter[opsz,wght].ttf", tamanho, [min(32, max(14, tamanho)), peso])


# ---------------- texto ----------------
def sem_emoji(texto):
    limpo = "".join(ch for ch in (texto or "") if ord(ch) < 0x2190 or ch in "→←")
    return " ".join(limpo.split())


NBSP = " "  # espaço que não quebra linha


def _tokens(texto):
    """'Réveillon em *Pipa*:' -> [('Réveillon',F,F), ('em',F,F), ('Pipa',T,F), (':',F,True)]
    O terceiro campo diz se o pedaço gruda no anterior (sem espaço entre eles)."""
    texto = sem_emoji(texto)
    texto = re.sub(r"(\(\d{2}\))\s+(?=\d)", lambda m: m.group(1) + NBSP, texto)  # telefone nunca quebra
    saida = []
    for m in re.finditer(r"\*([^*]+)\*|([^*]+)", texto):
        enf = m.group(1) is not None
        trecho = m.group(1) or m.group(2)
        inicio = m.start()
        antes_espaco = inicio == 0 or texto[inicio - 1].isspace()
        palavras = [w.replace(NBSP, " ") for w in re.split(r"[ \t\r\n]+", trecho) if w]
        for j, palavra in enumerate(palavras):
            colado = j == 0 and bool(saida) and not antes_espaco and not trecho[0].isspace()
            saida.append((palavra, enf, colado))
    return saida


def sem_marcacao(texto):
    return sem_emoji(texto).replace("*", "")


def texto_rico(d, x, y, texto, largura, tamanho, cor, cor_enfase=None, alinhar="esq",
               peso=520, entrelinha=1.08, desenhar=True, max_linhas=5):
    """Fraunces com *ênfase* em itálico colorido. Devolve a altura usada."""
    reg, ita = serifa(tamanho, peso), serifa(tamanho, peso, True)
    esp = d.textlength(" ", font=reg)
    linhas, atual, w_atual = [], [], 0
    for palavra, enf, colado in _tokens(texto):
        f = ita if enf else reg
        w = d.textlength(palavra, font=f)
        if colado and atual:              # pontuação grudada na palavra anterior ("*Pipa*:")
            p, e, pw, colas = atual[-1]
            atual[-1] = (p, e, pw, colas + [(palavra, enf, w)])
            w_atual += w
            continue
        if atual and w_atual + esp + w > largura:
            linhas.append((atual, w_atual))
            atual, w_atual = [], 0
        w_atual += (esp if atual else 0) + w
        atual.append((palavra, enf, w, []))
    if atual:
        linhas.append((atual, w_atual))
    linhas = linhas[:max_linhas]
    alt = int(tamanho * entrelinha)
    if desenhar:
        for i, (pals, wl) in enumerate(linhas):
            cx = x + {"esq": 0, "centro": (largura - wl) / 2, "dir": largura - wl}[alinhar]
            for palavra, enf, w, cola in pals:
                d.text((cx, y + i * alt), palavra, font=ita if enf else reg,
                       fill=(cor_enfase or cor) if enf else cor)
                cx += w
                for cp, ce, cw in cola:
                    d.text((cx, y + i * alt), cp, font=ita if ce else reg,
                           fill=(cor_enfase or cor) if ce else cor)
                    cx += cw
                cx += esp
    return alt * len(linhas) + int(tamanho * 0.18)


def rotulo(d, x, y, texto, tamanho=28, cor=TERRACOTA, espacamento=0.16, peso=650, desenhar=True):
    """Caixa-alta espaçada (eyebrow). Devolve a largura."""
    f = sans(tamanho, peso)
    cx = x
    for ch in texto.upper():
        if desenhar:
            d.text((cx, y), ch, font=f, fill=cor)
        cx += d.textlength(ch, font=f) + tamanho * espacamento
    return cx - x - tamanho * espacamento


def selo(d, x, y, texto, cor, tamanho=26, cor_texto=BRANCO):
    """Pílula colorida com o nome da casa. Devolve (largura, altura)."""
    w = rotulo(d, 0, 0, texto, tamanho, desenhar=False)
    pad_x, alt = int(tamanho * 0.9), int(tamanho * 2.0)
    d.rounded_rectangle([x, y, x + w + 2 * pad_x, y + alt], radius=alt // 2, fill=cor)
    rotulo(d, x + pad_x, y + (alt - tamanho * 1.2) / 2, texto, tamanho, cor_texto)
    return w + 2 * pad_x, alt


# ---------------- grafismos ----------------
def cobogo(w, h, modulo=120, cor=TERRACOTA, fundo=None, margem=0.0):
    """Padrão de cobogó (o tijolo vazado das casas): quadrado com círculo vazado e quartos de
    círculo nos cantos. Devolve RGBA."""
    s = 4  # superamostragem para bordas lisas
    m = modulo * s
    tile = Image.new("RGBA", (m, m), fundo + (255,) if fundo else (0, 0, 0, 0))
    td = ImageDraw.Draw(tile)
    g = int(m * 0.035)
    td.rounded_rectangle([g, g, m - g, m - g], radius=int(m * 0.06), fill=cor + (255,))
    furo = fundo + (255,) if fundo else (0, 0, 0, 0)
    r = m * 0.30
    td.ellipse([m / 2 - r, m / 2 - r, m / 2 + r, m / 2 + r], fill=furo)
    q = m * 0.17
    for cx, cy in ((0, 0), (m, 0), (0, m), (m, m)):
        td.ellipse([cx - q, cy - q, cx + q, cy + q], fill=furo)
    tile = tile.resize((modulo, modulo), Image.LANCZOS)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for yy in range(0, h, modulo):
        for xx in range(0, w, modulo):
            img.alpha_composite(tile, (xx, yy))
    return img


def onda(d, x, y, largura, cor, amplitude=8, periodo=60, espessura=4):
    pts = [(x + i, y + amplitude * math.sin(2 * math.pi * i / periodo)) for i in range(0, int(largura) + 1, 2)]
    d.line(pts, fill=cor, width=espessura, joint="curve")


def simbolo(tam, cor=TERRACOTA, fundo=AREIA):
    """O símbolo do site (casa + ondas) redesenhado em alta resolução."""
    s = 8
    S = tam * s
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    k = S / 64
    d.rounded_rectangle([0, 0, S, S], radius=16 * k, fill=cor)
    d.polygon([(14 * k, 33 * k), (32 * k, 17 * k), (50 * k, 33 * k), (50 * k, 48 * k), (14 * k, 48 * k)], fill=fundo)
    d.rounded_rectangle([27 * k, 35 * k, 37 * k, 48 * k], radius=1 * k, fill=cor)
    pts = [((14 + i * 0.25) * k, (52 - 1.5 + 1.5 * math.cos(2 * math.pi * (i * 0.25) / 9)) * k) for i in range(0, 145)]
    d.line(pts, fill=fundo, width=int(3 * k), joint="curve")
    return img.resize((tam, tam), Image.LANCZOS)


def assinatura(img, x, y, tam=64, cor_texto=TINTA, cor=TERRACOTA, fundo_simbolo=AREIA, mostrar_nome=True):
    """Símbolo + 'Casas em Pipa' (Pipa em itálico). Devolve a largura."""
    img.alpha_composite(simbolo(tam, cor, fundo_simbolo), (int(x), int(y)))
    if not mostrar_nome:
        return tam
    d = ImageDraw.Draw(img)
    f, fi = serifa(int(tam * 0.62), 560), serifa(int(tam * 0.62), 560, True)
    tx = x + tam + tam * 0.28
    ty = y + tam * 0.14
    d.text((tx, ty), "Casas em ", font=f, fill=cor_texto)
    tx += d.textlength("Casas em ", font=f)
    d.text((tx, ty), "Pipa", font=fi, fill=cor if cor_texto == TINTA else cor_texto)
    return tx + d.textlength("Pipa", font=fi) - x


# ---------------- fotos ----------------
def tratar_foto(img):
    """Tratamento de cor da marca: um pouco mais de contraste e cor, luz quente."""
    img = ImageOps.exif_transpose(img).convert("RGB")
    img = ImageEnhance.Contrast(img).enhance(1.05)
    img = ImageEnhance.Color(img).enhance(1.08)
    r, g, b = img.split()
    r = r.point(lambda v: min(255, int(v * 1.025 + 2)))
    b = b.point(lambda v: int(v * 0.975))
    return Image.merge("RGB", (r, g, b))


def recortar(img, w, h, centro=(0.5, 0.5)):
    return ImageOps.fit(img, (w, h), Image.LANCZOS, centering=centro)


def eh_paisagem(img):
    return img.width / img.height > 1.05


def degrade(w, h, y0, y1, alfa_max=170, cor=(20, 14, 10), topo=False):
    """Escurecimento suave para o texto respirar sobre a foto."""
    camada = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = Image.new("L", (1, h), 0)
    for y in range(h):
        t = (y - y0) / max(1, (y1 - y0))
        t = 1 - t if topo else t
        t = max(0.0, min(1.0, t))
        px.putpixel((0, y), int(alfa_max * (t ** 1.6)))
    camada.putalpha(px.resize((w, h)))
    base = Image.new("RGBA", (w, h), cor + (0,))
    base.putalpha(camada.getchannel("A"))
    return base


def texto_com_sombra(w, h, desenhar, raio=14, alfa=150):
    """Desenha numa camada própria e põe uma sombra difusa por trás (leitura sobre foto clara)."""
    camada = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    desenhar(ImageDraw.Draw(camada))
    a = camada.getchannel("A").filter(ImageFilter.GaussianBlur(raio)).point(lambda v: min(255, v * alfa // 255 * 2))
    out = Image.new("RGBA", (w, h), (20, 14, 10, 0))
    out.putalpha(a)
    out.alpha_composite(camada)
    return out


def sombra(img_rgba, raio=24, alfa=90, deslocar=(0, 10)):
    a = img_rgba.getchannel("A").filter(ImageFilter.GaussianBlur(raio))
    s = Image.new("RGBA", img_rgba.size, (35, 26, 21, 0))
    s.putalpha(a.point(lambda v: v * alfa // 255))
    out = Image.new("RGBA", img_rgba.size, (0, 0, 0, 0))
    out.alpha_composite(s, deslocar)
    return out


def cartao_foto(foto, w, h, raio=34):
    """Foto com cantos arredondados (RGBA)."""
    f = recortar(foto, w, h).convert("RGBA")
    m = Image.new("L", (w * 3, h * 3), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * 3, h * 3], radius=raio * 3, fill=255)
    f.putalpha(m.resize((w, h), Image.LANCZOS))
    return f


def colar_com_sombra(base, peca, x, y, raio=26, alfa=70):
    pad = raio * 3
    tela = Image.new("RGBA", (peca.width + 2 * pad, peca.height + 2 * pad), (0, 0, 0, 0))
    tela.alpha_composite(peca, (pad, pad))
    base.alpha_composite(sombra(tela, raio, alfa), (int(x - pad), int(y - pad)))
    base.alpha_composite(peca, (int(x), int(y)))
