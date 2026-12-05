# -*- coding: utf-8 -*-
"""Aviso da manhã para o anfitrião: a programação de postagens de hoje + o que saiu ontem.

    python -m agente.aviso_diario      # escreve relatorios/aviso-do-dia.md (sem IA, custo zero)
"""
import sys
from datetime import date, timedelta

from .config import DADOS, HISTORICO, RAIZ, agora, ler_json

NOMES = {"casa-terracota": "Casa Terracota", "casa-frida": "Casa Frida", "casa-azul": "Casa Azul", "todas": "as 3 casas"}
FORMATOS = {"reels": "Reels", "carrossel": "Carrossel", "foto": "Foto"}
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
STORIES = ["09h00", "12h30", "15h30"]
RAW = "https://raw.githubusercontent.com/clau219/casas-pipa-insta/main"


def _limpo(t):
    return (t or "").replace("*", "")


def montar(hoje=None):
    hoje = hoje or agora().date()
    pauta = ler_json(DADOS / "pauta-semana.json") or {}
    dia = next((d for d in pauta.get("dias", []) if d.get("data") == hoje.isoformat()), None)
    linhas = [f"## Programação de hoje — {DIAS[hoje.weekday()]}, {hoje.strftime('%d/%m/%Y')}", ""]

    plano_st = ler_json(DADOS / "stories-hoje.json") or {}
    st_hoje = {x["horario"]: x for x in plano_st.get("stories", [])} if plano_st.get("data") == hoje.isoformat() else {}
    linhas += ["| Horário | O quê |", "|---|---|"]
    for h in STORIES:
        x = st_hoje.get(h.replace("h", ":"))
        if x and x.get("passou"):
            linhas.append(f"| {h} | (horário já tinha passado quando a programação foi feita) |")
        elif x and x.get("texto") and not x.get("erro"):
            tipo = x["tipo"].replace("-", " ").capitalize()
            linhas.append(f"| {h} | Story · {tipo}: \"{_limpo(x['texto'])}\" |")
        elif x:
            linhas.append(f"| {h} | Story: o revisor barrou o planejado; a equipe tenta de novo na hora |")
        else:
            linhas.append(f"| {h} | Story (planejado na hora) |")
    if dia:
        linhas.append(f"| **18h00** | **{FORMATOS.get(dia['formato'], dia['formato'])} · {NOMES.get(dia['casa'], dia['casa'])}** "
                      f"— \"{_limpo(dia['gancho_sugerido'])}\" + story do post |")
    else:
        linhas.append("| **18h00** | **Post do dia** (sem pauta para hoje: o redator decide) + story do post |")
    linhas.append("")
    prontos = [x for x in st_hoje.values() if x.get("previa")]
    if prontos:
        linhas += ["### Prévia dos stories", "",
                   "| " + " | ".join(x["horario"].replace(":", "h") for x in prontos) + " |",
                   "|" + "---|" * len(prontos),
                   "| " + " | ".join(f'<img src="{RAW}/{x["previa"]}" width="200">' for x in prontos) + " |", ""]
    if dia:
        linhas += [f"**Tema do post:** {dia['tema']}", "", f"**Por quê:** {dia['porque']}", ""]
    if pauta.get("foco_da_semana"):
        linhas += [f"**Foco da semana:** {pauta['foco_da_semana']}", ""]
    linhas += ["O redator pode melhorar o gancho e o revisor pode mudar detalhes; se o revisor barrar, nada vai ao ar.", ""]

    ontem = (hoje - timedelta(days=1)).isoformat()
    saiu = [h for h in ler_json(HISTORICO, []) if h.get("data", "")[:10] == ontem and not h.get("excluido")]
    linhas.append(f"### O que saiu ontem ({(hoje - timedelta(days=1)).strftime('%d/%m')})")
    if saiu:
        for h in saiu:
            hora = h["data"][11:16]
            if h.get("tipo") == "post":
                link = f" — [ver]({h['permalink']})" if h.get("permalink") else ""
                linhas.append(f"- {hora} · {FORMATOS.get(h.get('formato'), h.get('formato'))}: \"{_limpo(h.get('gancho'))}\"{link}")
            else:
                linhas.append(f"- {hora} · Story ({(h.get('pilar') or '').replace('story: ', '')}): \"{_limpo(h.get('gancho'))}\"")
    else:
        linhas.append("- nada publicado")
    linhas += ["", "Para pedir um post específico hoje: Actions → Instagram diário → Run workflow → campo \"pedido\"."]
    return "\n".join(linhas)


def main():
    texto = montar()
    destino = RAIZ / "relatorios" / "aviso-do-dia.md"
    destino.parent.mkdir(exist_ok=True)
    destino.write_text(texto, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
