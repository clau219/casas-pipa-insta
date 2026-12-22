# -*- coding: utf-8 -*-
"""Agente ESTRATEGISTA: monta a pauta dos próximos 7 dias em dados/pauta-semana.json.

    python -m agente.estrategista
"""
import json
from datetime import timedelta

from .config import DADOS, HISTORICO, agora, gravar_json, ler_json
from .config import MODELO
from .ia import contexto_marca, perguntar
from .planejar import catalogo_midia, resumo_historico

PAUTA = DADOS / "pauta-semana.json"
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]

ESQUEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["foco_da_semana", "dias"],
    "properties": {
        "foco_da_semana": {"type": "string", "description": "Uma ou duas frases: o objetivo da semana e por quê"},
        "dias": {
            "type": "array",
            "description": "Exatamente 7 itens, um por data, na ordem",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["data", "formato", "pilar", "casa", "tema", "gancho_sugerido", "midias_sugeridas", "porque"],
                "properties": {
                    "data": {"type": "string", "description": "AAAA-MM-DD"},
                    "formato": {"type": "string", "enum": ["reels"]},
                    "pilar": {"type": "string"},
                    "casa": {"type": "string", "enum": ["casa-terracota", "casa-frida", "casa-azul", "pipa"],
                             "description": "O tema do Reels: UMA casa, ou \"pipa\" (só paisagens de banco)"},
                    "tema": {"type": "string", "description": "O assunto do post em uma frase"},
                    "gancho_sugerido": {"type": "string", "description": "A frase da capa: 3 a 7 palavras, diz o tema, UMA ênfase com *asteriscos*"},
                    "midias_sugeridas": {"type": "array", "items": {"type": "string"},
                                         "description": "Arquivos do catálogo que combinam (o redator pode trocar)"},
                    "porque": {"type": "string"},
                },
            },
        },
    },
}

SISTEMA = """Você é o ESTRATEGISTA da agência que cuida do Instagram das casas de temporada em Pipa (RN). \
Toda segunda você monta a pauta dos próximos 7 dias, que o redator vai executar dia a dia.

Monte uma semana equilibrada e com intenção:
- todo post é um REELS DE UM TEMA com uma frase só na capa (modelo escolhido pelo anfitrião em 07/12/2026): ou o \n  dia numa casa (só fotos dela), ou um tema de Pipa (só paisagens de banco). Nunca misture casa com banco nem duas casas;
- siga o rodízio de pilares e distribua: cada casa pelo menos 2 vezes na semana, Pipa 1 ou 2 vezes;
- pense no calendário: férias, Réveillon, Carnaval e feriados prolongados devem ser anunciados 4 a 8 \
  semanas antes; diga no "porque" quando um post serve a uma data;
- aprenda com as métricas e com os aprendizados do analista: repita o que trouxe alcance, salvamentos e \
  compartilhamentos; abandone o que não funcionou;
- evite repetir ganchos e mídias usados nas últimas semanas;
- só sugira fatos que estão nos DADOS e só arquivos que estão no CATÁLOGO.
Escreva em português do Brasil.

{contexto}
"""


def planejar_semana():
    hoje = agora().date()
    datas = [hoje + timedelta(days=i) for i in range(7)]
    historico = ler_json(HISTORICO, [])
    hist_txt, uso = resumo_historico(historico, dias=45)
    catalogo = catalogo_midia()
    for item in catalogo:
        item["usos_45_dias"] = uso.get(item["arquivo"], 0)
    lista = ", ".join(f"{d.isoformat()} ({DIAS[d.weekday()]})" for d in datas)
    pedido = f"""Hoje é {hoje.strftime('%d/%m/%Y')}. Monte a pauta para estas datas: {lista}.

=== CATÁLOGO DE MÍDIA ===
{json.dumps(catalogo, ensure_ascii=False)}

=== HISTÓRICO (últimos 45 dias, com métricas) ===
{hist_txt}"""
    pauta = perguntar(SISTEMA.format(contexto=contexto_marca()), pedido, ESQUEMA, esforco="high", modelo=MODELO,
                      quem="estrategista")
    pauta["criada_em"] = agora().isoformat()
    gravar_json(PAUTA, pauta)
    return pauta


def pauta_de_hoje():
    from . import campanha
    if campanha.ativa():
        return campanha.pauta()
    pauta = ler_json(PAUTA)
    if not pauta:
        return None
    hoje = agora().date().isoformat()
    return next((d for d in pauta.get("dias", []) if d.get("data") == hoje), None)


def em_markdown(pauta):
    linhas = [f"**Foco da semana:** {pauta['foco_da_semana']}", "",
              "| Data | Formato | Casa | Tema | Gancho |", "|---|---|---|---|---|"]
    for d in pauta["dias"]:
        linhas.append(f"| {d['data'][8:10]}/{d['data'][5:7]} | {d['formato']} | {d['casa']} | {d['tema']} | {d['gancho_sugerido']} |")
    return "\n".join(linhas)


if __name__ == "__main__":
    p = planejar_semana()
    print(em_markdown(p))
