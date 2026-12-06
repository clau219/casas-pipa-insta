# -*- coding: utf-8 -*-
"""Caminhos e configurações compartilhadas pelo agente."""
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "dados"
MIDIA = RAIZ / "midia"
FOTOS = MIDIA / "fotos"
VIDEOS = MIDIA / "videos"
MUSICA = MIDIA / "musica"
TERCEIROS = MIDIA / "terceiros"   # criadores que autorizaram (ver agente/terceiros.py)
SAIDA = RAIZ / "saida"          # o que é gerado no dia (vira página pública temporária)
FONTES = RAIZ / "agente" / "fontes"
HISTORICO = DADOS / "historico.json"
ESTRATEGIA = RAIZ / "estrategia.md"

# Economia: stories e diretor de arte rodam no Sonnet (metade do preço do Opus); no Opus ficam o redator do post,
# o revisor (o portão de qualidade) e o trabalho semanal (estrategista e analista). Todos com o briefing em cache.
MODELO = os.environ.get("CLAUDE_MODELO", "claude-opus-5-5")               # redator do post, revisor, semanal
MODELO_DIARIO = os.environ.get("CLAUDE_MODELO_DIARIO", "claude-sonnet-5-5")  # diário
IG_API = "https://graph.facebook.com/" + os.environ.get("IG_API_VERSION", "v27.0")

BRT = timezone(timedelta(hours=-3))


def agora():
    return datetime.now(BRT)


def ler_json(caminho, padrao=None):
    try:
        return json.loads(Path(caminho).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return padrao


def gravar_json(caminho, dados):
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    Path(caminho).write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
