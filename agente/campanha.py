# -*- coding: utf-8 -*-
"""Campanha: foco total numa casa e período (dados/campanha.json). Desliga sozinha quando a casa é alugada.

    python -m agente.campanha      # mostra se está ativa e o tema de hoje
"""
import sys
from datetime import date, timedelta

from .config import DADOS, agora, ler_json

_livre = None


def dados():
    return ler_json(DADOS / "campanha.json") or {}


def periodo():
    """(entrada, saída) do trecho livre que inclui a virada, ou None se a campanha está desligada."""
    global _livre
    if _livre is None:
        _livre = _conferir() or ()
    return _livre or None


def ativa():
    """True se hoje está na campanha e o menor pacote ainda cabe no calendário. Sem calendário: False."""
    return periodo() is not None


def _conferir():
    from .calendario import ICAL, _bloqueios, _noites_ocupadas
    c, hoje = dados(), agora().date()
    if not c or not date.fromisoformat(c["inicio"]) <= hoje <= date.fromisoformat(c["fim"]):
        return None
    try:
        ocupadas = _noites_ocupadas(ICAL[c["casa"]]) | _bloqueios()[c["casa"]]
    except Exception as e:  # sem calendário não dá para afirmar que está livre
        print(f"aviso: campanha suspensa, calendário indisponível: {e}", file=sys.stderr)
        return None
    return trecho_livre(c, ocupadas, hoje)


def trecho_livre(c, ocupadas, hoje):
    virada, um = date.fromisoformat(c["virada"]), timedelta(days=1)
    inicio, limite = max(hoje, date.fromisoformat(c["entrada"])), date.fromisoformat(c["saida"])
    if virada in ocupadas or virada < inicio:
        return None
    e, s = virada, virada + um
    while e > inicio and e - um not in ocupadas:
        e -= um
    while s < limite and s not in ocupadas:
        s += um
    return (e, s) if (s - e).days >= min(int(n) for n in c["pacotes"]) else None


def _d(dia):
    return dia.strftime("%d/%m")


def pacotes():
    """Só os pacotes que ainda cabem no trecho livre: '7 noites por R$ 14.000; 6 noites por ...'."""
    e, s = periodo()
    return "; ".join(f"{n} noites por {v}" for n, v in dados()["pacotes"].items() if int(n) <= (s - e).days)


def marca():
    """Identifica a campanha e o período: se uma reserva mudar o período, as peças já montadas são refeitas."""
    e, s = periodo()
    return f"{dados()['nome']} ({_d(e)} a {_d(s)})"


def texto():
    """Seção do briefing da equipe (vazia sem campanha)."""
    if not ativa():
        return ""
    c = dados()
    return (f"=== CAMPANHA ATIVA: {c['nome']} (vale MAIS que a estratégia, o rodízio e a pauta) ===\n"
            f"Todos os posts e stories de hoje são desta campanha. Repetir a casa e o assunto é intencional: "
            f"varie o ângulo e a foto.\n"
            + c["orientacao"].replace("{periodo}", f"{_d(periodo()[0])} a {_d(periodo()[1])}").replace("{pacotes}", pacotes()))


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
    """Peça montada para a campanha que não pode mais sair (casa alugada ou período mudou)."""
    return bool(plano and plano.get("campanha")) and (not ativa() or plano["campanha"] != marca())


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print("ATIVA" if ativa() else "desligada")
    if ativa():
        print(texto(), "\n12h30:", pauta("12:30")["tema"], "\n18h00:", pauta()["tema"])
