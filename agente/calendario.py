# -*- coding: utf-8 -*-
"""Calendário das casas para a agência: disponibilidade ao vivo (iCal do Stays) + diárias (dados/precos.csv).

    python -m agente.calendario        # mostra o que a equipe vai ler hoje

- Disponibilidade: lida do Stays a cada execução (o iCal de exportação não traz nomes de hóspedes).
- Diárias: tabela do Stays (a mesma que vai para os canais; o Airbnb recebe +15% por cima).
  Reserva direta = valor da tabela, sem taxa de limpeza. Se mudar preços no Stays, atualize dados/precos.csv.
- Promoções e bloqueios: dados/disponibilidade.json (o anfitrião marca). Bloqueio = período vendido/fechado que
  ainda não aparece no Stays: vale como OCUPADO para a equipe.
"""
import csv
import sys
from datetime import date, datetime, timedelta

import requests

from .config import DADOS, agora, ler_json

ICAL = {
    "casa-terracota": "https://cbraga.stays.net/apartment/CO02J/ical",
    "casa-frida": "https://cbraga.stays.net/apartment/CO03J/ical",
    "casa-azul": "https://cbraga.stays.net/apartment/CO01J/ical",
}
NOMES = {"casa-terracota": "Casa Terracota", "casa-frida": "Casa Frida", "casa-azul": "Casa Azul"}
MIN_NOITES = 2
HORIZONTE = 150  # dias à frente
PERIODOS = [  # datas que a estratégia trabalha (noites de entrada a saída)
    ("Réveillon", date(2026, 12, 27), date(2027, 1, 3)),
    ("Férias de janeiro", date(2027, 1, 3), date(2027, 2, 1)),
    ("Carnaval", date(2027, 2, 5), date(2027, 2, 10)),
    ("Semana Santa", date(2027, 3, 25), date(2027, 3, 29)),
]

_cache = None


def _noites_ocupadas(url):
    txt = requests.get(url, timeout=30).text
    if "BEGIN:VCALENDAR" not in txt:
        raise RuntimeError("resposta não é um calendário")
    txt = txt.replace("\r\n ", "").replace("\n ", "")
    ocupadas, ini = set(), None
    for linha in txt.splitlines():
        if linha.startswith("DTSTART"):
            ini = datetime.strptime(linha.split(":")[1][:8], "%Y%m%d").date()
        elif linha.startswith("DTEND") and ini:
            fim = datetime.strptime(linha.split(":")[1][:8], "%Y%m%d").date()
            d = ini
            while d < fim:
                ocupadas.add(d)
                d += timedelta(days=1)
            ini = None
    return ocupadas


def _precos():
    tabela = {}
    caminho = DADOS / "precos.csv"
    if not caminho.exists():
        return tabela
    with open(caminho, encoding="utf-8") as f:
        for linha in csv.DictReader(f):
            d = date.fromisoformat(linha["data"])
            tabela[d] = {k: int(float(v)) for k, v in linha.items() if k.startswith("casa-") and v}
    return tabela


def _promocoes():
    d = ler_json(DADOS / "disponibilidade.json") or {}
    try:
        idade = (agora().date() - date.fromisoformat(d.get("atualizado_em", ""))).days
    except ValueError:
        idade = 999
    return (d.get("promocoes", []) if idade <= 14 else []), d.get("observacao", ""), idade


def _bloqueios():
    """Noites ocupadas marcadas à mão em dados/disponibilidade.json: {casa: set(datas)} ("todas" = as 3)."""
    out = {c: set() for c in ICAL}
    for b in (ler_json(DADOS / "disponibilidade.json") or {}).get("bloqueios", []):
        ini, fim = date.fromisoformat(b["entrada"]), date.fromisoformat(b["saida"])
        for c in (ICAL if b.get("casa", "todas") == "todas" else [b["casa"]]):
            d = ini
            while d < fim:
                out[c].add(d)
                d += timedelta(days=1)
    return out


def montar():
    """Devolve {'casas': {casa: {'janelas': [...], 'periodos': [...]}}, 'erro': str|None}."""
    hoje = agora().date()
    fim = hoje + timedelta(days=HORIZONTE)
    precos = _precos()
    bloq = _bloqueios()
    out = {"hoje": hoje.isoformat(), "casas": {}, "erro": None}
    for casa, url in ICAL.items():
        try:
            ocup = _noites_ocupadas(url) | bloq[casa]
        except Exception as e:  # sem calendário a equipe não fala de datas
            out["erro"] = f"{NOMES[casa]}: {e}"
            return out
        livres = [hoje + timedelta(days=i) for i in range((fim - hoje).days) if hoje + timedelta(days=i) not in ocup]
        janelas, atual = [], []
        for d in livres:
            if atual and d != atual[-1] + timedelta(days=1):
                janelas.append(atual)
                atual = []
            atual.append(d)
        if atual:
            janelas.append(atual)
        janelas = [j for j in janelas if len(j) >= MIN_NOITES]

        def faixa(noites):
            vals = [precos[d][casa] for d in noites if d in precos and casa in precos[d]]
            return (min(vals), max(vals)) if vals else (None, None)

        jan = []
        for j in janelas:
            mn, mx = faixa(j)
            jan.append({"entrada": j[0].isoformat(), "saida": (j[-1] + timedelta(days=1)).isoformat(),
                        "noites": len(j), "diaria_min": mn, "diaria_max": mx})
        per = []
        for nome, ini, fim_p in PERIODOS:
            if fim_p <= hoje:
                continue
            noites = [ini + timedelta(days=i) for i in range((fim_p - ini).days)]
            livres_p = [d for d in noites if d not in ocup]
            mn, mx = faixa(livres_p)
            situacao = ("livre" if len(livres_p) == len(noites)
                        else "ocupada" if len(livres_p) < MIN_NOITES else "parcial")
            per.append({"periodo": f"{nome} ({ini.strftime('%d/%m')} a {fim_p.strftime('%d/%m/%Y')})",
                        "situacao": situacao, "noites_livres": len(livres_p), "noites_total": len(noites),
                        "diaria_min": mn, "diaria_max": mx})
        out["casas"][casa] = {"janelas": jan, "periodos": per}
    return out


def _r(v):
    return f"R$ {v:,.0f}".replace(",", ".") if v is not None else "sem preço na tabela"


def _d(iso):
    return f"{iso[8:10]}/{iso[5:7]}"


def texto():
    """Seção que toda a equipe lê (feita uma vez por execução)."""
    global _cache
    if _cache is not None:
        return _cache
    promos, obs, idade = _promocoes()
    try:
        cal = montar()
    except Exception as e:
        cal = {"erro": str(e), "casas": {}}
    if cal["erro"]:
        _cache = (f"(calendário indisponível hoje: {cal['erro']}. NÃO fale de datas livres nem de preços; "
                  "use \"chama no WhatsApp para consultar\".)")
        return _cache
    sem_preco = (ler_json(DADOS / "disponibilidade.json") or {}).get("sem_preco", [])
    linhas = [f"Disponibilidade lida AO VIVO do sistema de reservas hoje ({_d(cal['hoje'])}); diárias da tabela "
              "oficial para reserva direta (por noite, sem taxa de limpeza na reserva direta; mínimo 2 noites)."]
    for casa, info in cal["casas"].items():
        linhas.append(f"\n{NOMES[casa]}:")
        for p in info["periodos"]:
            promo = next((x for x in promos if x.get("casa") == casa and x.get("periodo", "").split(" (")[0] in p["periodo"]), None)
            if p["situacao"] == "ocupada":
                linhas.append(f"  - {p['periodo']}: OCUPADA")
                continue
            sit = "LIVRE" if p["situacao"] == "livre" else f"PARCIAL ({p['noites_livres']} de {p['noites_total']} noites livres)"
            preco = f"diárias de {_r(p['diaria_min'])} a {_r(p['diaria_max'])}"
            if promo:
                v = promo.get("valor")
                preco = f"COM VALOR PROMOCIONAL ({'R$ ' + str(v) + ' por noite' if v else 'valor não divulgado: não cite número'})"
            fixo = next((x for x in sem_preco if x["casa"] == casa and x["periodo"] in p["periodo"]), None)
            if fixo:
                preco = fixo.get("texto") or "não cite preço: o valor é passado no WhatsApp"
            linhas.append(f"  - {p['periodo']}: {sit}, {preco}")
        prox = info["janelas"][:8]
        promo_datas = [(ini, fim_p) for nome, ini, fim_p in PERIODOS
                       if any(x.get("casa") == casa and x.get("periodo") == nome for x in promos)]

        def preco_janela(j):
            e, s = date.fromisoformat(j["entrada"]), date.fromisoformat(j["saida"])
            if any(e < fim_p and s > ini for ini, fim_p in promo_datas):
                return "inclui período com valor promocional: não cite número"
            if any(x["casa"] == casa and x["periodo"] == nome and e < fim_p and s > ini
                   for x in sem_preco for nome, ini, fim_p in PERIODOS):
                return "não cite diária"
            return f"a partir de {_r(j['diaria_min'])}"
        if prox:
            linhas.append("  - Próximas janelas livres: " + "; ".join(
                f"{_d(j['entrada'])}→{_d(j['saida'])} ({j['noites']} noites, {preco_janela(j)})" for j in prox))
        else:
            linhas.append(f"  - Sem janelas livres de {MIN_NOITES}+ noites nos próximos {HORIZONTE} dias")
    if obs:
        linhas.append(f"\nObservação do anfitrião: {obs}")
    linhas.append("""
Como usar (vale para toda a equipe):
- Só diga que uma casa está livre se estiver LIVRE ou PARCIAL acima; nunca ofereça casa OCUPADA naquele período.
- Preço: pode escrever "diárias a partir de R$ X" usando EXATAMENTE o menor valor mostrado para aquela casa e \
período/janela. Nunca arredonde para baixo, nunca invente total, desconto ou porcentagem.
- Casa/período COM VALOR PROMOCIONAL: diga "valor promocional" e mande chamar no WhatsApp; não use os números da \
tabela nesse caso (só o valor promocional, se estiver escrito).
- Disponibilidade muda rápido: prefira "ainda livre" / "consulte" a prometer; sempre feche com o WhatsApp.""")
    _cache = "\n".join(linhas)
    return _cache


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(texto())
