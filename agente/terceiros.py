# -*- coding: utf-8 -*-
"""Conteúdo de outros criadores (vídeos aéreos, praia, surf, noite) — SÓ com autorização registrada.

Como funciona:
1. Peça autorização ao criador (modelo em pesquisa/pedido-de-autorizacao.md) e guarde o print da resposta.
2. Coloque o arquivo em midia/terceiros/ (ex.: drone-baia-golfinhos-sergio.mp4).
3. Registre em dados/terceiros.json: arquivo, autor (@), descricao, autorizado_em (AAAA-MM-DD), como.
4. A agência passa a usar; o crédito "Vídeo: @autor" entra na tela e "🎥 @autor" na legenda, sozinho.

Bancos públicos (Pexels, Wikimedia Commons): baixados por agente/bancos.py, entram com "fonte" e "licenca"
em vez de autorização; o crédito vira "Autor / Pexels" e a legenda cita a licença.

Sem registro com data de autorização (ou licença livre), o arquivo é ignorado.
SELEÇÃO MANUAL: tudo entra como status "pendente" e só vai para a agência depois de aprovado na triagem
(python -m agente.triagem). Perfis de hospedagem (concorrentes) nunca entram.
"""
from .config import DADOS, MIDIA, ler_json

PASTA = MIDIA / "terceiros"
REGISTRO = DADOS / "terceiros.json"
CRIADORES = DADOS / "criadores.json"


def _concorrentes():
    lista = ler_json(CRIADORES, {}) or {}
    return {c["perfil"].lower().lstrip("@") for c in lista.get("criadores", []) if c.get("hospedagem")}


def autorizados():
    """{arquivo: {autor, descricao, ...}} só do que tem autorização, existe na pasta e não é concorrente."""
    reg = ler_json(REGISTRO, {}) or {}
    bloqueados = _concorrentes()
    out = {}
    for item in reg.get("midias", []):
        if not (PASTA / item.get("arquivo", "")).is_file():
            continue
        if item.get("status", "aprovado") != "aprovado":       # seleção manual: só o que você aprovou na triagem
            continue
        if item.get("fonte") and item.get("licenca"):          # banco público com licença livre
            if item.get("autor"):
                out[item["arquivo"]] = {**item, "autor": f'{item["autor"]} / {item["fonte"]}'}
            continue
        autor = (item.get("autor") or "").strip().lstrip("@")
        if not (autor and item.get("autorizado_em")):
            continue
        if autor.lower() in bloqueados or item.get("hospedagem"):
            continue
        out[item["arquivo"]] = {**item, "autor": "@" + autor}
    return out


def credito(nome):
    """'@autor' se a mídia é de terceiro autorizado, senão ''."""
    return autorizados().get(nome, {}).get("autor", "")


def creditos_da_legenda(nomes):
    todos = autorizados()
    criadores, bancos = [], []
    for n in nomes:
        t = todos.get(n)
        if not t:
            continue
        if t.get("fonte"):
            txt = f'{t["autor"].rsplit(" / ", 1)[0]} ({t["fonte"]}' + (
                f', {t["licenca"]})' if t["licenca"].upper().startswith("CC") else ")")
            if txt not in bancos:
                bancos.append(txt)
        elif t["autor"] not in criadores:
            criadores.append(t["autor"])
    linhas = []
    if criadores:
        linhas.append("🎥 Imagens: " + ", ".join(criadores) + " (com autorização)")
    if bancos:
        linhas.append("📷 Imagens de Pipa: " + "; ".join(bancos))
    return "\n".join(linhas)
