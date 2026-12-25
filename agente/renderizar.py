# -*- coding: utf-8 -*-
"""Transforma o plano do dia em peças com a identidade "Casas em Pipa" (ver agente/marca.py).

- Reels 1080x1920: capa com painel areia + gancho em Fraunces e faixa de cobogó na cor da casa;
  cenas com zoom lento, selo da casa e legenda que sobe suave; fotos horizontais viram "cartão";
  transições em fade; cartela final com marca e WhatsApp.
- Carrossel 1080x1350: capa editorial, slides com cartão de legenda e contador, slide final de reserva.
- Story 1080x1920: foto + cartão areia com o texto.
- FEED "REELS DE UM TEMA" (escolha do anfitrião, 07/12/2026): Reels com fotos/vídeos de UM tema em tela
  cheia, movimento lento e música; UMA frase (o gancho) só na capa/1ª cena, sobre a foto; as outras cenas sem
  texto; sem cartela final. Carrossel e foto (se usados) = imagens limpas em 4:5. Só o crédito obrigatório de
  imagem de banco aparece (pílula discreta). Dicas e chamadas ficam na legenda e nos stories.
"""
import random
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

from . import marca as M
from . import terceiros as T
from .config import FOTOS, MUSICA, VIDEOS

FPS = 30
W, H = 1080, 1920          # Reels / Story
FW, FH = 1080, 1350        # feed 4:5
MARGEM = 90
TRANSICAO = 0.35
FINAL_SEG = 2.8


# ---------------- utilidades ----------------
def ffmpeg_exe():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def rodar(args):
    r = subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", *map(str, args)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg falhou: {r.stderr[-1500:]}")


def eh_video(nome):
    return Path(nome).suffix.lower() in (".mp4", ".mov", ".m4v")


def caminho(nome):
    if (T.PASTA / nome).is_file():
        return T.PASTA / nome
    return (VIDEOS if eh_video(nome) else FOTOS) / nome


def abrir_foto(nome, tmp=None):
    """Foto tratada (RGB). Para vídeo, usa um quadro do início."""
    if eh_video(nome):
        q = Path(tmp or tempfile.mkdtemp()) / "quadro.jpg"
        rodar(["-ss", 0.8, "-i", caminho(nome), "-frames:v", 1, q])
        return M.tratar_foto(Image.open(q))
    return M.tratar_foto(Image.open(caminho(nome)))


def vazio(w=W, h=H):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def desenhar_credito(img, autor, x=MARGEM, y=1560, escala=1):
    """Pílula discreta 'Vídeo: @autor' (crédito do criador que autorizou)."""
    if not autor:
        return img
    s = escala
    d = ImageDraw.Draw(img)
    f = M.sans(26 * s, 600)
    t = f"Imagens: {autor}"
    tw = d.textlength(t, font=f)
    pill = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(pill).rounded_rectangle([x, y, x + tw + 44 * s, y + 52 * s], radius=26 * s, fill=(20, 14, 10, 150))
    img.alpha_composite(pill)
    ImageDraw.Draw(img).text((x + 22 * s, y + 11 * s), t, font=f, fill=M.BRANCO)
    return img


def _ov_credito(ov_path, autor, tmp, i):
    if not autor:
        return ov_path
    base = Image.open(ov_path).convert("RGBA") if ov_path else vazio()
    destino = Path(tmp) / f"ovc{i}.png"
    desenhar_credito(base, autor).save(destino)
    return destino


# ---------------- cartão tipográfico (conteúdo de Pipa, sem foto) ----------------
CARTAO = "cartao"


def eh_cartao(nome):
    return (nome or "").lower().startswith(CARTAO)


def fundo_tipografico(texto, w=W, h=H, rotulo=M.LOCAL, cor=M.TERRACOTA, escala=1, tam=None, rodape=True):
    """Papel areia, cobogó suave, faixa de cobogó na cor no topo e o texto grande em Fraunces."""
    s = escala
    img = Image.new("RGBA", (w * s, h * s), M.AREIA + (255,))
    img.alpha_composite(M.cobogo(w * s, h * s, 150 * s, M.AREIA_2, M.AREIA))
    img.alpha_composite(Image.new("RGBA", (w * s, h * s), M.AREIA + (170,)))
    faixa = int(h * s * 0.15)
    img.alpha_composite(M.cobogo(w * s, faixa, 120 * s, cor, M.AREIA), (0, 0))
    img.alpha_composite(M.degrade(w * s, faixa, 0, faixa, 255, M.AREIA), (0, 0))
    d = ImageDraw.Draw(img)
    x, larg = MARGEM * s, (w - 2 * MARGEM) * s
    texto = M.sem_emoji(texto)
    tam = (tam or (108 if h > 1500 else 92)) * s
    alt = M.texto_rico(d, 0, 0, texto, larg, tam, M.TINTA, desenhar=False, max_linhas=7)
    while alt > h * s * 0.55 and tam > 56 * s:
        tam -= 6 * s
        alt = M.texto_rico(d, 0, 0, texto, larg, tam, M.TINTA, desenhar=False, max_linhas=7)
    y = max(faixa + 120 * s, (h * s - alt) // 2)
    M.rotulo(d, x, y - 80 * s, rotulo, 27 * s, cor)
    M.texto_rico(d, x, y, texto, larg, tam, M.TINTA, cor, max_linhas=7)
    M.onda(d, x, y + alt + 40 * s, 140 * s, cor, 8 * s, 60 * s, 5 * s)
    if rodape:
        M.assinatura(img, x, h * s - 150 * s, 54 * s)
    return img.convert("RGB")


# ---------------- camadas do Reels ----------------
def painel_gancho(gancho, cor, w=W, cor_txt=None):
    """Painel areia no topo com o gancho. Devolve (RGBA w x H, altura do painel)."""
    cor_txt = cor_txt or cor
    ov = vazio(w)
    d = ImageDraw.Draw(ov)
    topo = 270                       # abaixo da interface do Instagram e dentro do recorte 3:4 da grade
    alt_g = M.texto_rico(d, 0, 0, gancho, w - 2 * MARGEM, 94, M.TINTA, desenhar=False, max_linhas=4)
    faixa = 72
    ph = topo + 46 + 26 + alt_g + 40
    d.rectangle([0, 0, w, ph], fill=M.AREIA + (255,))
    M.rotulo(d, MARGEM, topo, M.LOCAL, 27, cor_txt)
    M.texto_rico(d, MARGEM, topo + 46 + 26, gancho, w - 2 * MARGEM, 94, M.TINTA, cor_txt, max_linhas=4)
    ov.alpha_composite(M.cobogo(w, faixa, faixa, cor, M.AREIA), (0, ph))
    return ov, ph + faixa


def gancho_sobre_foto(gancho, casa):
    """Capa A (escolha do anfitrião, 25/12/2026): foto em tela cheia e a frase grande embaixo, com sombra leve.
    Tudo fica dentro do recorte 3:4 da grade (y de 240 a 1680)."""
    ov = M.degrade(W, H, 880, 1560, 185)
    larg, base = W - 2 * MARGEM, 1440
    alt = M.texto_rico(ImageDraw.Draw(ov), 0, 0, gancho, larg, 122, M.BRANCO, desenhar=False, max_linhas=4)
    y = base - alt
    ov.alpha_composite(M.texto_com_sombra(W, H, lambda dd: M.texto_rico(dd, MARGEM, y, gancho, larg, 122, M.BRANCO,
                                                                        M.AREIA, max_linhas=4), raio=22, alfa=110))
    d = ImageDraw.Draw(ov)
    if casa:
        M.selo(d, MARGEM, y - 88, M.CASAS[casa]["nome"], M.cor_da_casa(casa), 28)
    M.rotulo(d, MARGEM, base + 28, M.LOCAL, 29, M.AREIA)
    return ov


def legenda_sobre_foto(texto, casa, w=W):
    """Selo da casa + legenda branca, alinhada à esquerda, acima da área dos botões."""
    ov = vazio(w)
    d = ImageDraw.Draw(ov)
    texto = M.sem_emoji(texto)
    larg = w - MARGEM - 170
    alt_t = M.texto_rico(d, 0, 0, texto, larg, 76, M.BRANCO, desenhar=False, max_linhas=3) if texto else 0
    base = 1470
    y = base - alt_t
    if texto:
        ov = M.texto_com_sombra(w, H, lambda dd: M.texto_rico(dd, MARGEM, y, texto, larg, 76, M.BRANCO, M.AREIA, max_linhas=3))
        d = ImageDraw.Draw(ov)
    if casa:
        M.selo(d, MARGEM, y - 76, M.CASAS[casa]["nome"], M.cor_da_casa(casa), 25)
    return ov


def fundo_foto_cheia(foto, escala=2, w=W, h=H):
    """Foto em tela cheia (2x para o zoom ficar liso) com degradê embaixo para a legenda."""
    big = M.recortar(foto, w * escala, h * escala).convert("RGBA")
    big.alpha_composite(M.degrade(w * escala, h * escala, int(h * escala * 0.38), h * escala, 205))
    return big.convert("RGB")


def fundo_cartao(foto, texto, casa, escala=2):
    """Foto horizontal: cartão arredondado sobre areia com cobogó suave + legenda escura."""
    cor = M.cor_da_casa(casa)
    s = escala
    img = Image.new("RGBA", (W * s, H * s), M.AREIA + (255,))
    pad = M.cobogo(W * s, H * s, 150 * s, M.AREIA_2, M.AREIA)
    img.alpha_composite(pad)
    veu = Image.new("RGBA", (W * s, H * s), M.AREIA + (150,))
    img.alpha_composite(veu)
    cw = 940 * s
    ch = min(int(cw / (foto.width / foto.height)), 760 * s)
    x, y = (W * s - cw) // 2, 430 * s
    M.colar_com_sombra(img, M.cartao_foto(foto, cw, ch, 34 * s), x, y, 30 * s, 80)
    d = ImageDraw.Draw(img)
    ty = y + ch + 70 * s
    if casa:
        _, sh = M.selo(d, x, ty, M.CASAS[casa]["nome"], cor, 25 * s)
        ty += sh + 30 * s
    if texto:
        M.texto_rico(d, x, ty, texto, cw, 74 * s, M.TINTA, M.cor_texto_da_casa(casa), max_linhas=3)
    return img.convert("RGB")


def cartela_final(cor=M.TERRACOTA, w=W, h=H, escala=1):
    s = escala
    img = Image.new("RGBA", (w * s, h * s), M.AREIA + (255,))
    faixa = 560 * s
    img.alpha_composite(M.cobogo(w * s, faixa, 135 * s, cor, M.AREIA), (0, 0))
    img.alpha_composite(M.degrade(w * s, faixa, 0, faixa, 255, M.AREIA), (0, 0))
    d = ImageDraw.Draw(img)
    cx = w * s // 2
    tam = 150 * s
    img.alpha_composite(M.simbolo(tam, M.TERRACOTA, M.AREIA), (cx - tam // 2, 600 * s))
    y = 600 * s + tam + 50 * s
    M.texto_rico(d, 0, y, "Casas em *Pipa*", w * s, 104 * s, M.TINTA, M.TERRACOTA, "centro", 540)
    y += 150 * s
    lw = M.rotulo(d, 0, 0, "CONDOMÍNIO PIPA NATUREZA", 27 * s, desenhar=False)
    M.rotulo(d, (w * s - lw) / 2, y, "CONDOMÍNIO PIPA NATUREZA", 27 * s, M.TINTA_2)
    y += 110 * s
    f = M.sans(40 * s, 650)
    txt = "Reserve direto pelo WhatsApp"
    bw = d.textlength(txt, font=f) + 110 * s
    d.rounded_rectangle([cx - bw / 2, y, cx + bw / 2, y + 108 * s], radius=54 * s, fill=M.TERRACOTA)
    d.text((cx - d.textlength(txt, font=f) / 2, y + 28 * s), txt, font=f, fill=M.BRANCO)
    y += 150 * s
    f2 = M.serifa(66 * s, 500)
    d.text((cx - d.textlength(M.WHATSAPP, font=f2) / 2, y), M.WHATSAPP, font=f2, fill=M.TINTA)
    y += 110 * s
    f3 = M.sans(32 * s, 500)
    t3 = f"link na bio  ·  {M.ARROBA}"
    d.text((cx - d.textlength(t3, font=f3) / 2, y), t3, font=f3, fill=M.TINTA_2)
    return img.convert("RGB")


# ---------------- ffmpeg: partes e montagem ----------------
def _parte_imagem(fundo_png, seg, destino, idx, ov_estatico=None, ov_anim=None):
    frames = int(round(seg * FPS))
    zin = idx % 2 == 0
    z = f"1+0.07*on/{frames}" if zin else f"1.07-0.07*on/{frames}"
    entradas = ["-loop", "1", "-framerate", FPS, "-i", fundo_png]
    filtro = (f"[0:v]zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS},"
              f"setsar=1,format=yuv420p[bg]")
    filtro, entradas = _overlays(filtro, entradas, ov_estatico, ov_anim, seg, 1)
    rodar([*entradas, "-filter_complex", filtro, "-map", "[v]", "-frames:v", frames, "-r", FPS,
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-color_range", "tv", "-preset", "medium", "-crf", "18", "-an", destino])


PAN_ESCALA = 1.5      # folga de resolução para o deslize ficar liso
PAN_VELOCIDADE = 130  # px por segundo na tela


def _parte_deslize(foto, seg, destino, idx, ov_estatico=None):
    """Foto horizontal em tela cheia com a câmera deslizando na lateral (alterna o sentido a cada cena)."""
    jw, jh = int(W * PAN_ESCALA), int(H * PAN_ESCALA)
    img = foto.resize((max(jw, round(foto.width * jh / foto.height)), jh), Image.LANCZOS)
    percurso = min(img.width - jw, int(PAN_VELOCIDADE * seg * PAN_ESCALA))
    esq = (img.width - jw - percurso) // 2
    fundo = Path(destino).with_suffix(".jpg")
    img.crop((esq, 0, esq + jw + percurso, jh)).save(fundo, quality=95, subsampling=0)
    frames = int(round(seg * FPS))
    x = f"{percurso}*n/{frames}" if idx % 2 else f"{percurso}*(1-n/{frames})"
    entradas = ["-loop", "1", "-framerate", FPS, "-i", fundo]
    filtro = f"[0:v]crop={jw}:{jh}:x='{x}':y=0,scale={W}:{H},setsar=1,format=yuv420p[bg]"
    filtro, entradas = _overlays(filtro, entradas, ov_estatico, None, seg, 1)
    rodar([*entradas, "-filter_complex", filtro, "-map", "[v]", "-frames:v", frames, "-r", FPS,
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-color_range", "tv", "-preset", "medium", "-crf", "18", "-an", destino])


def _parte_video(video, seg, destino, ov_estatico=None, ov_anim=None, inicio=0):
    frames = int(round(seg * FPS))
    entradas = ["-ss", inicio, "-t", seg + 0.5, "-i", video]
    filtro = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},"
              f"eq=contrast=1.04:saturation=1.08,setsar=1,format=yuv420p[bg]")
    filtro, entradas = _overlays(filtro, entradas, ov_estatico, ov_anim, seg, 1)
    rodar([*entradas, "-filter_complex", filtro, "-map", "[v]", "-frames:v", frames, "-r", FPS,
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-color_range", "tv", "-preset", "medium", "-crf", "18", "-an", destino])


def _overlays(filtro, entradas, ov_estatico, ov_anim, seg, n):
    atual = "bg"
    if ov_estatico:
        entradas += ["-loop", "1", "-framerate", FPS, "-t", seg + 0.5, "-i", ov_estatico]
        filtro += f";[{n}:v]format=rgba[os];[{atual}][os]overlay=0:0:format=auto[b{n}]"
        atual = f"b{n}"
        n += 1
    if ov_anim:
        # legenda entra com fade e sobe 36 px (0,25 s -> 0,75 s)
        entradas += ["-loop", "1", "-framerate", FPS, "-t", seg + 0.5, "-i", ov_anim]
        filtro += (f";[{n}:v]format=rgba,fade=t=in:st=0.25:d=0.5:alpha=1[oa];"
                   f"[{atual}][oa]overlay=x=0:y='36*pow(max(0,1-max(0,t-0.25)/0.5),2)':format=auto[b{n}]")
        atual = f"b{n}"
    filtro += f";[{atual}]format=yuv420p[v]"
    return filtro, entradas


def _juntar(partes, duracoes, destino):
    """Encadeia as partes com fade e põe o áudio (música ou silêncio)."""
    tmp = Path(destino).parent
    entradas, filtro = [], []
    for p in partes:
        entradas += ["-i", p]
    anterior, acum = "0:v", duracoes[0]
    for k in range(1, len(partes)):
        off = acum - k * TRANSICAO
        filtro.append(f"[{anterior}][{k}:v]xfade=transition=fade:duration={TRANSICAO}:offset={off:.3f}[x{k}]")
        anterior, acum = f"x{k}", acum + duracoes[k]
    total = sum(duracoes) - TRANSICAO * (len(partes) - 1)
    mudo = tmp / "_mudo.mp4"
    if len(partes) > 1:
        rodar([*entradas, "-filter_complex", ";".join(filtro), "-map", f"[{anterior}]", "-r", FPS,
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-color_range", "tv", "-preset", "medium", "-crf", "19", mudo])
    else:
        shutil.copy(partes[0], mudo)
    musicas = [m for m in MUSICA.glob("*") if m.suffix.lower() in (".mp3", ".m4a", ".wav", ".aac")]
    if musicas:
        audio = ["-i", random.choice(musicas)]
        af = f"afade=t=in:d=0.4,afade=t=out:st={max(0, total - 1.5):.2f}:d=1.5"
    else:
        audio = ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]
        af = "anull"
    rodar(["-i", mudo, *audio, "-map", "0:v", "-map", "1:a", "-af", af, "-t", f"{total:.2f}",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart", destino])
    mudo.unlink(missing_ok=True)
    return total


def instantes(cenas):
    """Segundo do vídeo em que cada cena está inteira na tela, antes da transição de saída.
    A cena k entra inteira na soma das durações anteriores e começa a sair TRANSICAO antes do fim."""
    saida, inicio = [], 0.0
    for c in cenas:
        seg = float(c["segundos"])
        saida.append(inicio + 0.75 * (seg - TRANSICAO))
        inicio += seg
    return saida


def reels(cenas, destino, gancho="", com_final=True):
    tmp = Path(tempfile.mkdtemp())
    partes, duracoes = [], []
    casa_principal = next((M.casa_da_midia(c["midia"]) for c in cenas if M.casa_da_midia(c["midia"])), "")
    cor_gancho = M.cor_da_casa(casa_principal)
    for i, c in enumerate(cenas):
        seg = float(c["segundos"]) + (TRANSICAO if i else 0)
        casa = M.casa_da_midia(c["midia"])
        parte = tmp / f"p{i}.mp4"
        ov_e = ov_a = None
        if eh_cartao(c["midia"]):
            fundo = tmp / f"bg{i}.png"
            txt = gancho if (i == 0 and gancho) else c["texto"]
            fundo_tipografico(txt, cor=cor_gancho, escala=2).save(fundo)
            _parte_imagem(fundo, seg, parte, i)
            partes.append(parte)
            duracoes.append(seg)
            continue
        if i == 0 and gancho:
            ov, _ = painel_gancho(gancho, cor_gancho, cor_txt=M.cor_texto_da_casa(casa_principal))
            ov_e = tmp / f"ove{i}.png"
            ov.save(ov_e)
        if eh_video(c["midia"]):
            if not (i == 0 and gancho):
                g = M.degrade(W, H, int(H * 0.38), H, 205)
                ov_e = tmp / f"ove{i}.png"
                g.save(ov_e)
                ov_a = tmp / f"ova{i}.png"
                legenda_sobre_foto(c["texto"], casa).save(ov_a)
            _parte_video(caminho(c["midia"]), seg, parte, _ov_credito(ov_e, T.credito(c["midia"]), tmp, i), ov_a)
        else:
            foto = abrir_foto(c["midia"])
            fundo = tmp / f"bg{i}.png"
            if i == 0 and gancho:
                M.recortar(foto, W * 2, H * 2).save(fundo)
            elif M.eh_paisagem(foto):
                fundo_cartao(foto, c["texto"], casa).save(fundo)
            else:
                fundo_foto_cheia(foto).save(fundo)
                ov_a = tmp / f"ova{i}.png"
                legenda_sobre_foto(c["texto"], casa).save(ov_a)
            _parte_imagem(fundo, seg, parte, i, _ov_credito(ov_e, T.credito(c["midia"]), tmp, i), ov_a)
        partes.append(parte)
        duracoes.append(seg)
    if com_final:
        fundo = tmp / "final.png"
        cartela_final(cor_gancho, escala=2).save(fundo)
        parte = tmp / "pfinal.mp4"
        _parte_imagem(fundo, FINAL_SEG + TRANSICAO, parte, 1)
        partes.append(parte)
        duracoes.append(FINAL_SEG + TRANSICAO)
    _juntar(partes, duracoes, destino)
    shutil.rmtree(tmp, ignore_errors=True)
    return destino


def capa_reels(cenas, gancho, destino):
    """Capa = primeiro quadro (foto + painel). O painel fica dentro do recorte 3:4 da grade."""
    primeira = cenas[0]["midia"]
    casa = next((M.casa_da_midia(c["midia"]) for c in cenas if M.casa_da_midia(c["midia"])), "")
    if eh_cartao(primeira):
        fundo_tipografico(gancho, cor=M.cor_da_casa(casa)).save(destino, quality=93)
        return
    base = M.recortar(abrir_foto(primeira), W, H).convert("RGBA")
    ov, _ = painel_gancho(gancho, M.cor_da_casa(casa), cor_txt=M.cor_texto_da_casa(casa))
    base.alpha_composite(ov)
    desenhar_credito(base, T.credito(primeira))
    base.convert("RGB").save(destino, quality=93)


# ---------------- feed (carrossel / foto) ----------------
def slide_capa(nome_foto, titulo, destino, cor, carrossel=True):
    if eh_cartao(nome_foto):
        img = fundo_tipografico(titulo, FW, FH, cor=cor, tam=112).convert("RGBA")
        if carrossel:
            d = ImageDraw.Draw(img)
            f = M.sans(28, 600)
            t = "arraste  →"
            d.text((FW - MARGEM + 10 - d.textlength(t, font=f), FH - 130), t, font=f, fill=M.TINTA_2)
        img.convert("RGB").save(destino, quality=93)
        return
    img = Image.new("RGBA", (FW, FH), M.AREIA + (255,))
    d = ImageDraw.Draw(img)
    foto = abrir_foto(nome_foto)
    x, y, cw, ch = 60, 60, FW - 120, 760
    M.colar_com_sombra(img, M.cartao_foto(foto, cw, ch, 30), x, y, 24, 60)
    desenhar_credito(img, T.credito(nome_foto), x=x + 24, y=y + ch - 76)
    ty = y + ch + 54
    M.rotulo(d, MARGEM - 10, ty, M.LOCAL, 25, cor)
    M.texto_rico(d, MARGEM - 10, ty + 50, titulo, FW - 2 * MARGEM + 20, 80, M.TINTA, cor, max_linhas=3)
    M.assinatura(img, MARGEM - 10, FH - 108, 54)
    if carrossel:
        f = M.sans(28, 600)
        t = "arraste  →"
        d.text((FW - MARGEM + 10 - d.textlength(t, font=f), FH - 96), t, font=f, fill=M.TINTA_2)
    img.convert("RGB").save(destino, quality=93)


def slide_interno(nome_foto, texto, destino, n, total, cor_cartao=M.TERRACOTA):
    if eh_cartao(nome_foto):
        img = fundo_tipografico(texto, FW, FH, rotulo=f"{n}/{total}  ·  PRAIA DA PIPA", cor=cor_cartao, tam=92)
        img.save(destino, quality=93)
        return
    casa = M.casa_da_midia(nome_foto)
    cor = M.cor_da_casa(casa)
    foto = abrir_foto(nome_foto)
    img = M.recortar(foto, FW, FH).convert("RGBA")
    d = ImageDraw.Draw(img)
    # contador
    f = M.sans(26, 650)
    t = f"{n}/{total}"
    tw = d.textlength(t, font=f)
    d.rounded_rectangle([FW - 60 - tw - 40, 56, FW - 60, 56 + 54], radius=27, fill=M.AREIA + (235,))
    d.text((FW - 60 - tw - 20, 68), t, font=f, fill=M.TINTA)
    texto = M.sem_emoji(texto)
    if texto or casa:
        larg = FW - 2 * 60 - 2 * 44
        alt_t = M.texto_rico(d, 0, 0, texto, larg, 58, M.TINTA, desenhar=False, max_linhas=3) if texto else 0
        alt_card = 44 + (62 if casa else 0) + alt_t + 34
        y0 = FH - 60 - alt_card
        card = Image.new("RGBA", (FW - 120, alt_card), (0, 0, 0, 0))
        ImageDraw.Draw(card).rounded_rectangle([0, 0, FW - 121, alt_card - 1], radius=28, fill=M.AREIA + (246,))
        M.colar_com_sombra(img, card, 60, y0, 22, 70)
        d = ImageDraw.Draw(img)
        yy = y0 + 40
        if casa:
            M.selo(d, 60 + 44, yy, M.CASAS[casa]["nome"], cor, 22)
            yy += 62
        if texto:
            M.texto_rico(d, 60 + 44, yy, texto, larg, 58, M.TINTA, M.cor_texto_da_casa(casa), max_linhas=3)
    desenhar_credito(img, T.credito(nome_foto), x=60, y=56)
    img.convert("RGB").save(destino, quality=93)


def slide_final(destino, cor=M.TERRACOTA):
    img = cartela_final(cor, FW, 1920, 1)
    # recorta a cartela vertical para 4:5 mantendo o miolo
    img = img.crop((0, 330, FW, 330 + FH))
    img.save(destino, quality=93)


# ---------------- story ----------------
def story(nome, texto, pasta, arquivo="story", rotulo=""):
    if eh_cartao(nome):
        img = fundo_tipografico(texto, rotulo=(rotulo or M.LOCAL), rodape=False, tam=112).convert("RGBA")
        d = ImageDraw.Draw(img)
        f = M.sans(28, 600)
        t = f"link na bio  ·  {M.ARROBA}"
        d.text((MARGEM, 1640), t, font=f, fill=M.TINTA_2)
        M.assinatura(img, MARGEM, 1540, 54)
        img.convert("RGB").save(pasta / f"{arquivo}.jpg", quality=93)
        return {"arquivo": f"{arquivo}.jpg", "video": False}
    casa = M.casa_da_midia(nome)
    cor = M.cor_texto_da_casa(casa)
    ov = vazio()
    d = ImageDraw.Draw(ov)
    texto = M.sem_emoji(texto)
    larg = W - 2 * 70 - 2 * 56
    alt_t = M.texto_rico(d, 0, 0, texto, larg, 70, M.TINTA, desenhar=False, max_linhas=4) if texto else 0
    alt_card = 56 + 48 + alt_t + 40 + 60 + 50
    y0 = 1640 - alt_card
    card = Image.new("RGBA", (W - 140, alt_card), (0, 0, 0, 0))
    ImageDraw.Draw(card).rounded_rectangle([0, 0, W - 141, alt_card - 1], radius=34, fill=M.AREIA + (248,))
    M.colar_com_sombra(ov, card, 70, y0, 26, 80)
    d = ImageDraw.Draw(ov)
    yy = y0 + 56
    M.rotulo(d, 70 + 56, yy, M.CASAS[casa]["nome"] if casa else M.LOCAL, 26, cor)
    yy += 48
    if texto:
        M.texto_rico(d, 70 + 56, yy, texto, larg, 70, M.TINTA, cor, max_linhas=4)
    yy += alt_t + 30
    M.onda(d, 70 + 56, yy + 4, 120, cor, 5, 40, 4)
    f = M.sans(28, 600)
    t = f"link na bio  ·  {M.ARROBA}"
    d.text((70 + 56 + 150, yy - 12), t, font=f, fill=M.TINTA_2)
    # símbolo no topo
    ov.alpha_composite(M.simbolo(76, M.TERRACOTA, M.AREIA), (70, 190))

    if eh_video(nome):
        tmp = Path(tempfile.mkdtemp())
        ovp = tmp / "ov.png"
        desenhar_credito(ov, T.credito(nome), y=300)
        ov.save(ovp)
        _parte_video(caminho(nome), 8, tmp / "s.mp4", ovp)
        _juntar([tmp / "s.mp4"], [8], pasta / f"{arquivo}.mp4")
        shutil.rmtree(tmp, ignore_errors=True)
        return {"arquivo": f"{arquivo}.mp4", "video": True}
    base = M.recortar(abrir_foto(nome), W, H).convert("RGBA")
    base.alpha_composite(M.degrade(W, H, 0, 420, 120, topo=True))
    base.alpha_composite(ov)
    desenhar_credito(base, T.credito(nome), y=300)
    base.convert("RGB").save(pasta / f"{arquivo}.jpg", quality=93)
    return {"arquivo": f"{arquivo}.jpg", "video": False}


# ---------------- feed "só vibe": imagem pura, sem texto ----------------
def feed_imagem(nome, destino):
    """Slide 4:5 limpo: só a foto (ou um quadro do vídeo) e, se for de banco, o crédito discreto."""
    img = M.recortar(abrir_foto(nome), FW, FH).convert("RGBA")
    desenhar_credito(img, T.credito(nome), x=48, y=FH - 52 - 48)
    img.convert("RGB").save(destino, quality=95)


def _casa_das_cenas(cenas):
    return next((M.casa_da_midia(c["midia"]) for c in cenas if M.casa_da_midia(c["midia"])), "")


def reels_vibe(cenas, destino, gancho=""):
    """Reels de um tema: cenas em tela cheia, zoom lento (vertical) ou deslize (horizontal), fade e música. A frase
    (gancho) aparece SÓ na 1ª cena, sobre a foto; as outras cenas não têm texto. Sem cartela final."""
    tmp = Path(tempfile.mkdtemp())
    partes, duracoes = [], []
    casa = _casa_das_cenas(cenas)
    for i, c in enumerate(cenas):
        seg = float(c["segundos"]) + (TRANSICAO if i else 0)
        parte = tmp / f"p{i}.mp4"
        ov = None
        if i == 0 and gancho:
            ov = tmp / "ove0.png"
            gancho_sobre_foto(gancho, casa).save(ov)
        ov = _ov_credito(ov, T.credito(c["midia"]), tmp, i)
        if eh_video(c["midia"]):
            _parte_video(caminho(c["midia"]), seg, parte, ov)
        else:
            foto = abrir_foto(c["midia"])
            if i and M.eh_paisagem(foto):  # a 1ª cena fica igual à capa (recorte do centro)
                _parte_deslize(foto, seg, parte, i, ov)
            else:
                fundo = tmp / f"bg{i}.png"
                M.recortar(foto, W * 2, H * 2).save(fundo)
                _parte_imagem(fundo, seg, parte, i, ov)
        partes.append(parte)
        duracoes.append(seg)
    _juntar(partes, duracoes, destino)
    shutil.rmtree(tmp, ignore_errors=True)
    return destino


def capa_vibe(cenas, destino, gancho=""):
    """Capa do Reels: a primeira cena com a frase sobre a foto (dentro do recorte 3:4 da grade)."""
    base = M.recortar(abrir_foto(cenas[0]["midia"]), W, H).convert("RGBA")
    if gancho:
        casa = _casa_das_cenas(cenas)
        base.alpha_composite(gancho_sobre_foto(gancho, casa))
    desenhar_credito(base, T.credito(cenas[0]["midia"]))
    base.convert("RGB").save(destino, quality=93)


# ---------------- tudo ----------------
def renderizar(plano, pasta):
    """Gera os arquivos do dia em `pasta` e devolve a lista do que publicar."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    post = plano["post"]
    cenas = post["cenas"]
    pecas = {"post": {"formato": post["formato"], "arquivos": []}, "story": {}}
    cenas = [c for c in cenas if not eh_cartao(c["midia"])]  # feed sem texto: cartão não entra
    if post["formato"] == "reels":
        reels_vibe(cenas, pasta / "reels.mp4", post.get("gancho", ""))
        capa_vibe(cenas, pasta / "capa.jpg", post.get("gancho", ""))
        pecas["post"]["arquivos"] = ["reels.mp4"]
        pecas["post"]["capa"] = "capa.jpg"
    else:
        limite = 1 if post["formato"] == "foto" else 10
        for i, c in enumerate(cenas[:limite]):
            nome = f"slide{i + 1:02d}.jpg"
            feed_imagem(c["midia"], pasta / nome)
            pecas["post"]["arquivos"].append(nome)

    st = plano["story"]
    pecas["story"] = story(st["midia"], st["texto"], pasta)
    return pecas
