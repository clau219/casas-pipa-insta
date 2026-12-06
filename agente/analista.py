# -*- coding: utf-8 -*-
"""Agente ANALISTA: lê as métricas, escreve o relatório semanal e atualiza dados/aprendizados.md.

    python -m agente.analista            # grava relatorios/AAAA-MM-DD.md e dados/aprendizados.md
"""
import json
import os
import sys
from datetime import timedelta

from .config import DADOS, HISTORICO, RAIZ, agora, gravar_json, ler_json
from .config import MODELO
from .ia import perguntar

RELATORIOS = RAIZ / "relatorios"
APRENDIZADOS = DADOS / "aprendizados.md"

ESQUEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["relatorio", "aprendizados"],
    "properties": {
        "relatorio": {"type": "string", "description": "Relatório em Markdown para o anfitrião"},
        "aprendizados": {"type": "string", "description": "Lista curta (até 10 itens) em Markdown, para a equipe"},
    },
}

SISTEMA = """Você é o ANALISTA da agência que cuida do Instagram @casafridapipa (casas de temporada em \
Pipa). Toda semana você escreve duas coisas:

1. RELATÓRIO para o anfitrião (o dono, que não é de marketing): português simples, curto, sem jargão. \
   Estrutura: "Resumo em 3 linhas"; "Números da semana" (tabela pequena: posts, alcance, salvamentos, \
   compartilhamentos, comentários, comparando com a semana anterior quando houver); "O que funcionou" e \
   "O que não funcionou" (citando o post pelo gancho e o link); "O que vamos fazer na próxima semana" \
   (3 ações). Se faltar métrica (ex.: alcance não disponível por permissão da Meta), diga isso em uma \
   linha e trabalhe com o que tem. Nunca invente número.
2. APRENDIZADOS para a equipe (estrategista e redator): regras práticas tiradas dos dados, acumulando \
   com os aprendizados anteriores (mantenha os que continuam valendo, corrija os que os dados desmentiram). \
   Com poucos dados, seja honesto: escreva hipóteses a testar, não conclusões."""


def _soma(posts, chave):
    vals = [(p.get("metricas") or {}).get(chave) for p in posts]
    vals = [v for v in vals if isinstance(v, (int, float))]
    return sum(vals) if vals else None


def analisar():
    historico = ler_json(HISTORICO, [])
    if os.environ.get("IG_ACCESS_TOKEN"):
        from .gerar import atualizar_metricas
        atualizar_metricas(historico)
        gravar_json(HISTORICO, historico)

    hoje = agora()
    sem = (hoje - timedelta(days=7)).isoformat()
    ant = (hoje - timedelta(days=14)).isoformat()
    posts = [h for h in historico if h.get("tipo") == "post" and not h.get("excluido")]
    esta = [p for p in posts if p["data"] >= sem]
    anterior = [p for p in posts if ant <= p["data"] < sem]
    chaves = ["reach", "views", "saved", "shares", "comentarios", "curtidas", "total_interactions"]
    resumo = {
        "esta_semana": {k: _soma(esta, k) for k in chaves} | {"posts": len(esta)},
        "semana_anterior": {k: _soma(anterior, k) for k in chaves} | {"posts": len(anterior)},
    }
    detalhes = [{k: p.get(k) for k in ("data", "formato", "pilar", "gancho", "permalink", "metricas")} for p in esta]
    previos = APRENDIZADOS.read_text(encoding="utf-8") if APRENDIZADOS.exists() else "(nenhum ainda)"
    pauta = ler_json(DADOS / "pauta-semana.json")

    pedido = f"""Hoje é {hoje.strftime('%d/%m/%Y')}.

=== TOTAIS ===
{json.dumps(resumo, ensure_ascii=False)}

=== POSTS DESTA SEMANA ===
{json.dumps(detalhes, ensure_ascii=False)}

=== HISTÓRICO COMPLETO DE POSTS (para tendência) ===
{json.dumps([{k: p.get(k) for k in ("data", "formato", "pilar", "gancho", "metricas")} for p in posts[-40:]], ensure_ascii=False)}

=== PAUTA QUE O ESTRATEGISTA TINHA PLANEJADO ===
{json.dumps(pauta, ensure_ascii=False) if pauta else "(nenhuma)"}

=== APRENDIZADOS ANTERIORES ===
{previos}

Escreva o relatório e os aprendizados."""
    r = perguntar(SISTEMA, pedido, ESQUEMA, esforco="high", modelo=MODELO, quem="analista")
    RELATORIOS.mkdir(exist_ok=True)
    arq = RELATORIOS / f"{hoje.date().isoformat()}.md"
    arq.write_text(f"# Relatório semanal — {hoje.strftime('%d/%m/%Y')}\n\n{r['relatorio']}\n", encoding="utf-8")
    APRENDIZADOS.write_text(f"Atualizado em {hoje.strftime('%d/%m/%Y')}.\n\n{r['aprendizados']}\n", encoding="utf-8")
    return arq


if __name__ == "__main__":
    arq = analisar()
    print(arq.read_text(encoding="utf-8"))
    sys.exit(0)
