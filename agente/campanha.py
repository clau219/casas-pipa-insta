# -*- coding: utf-8 -*-
"""Campanha: foco total numa casa e período (dados/campanha.json). Desliga sozinha quando a casa é alugada.

    python -m agente.campanha      # mostra se está ativa e o tema de hoje
"""
import sys
from datetime import date, timedelta

from .config import DADOS, agora, ler_json

_ativa = None


def dados():
    return ler_json(DADOS / "campanha.json") or {}


def ativa():
    """True se hoje está na campanha e a casa ainda tem 2+ noites livres no período. Sem calendário: False."""
    global _ativa
    if _ativa is None:
        _ativa = _conferir()
    return _ativa


def _conferir():
    from .calendario import ICAL, MIN_NOITES, _bloqueios, _noites_ocupadas
    c, hoje = dados(), agora().date()
    if not c or not date.fromisoformat(c["inicio"]) <= hoje <= date.fromisoformat(c["fim"]):
        return False
    try:
        ocupadas = _noites_ocupadas(ICAL[c["casa"]]) | _bloqueios()[c["casa"]]
    except Exception as e:  # sem calendário não dá para afirmar que está livre
        print(f"aviso: campanha suspensa, calendário indisponível: {e}", file=sys.stderr)
        return False
    d, saida = max(hoje, date.fromisoformat(c["entrada"])), date.fromisoformat(c["saida"])
    livres = 0
    while d < saida:
        livres += d not in ocupadas
        d += timedelta(days=1)
    return livres >= MIN_NOITES


def texto():
    """Seção do briefing da equipe (vazia sem campanha)."""
    if not ativa():
        return ""
    c = dados()
    return (f"=== CAMPANHA ATIVA: {c['nome']} (vale MAIS que a estratégia, o rodízio e a pauta) ===\n"
            f"Todos os posts e stories de hoje são desta campanha. Repetir a casa e o assunto é intencional: "
            f"varie o ângulo e a foto.\n{c['orientacao']}")


def pauta(slot="18:00"):
    """Pauta do dia na campanha: dois temas por dia, em rodízio."""
    c = dados()
    dia = (agora().date() - date.fromisoformat(c["inicio"])).days
    casa, tema = c["temas"][((dia - 1) * 2 + (slot == "18:00")) % len(c["temas"])]
    return {"data": agora().date().isoformat(), "formato": "reels", "pilar": c["nome"], "casa": casa, "tema": tema,
            "gancho_sugerido": "A palavra Réveillon ou virada tem que aparecer na capa", "midias_sugeridas": [],
            "porque": "Campanha: " + c["nome"]}


def story_do_post():
    return "Réveillon em Pipa: a Casa Terracota está *livre*. Chama no WhatsApp"


def vencido(plano):
    """Peça montada para a campanha que não pode mais sair (a casa foi alugada)."""
    return bool(plano and plano.get("campanha")) and not ativa()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print("ATIVA" if ativa() else "desligada")
    if ativa():
        print(texto(), "\n12h30:", pauta("12:30")["tema"], "\n18h00:", pauta()["tema"])
