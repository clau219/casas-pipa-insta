# -*- coding: utf-8 -*-
"""Ideias de post que o dono aprovou na aba Ideias do Hub: a mais antiga da fila vira a pauta do dia.
Sem internet, sem fila ou com erro, devolve None e a agência segue a pauta normal.

    python -m agente.ideias      # mostra a próxima da fila
"""
import json
import re
import sys
import urllib.request

from .config import DADOS, HISTORICO, agora, gravar_json, ler_json

URL = "https://ovcetvmvbeskgonjruvq.supabase.co/functions/v1/ideias?marca=casas"
BARRADAS = DADOS / "ideias-barradas.json"


def _fila():
    try:
        with urllib.request.urlopen(URL, timeout=10) as r:
            return json.loads(r.read(200_000).decode("utf-8")).get("ideias", [])
    except Exception as e:  # o Hub fora do ar nunca pode travar o post do dia
        print(f"aviso: ideias aprovadas não lidas: {e}", file=sys.stderr)
        return []


def pauta():
    """A próxima ideia aprovada no formato da pauta do dia, ou None."""
    feitas = {h.get("ideia") for h in ler_json(HISTORICO, [])} | set(ler_json(BARRADAS, {}))
    for i in _fila():
        if re.fullmatch(r"[0-9a-f-]{36}", str(i.get("id"))) and i["id"] not in feitas and i.get("orientacao"):
            return {"data": agora().date().isoformat(), "ideia": i["id"], "tema": str(i.get("titulo", ""))[:140],
                    "orientacao": str(i["orientacao"])[:2500],
                    "porque": "Ideia aprovada pelo dono da marca: siga o tema, o gancho e as mídias dela, dentro das regras de sempre."}
    return None


def barrar(ideia, motivo):
    """A equipe não conseguiu um post aprovado com esta ideia: sai da fila e o Hub mostra o motivo."""
    b = ler_json(BARRADAS, {})
    b[ideia] = {"em": agora().isoformat(), "motivo": str(motivo)[:400]}
    gravar_json(BARRADAS, b)


if __name__ == "__main__":
    print(json.dumps(pauta(), ensure_ascii=False, indent=1))
