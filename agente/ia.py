# -*- coding: utf-8 -*-
"""Chamada comum ao Claude, usada por todos os agentes da agência."""
import base64
import io
import json
import os
from datetime import datetime
from pathlib import Path

import anthropic
from PIL import Image

from .config import DADOS, ESTRATEGIA, MODELO_DIARIO

_cliente = None


def cliente():
    global _cliente
    if _cliente is None:
        _cliente = anthropic.Anthropic()
    return _cliente


def contexto_marca():
    """Estratégia + dados das casas + aprendizados do analista: o 'briefing' que toda a equipe lê."""
    partes = ["=== ESTRATÉGIA ===\n" + ESTRATEGIA.read_text(encoding="utf-8"),
              "=== DADOS DAS CASAS ===\n" + (DADOS / "casas.json").read_text(encoding="utf-8")]
    guia = DADOS / "pipa.json"
    if guia.exists():
        partes.append("=== GUIA DE PIPA (fatos conferidos sobre a região; só use o que está aqui) ===\n"
                      + guia.read_text(encoding="utf-8"))
    from .calendario import texto as calendario
    partes.append("=== CALENDÁRIO DAS CASAS: DISPONIBILIDADE E DIÁRIAS ===\n" + calendario())
    apr = DADOS / "aprendizados.md"
    if apr.exists():
        partes.append("=== APRENDIZADOS DO ANALISTA (últimas semanas) ===\n" + apr.read_text(encoding="utf-8"))
    from .campanha import texto as campanha
    if campanha():
        partes.append(campanha())
    return "\n\n".join(partes)


def imagem(caminho, lado=900):
    """Bloco de imagem para o Claude ver (reduzida, JPEG)."""
    img = Image.open(caminho).convert("RGB")
    img.thumbnail((lado, lado))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                        "data": base64.standard_b64encode(buf.getvalue()).decode()}}


# US$ por milhão de tokens: entrada, saída, leitura de cache, gravação de cache (5 min)
PRECOS = {"claude-opus-5-5": (4, 20, 0.20, 5), "claude-sonnet-5-5": (2, 10, 0.10, 2.5)}
USO = DADOS / "uso-api.jsonl"


def _registrar_uso(modelo, uso, quem):
    p = PRECOS.get(modelo, PRECOS["claude-opus-5-5"])
    lido = getattr(uso, "cache_read_input_tokens", 0) or 0
    gravado = getattr(uso, "cache_creation_input_tokens", 0) or 0
    custo = (uso.input_tokens * p[0] + uso.output_tokens * p[1] + lido * p[2] + gravado * p[3]) / 1e6
    linha = {"quando": datetime.now().isoformat(timespec="seconds"), "quem": quem, "modelo": modelo,
             "entrada": uso.input_tokens, "cache_lido": lido, "cache_gravado": gravado,
             "saida": uso.output_tokens, "usd": round(custo, 4)}
    print(f"[uso] {quem}: {modelo} · entrada {uso.input_tokens} · cache {lido} lidos/{gravado} gravados · "
          f"saída {uso.output_tokens} · US$ {custo:.3f}", flush=True)
    try:
        with USO.open("a", encoding="utf-8") as f:
            f.write(json.dumps(linha, ensure_ascii=False) + chr(10))
    except OSError:
        pass


def _sistema(sistema, fixo=""):
    """O briefing da marca (o mesmo para todos os agentes) vai primeiro e fica em cache: as chamadas seguintes
    do mesmo horário (revisor, segunda rodada, story) pagam ~5% do preço por ele. `fixo` (ex.: o catálogo de
    mídia) é o segundo trecho em cache: só pode ter texto que não muda entre uma chamada e outra."""
    ctx = contexto_marca()
    blocos = []
    if ctx in sistema:
        blocos.append({"type": "text", "text": ctx, "cache_control": {"type": "ephemeral"}})
        sistema = sistema.replace(ctx, "").strip()
    if fixo:
        blocos.append({"type": "text", "text": fixo, "cache_control": {"type": "ephemeral"}})
    return [*blocos, {"type": "text", "text": sistema}] if blocos else sistema


def perguntar(sistema, conteudo, esquema=None, esforco="medium", max_tokens=16000, modelo=None, quem="agente",
              fixo=""):
    """Uma chamada ao Claude. Com `esquema`, devolve o JSON já lido; sem, devolve o texto."""
    modelo = modelo or MODELO_DIARIO
    output_config = {"effort": esforco}
    if esquema:
        output_config["format"] = {"type": "json_schema", "schema": esquema}
    if isinstance(conteudo, str):
        conteudo = [{"type": "text", "text": conteudo}]
    extra = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"} if "opus" in modelo else {}
    resp = cliente().beta.messages.create(
        model=modelo,
        max_tokens=max_tokens,
        system=_sistema(sistema, fixo),
        output_config=output_config,
        messages=[{"role": "user", "content": conteudo}],
        **extra,
    )
    _registrar_uso(modelo, resp.usage, quem)
    if resp.stop_reason == "refusal":
        raise RuntimeError(f"O modelo recusou o pedido: {resp.stop_details}")
    if resp.stop_reason == "max_tokens":
        raise RuntimeError("Resposta cortada (max_tokens)")
    texto = "".join(b.text for b in resp.content if b.type == "text")
    return json.loads(texto) if esquema else texto.strip()
