# -*- coding: utf-8 -*-
"""Transforma o plano do dia em arquivos prontos para o Instagram.

- Foto/carrossel: JPG 1080x1350 (4:5) com texto sobreposto.
- Reels: MP4 1080x1920, 30 fps, H.264 + AAC, com zoom lento nas fotos ("Ken Burns"),
  trechos de vídeos seus e texto na tela. Se houver músicas em midia/musica, uma é usada.
- Story: JPG ou MP4 1080x1920.
"""
import random
import shutil
import subprocess
import tempfile
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from .config import FONTES, FOTOS, MUSICA, VIDEOS

FPS = 30
ASSINATURA = "@casafridapipa"


def ffmpeg_exe():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def rodar(args):
    r = subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", *map(str, args)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg falhou: {r.stderr[-1500:]}")


def fonte(tamanho, negrito=True):
    candidatos = sorted(FONTES.glob("*Bold*.ttf" if negrito else "*Regular*.ttf")) + sorted(FONTES.glob("*.ttf")) + [
        Path("C:/Windows/Fonts/segoeuib.ttf" if negrito else "C:/Windows/Fonts/segoeui.ttf"),
        Path("C:/Windows/Fonts/arialbd.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]
    for c in candidatos:
        if c.exists():
            f = ImageFont.truetype(str(c), tamanho)
            try:  # fonte variável (Montserrat): escolhe o peso
                f.set_variation_by_name("ExtraBold" if negrito else "Medium")
            except (OSError, ValueError):
                pass
            return f
    return ImageFont.load_default(size=tamanho)


def sem_emoji(texto):
    """A fonte da tela não tem emojis; eles ficam só na legenda."""
    limpo = "".join(ch for ch in (texto or "") if ord(ch) < 0x2190 or 0x2190 <= ord(ch) < 0x2300 and ch in "→←")
    return " ".join(limpo.split())


def eh_video(nome):
    return Path(nome).suffix.lower() in (".mp4", ".mov", ".m4v")


def caminho(nome):
    return (VIDEOS if eh_video(nome) else FOTOS) / nome


def recortar(img, w, h):
    return ImageOps.fit(img.convert("RGB"), (w, h), Image.LANCZOS, centering=(0.5, 0.5))


def camada_texto(w, h, texto, posicao="centro", tamanho=None, assinatura=True):
    """PNG transparente com o texto numa faixa escura arredondada."""
    camada = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    texto = sem_emoji(texto)
    if texto:
        tam = tamanho or (88 if len(texto) < 28 else 72 if len(texto) < 50 else 60)
        f = fonte(tam)
        largura_max = int(w * 0.82)
        chars = max(8, int(largura_max / (tam * 0.55)))
        linhas = textwrap.wrap(texto, width=chars)[:5]
        alt_linha = int(tam * 1.18)
        caixa_w = max(d.textlength(l, font=f) for l in linhas) + 2 * int(tam * 0.5)
        caixa_h = alt_linha * len(linhas) + int(tam * 0.7)
        x0 = (w - caixa_w) / 2
        y0 = {"topo": h * 0.14, "centro": h * 0.36 - caixa_h / 2, "base": h * 0.70 - caixa_h}[posicao]
        d.rounded_rectangle([x0, y0, x0 + caixa_w, y0 + caixa_h], radius=int(tam * 0.4), fill=(20, 20, 20, 165))
        y = y0 + int(tam * 0.32)
        for l in linhas:
            lw = d.textlength(l, font=f)
            d.text(((w - lw) / 2, y), l, font=f, fill=(255, 255, 255, 255))
            y += alt_linha
    if assinatura:
        fa = fonte(34)
        aw = d.textlength(ASSINATURA, font=fa)
        d.text(((w - aw) / 2, h - (h * 0.075 if h > 1500 else 70)), ASSINATURA, font=fa,
               fill=(255, 255, 255, 220), stroke_width=2, stroke_fill=(0, 0, 0, 120))
    return camada


def imagem_com_texto(nome_foto, texto, destino, w=1080, h=1350, posicao="centro"):
    base = recortar(Image.open(caminho(nome_foto)), w, h).convert("RGBA")
    base.alpha_composite(camada_texto(w, h, texto, posicao))
    base.convert("RGB").save(destino, quality=92)
    return destino


# ---------------- Reels ----------------
def _cena_foto(foto, overlay, seg, destino, idx):
    frames = int(seg * FPS)
    zin = idx % 2 == 0  # alterna aproximar / afastar
    z = f"min(1+0.12*on/{frames},1.12)" if zin else f"max(1.12-0.12*on/{frames},1.0)"
    filtro = (f"[0:v]scale=1440:2560:force_original_aspect_ratio=increase,crop=1440:2560,"
              f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps={FPS},"
              f"format=yuv420p[bg];[bg][1:v]overlay=0:0,setsar=1,format=yuv420p[v]")
    rodar(["-loop", "1", "-i", foto, "-i", overlay, "-filter_complex", filtro, "-map", "[v]",
           "-frames:v", frames, "-r", FPS, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-color_range", "tv", "-preset", "medium", "-crf", "20", "-an", destino])


def _cena_video(video, overlay, seg, destino, inicio=0):
    filtro = (f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps={FPS},"
              f"format=yuv420p[bg];[bg][1:v]overlay=0:0,setsar=1,format=yuv420p[v]")
    rodar(["-ss", inicio, "-t", seg, "-i", video, "-i", overlay, "-filter_complex", filtro, "-map", "[v]",
           "-r", FPS, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-color_range", "tv", "-preset", "medium", "-crf", "20", "-an", destino])


def reels(cenas, destino, gancho=""):
    tmp = Path(tempfile.mkdtemp())
    partes = []
    for i, c in enumerate(cenas):
        texto = c["texto"] or (gancho if i == 0 else "")
        ov = tmp / f"ov{i}.png"
        camada_texto(1080, 1920, texto, "topo" if i == 0 else "centro").save(ov)
        parte = tmp / f"p{i}.mp4"
        if eh_video(c["midia"]):
            _cena_video(caminho(c["midia"]), ov, c["segundos"], parte)
        else:
            _cena_foto(caminho(c["midia"]), ov, c["segundos"], parte, i)
        partes.append(parte)
    lista = tmp / "lista.txt"
    lista.write_text("".join(f"file '{p.as_posix()}'\n" for p in partes), encoding="utf-8")
    mudo = tmp / "mudo.mp4"
    rodar(["-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", mudo])
    total = sum(c["segundos"] for c in cenas)
    musicas = [m for m in MUSICA.glob("*") if m.suffix.lower() in (".mp3", ".m4a", ".wav", ".aac")]
    if musicas:
        audio = ["-i", random.choice(musicas)]
        af = f"afade=t=in:d=0.5,afade=t=out:st={max(0, total - 1.2):.2f}:d=1.2"
    else:
        audio = ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]
        af = "anull"
    rodar(["-i", mudo, *audio, "-map", "0:v", "-map", "1:a", "-af", af, "-t", f"{total:.2f}",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-movflags", "+faststart", destino])
    shutil.rmtree(tmp, ignore_errors=True)
    return destino


# ---------------- tudo ----------------
def renderizar(plano, pasta):
    """Gera os arquivos do dia em `pasta` e devolve a lista do que publicar."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    post = plano["post"]
    pecas = {"post": {"formato": post["formato"], "arquivos": []}, "story": {}}

    if post["formato"] == "reels":
        reels(post["cenas"], pasta / "reels.mp4", post["gancho"])
        primeira = post["cenas"][0]["midia"]
        if eh_video(primeira):
            rodar(["-ss", 0.5, "-i", caminho(primeira), "-frames:v", 1, pasta / "capa_base.jpg"])
            primeira_img = pasta / "capa_base.jpg"
        else:
            primeira_img = caminho(primeira)
        base = recortar(Image.open(primeira_img), 1080, 1920).convert("RGBA")
        base.alpha_composite(camada_texto(1080, 1920, post["gancho"], "centro"))
        base.convert("RGB").save(pasta / "capa.jpg", quality=92)
        (pasta / "capa_base.jpg").unlink(missing_ok=True)
        pecas["post"]["arquivos"] = ["reels.mp4"]
        pecas["post"]["capa"] = "capa.jpg"
    else:
        for i, c in enumerate(post["cenas"]):
            nome = f"slide{i + 1:02d}.jpg"
            texto = c["texto"] or (post["gancho"] if i == 0 else "")
            if eh_video(c["midia"]):
                rodar(["-ss", 1, "-i", caminho(c["midia"]), "-frames:v", 1, pasta / "tmp.jpg"])
                foto_tmp = pasta / "tmp.jpg"
                base = recortar(Image.open(foto_tmp), 1080, 1350).convert("RGBA")
                base.alpha_composite(camada_texto(1080, 1350, texto, "centro" if i == 0 else "base"))
                base.convert("RGB").save(pasta / nome, quality=92)
                foto_tmp.unlink()
            else:
                imagem_com_texto(c["midia"], texto, pasta / nome, posicao="centro" if i == 0 else "base")
            pecas["post"]["arquivos"].append(nome)

    st = plano["story"]
    if eh_video(st["midia"]):
        reels([{"midia": st["midia"], "texto": st["texto"], "segundos": 8}], pasta / "story.mp4")
        pecas["story"] = {"arquivo": "story.mp4", "video": True}
    else:
        imagem_com_texto(st["midia"], st["texto"], pasta / "story.jpg", 1080, 1920, "centro")
        pecas["story"] = {"arquivo": "story.jpg", "video": False}
    return pecas
