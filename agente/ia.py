# -*- coding: utf-8 -*-
"""Chamada comum ao Claude, usada por todos os agentes da agência."""
import base64
import io
import json
from pathlib import Path

import anthropic
from PIL import Image

from .config import DADOS, ESTRATEGIA, MODELO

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
    partes.append("=== DISPONIBILIDADE (informada pelo anfitrião) ===\n" + disponibilidade_texto())
    apr = DADOS / "aprendizados.md"
    if apr.exists():
        partes.append("=== APRENDIZADOS DO ANALISTA (últimas semanas) ===\n" + apr.read_text(encoding="utf-8"))
    return "\n\n".join(partes)


REGRAS_DISPONIBILIDADE = """Como usar (vale para toda a equipe):
- "livre": pode dizer que a casa ainda está livre naquele período (ex.: "ainda temos a Casa Azul para o Réveillon").
- "poucas datas": pode dizer "últimas datas" / "poucas datas" para aquela casa e período.
- "ocupada": NÃO ofereça essa casa para esse período; pode oferecer outra casa que esteja livre.
- "?" ou período fora da lista: não fale de disponibilidade; use "chama no WhatsApp para consultar as datas".
- "COM VALOR PROMOCIONAL": o anfitrião autorizou dizer que aquela casa tem valor promocional naquele período \
(ex.: "Casa Terracota livre para o Réveillon, com valor promocional: chama no WhatsApp"). Sem valor, \
porcentagem, prazo ou "últimas vagas" se não estiverem escritos aqui. Promoção é só para a casa e o período marcados.
Nunca invente datas exatas, preços ou descontos a partir disso."""


def disponibilidade_texto():
    from datetime import date
    from .config import agora, ler_json
    d = ler_json(DADOS / "disponibilidade.json")
    if not d:
        return "(não informada)\n" + REGRAS_DISPONIBILIDADE
    try:
        idade = (agora().date() - date.fromisoformat(d.get("atualizado_em", ""))).days
    except ValueError:
        idade = 999
    if idade > 14:
        return (f"(desatualizada: a última atualização tem {idade} dias, trate tudo como \"?\")\n"
                + REGRAS_DISPONIBILIDADE)
    linhas = [f"Atualizada em {d['atualizado_em']}."]
    for p in d.get("periodos", []):
        promo = p.get("promocao") or []
        casas = ", ".join(f"{k.replace('casa-', 'Casa ').title()}: {v}" + (" COM VALOR PROMOCIONAL" if k in promo else "")
                          for k, v in p.items() if k.startswith("casa-"))
        linhas.append(f"- {p['periodo']} → {casas}")
    if d.get("observacao"):
        linhas.append(f"Observação do anfitrião: {d['observacao']}")
    return "\n".join(linhas) + "\n" + REGRAS_DISPONIBILIDADE


def imagem(caminho, lado=1280):
    """Bloco de imagem para o Claude ver (reduzida, JPEG)."""
    img = Image.open(caminho).convert("RGB")
    img.thumbnail((lado, lado))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                        "data": base64.standard_b64encode(buf.getvalue()).decode()}}


def perguntar(sistema, conteudo, esquema=None, esforco="high", max_tokens=16000):
    """Uma chamada ao Claude. Com `esquema`, devolve o JSON já lido; sem, devolve o texto."""
    output_config = {"effort": esforco}
    if esquema:
        output_config["format"] = {"type": "json_schema", "schema": esquema}
    if isinstance(conteudo, str):
        conteudo = [{"type": "text", "text": conteudo}]
    resp = cliente().beta.messages.create(
        model=MODELO,
        max_tokens=max_tokens,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=sistema,
        output_config=output_config,
        messages=[{"role": "user", "content": conteudo}],
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError(f"O modelo recusou o pedido: {resp.stop_details}")
    if resp.stop_reason == "max_tokens":
        raise RuntimeError("Resposta cortada (max_tokens)")
    texto = "".join(b.text for b in resp.content if b.type == "text")
    return json.loads(texto) if esquema else texto.strip()
