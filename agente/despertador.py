# -*- coding: utf-8 -*-
"""Despertador: garante o horário das publicações apesar dos atrasos do agendamento do GitHub.

O cron do GitHub Actions atrasa horas, então o gatilho é EXTERNO: o cron-job.org chama o workflow
"Relógio" (relogio.yml) a cada 30 min, das 07h00 às 21h30. O relógio roda `--agora`, que dispara cada
horário da AGENDA que está na janela e ainda não saiu hoje (título "Automático DATA HORA"); disparo por
API começa em segundos. Para mudar horários, mude só a AGENDA (horários em :00 ou :30).

    python -m agente.despertador --agora                 # usado pelo Relógio
    python -m agente.despertador --workflow stories.yml --hora 09:00 --ate 12:00 --slot
    python -m agente.despertador --agora --teste         # só mostra o que faria
"""
import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta

from .config import agora

# workflow, hora (Brasília), até quando ainda vale disparar, opções
AGENDA = [
    ("stories.yml", "07:00", "08:45", {"slot": True}),          # tábua de marés
    ("aviso-diario.yml", "07:30", "08:45", {"sem_modo": True}),  # programação do dia (e-mail)
    ("stories.yml", "09:00", "10:45", {"slot": True}),
    ("stories.yml", "11:00", "12:15", {"slot": True}),
    ("instagram-diario.yml", "12:30", "15:00", {"slot": True}),   # post 1 + story
    ("stories.yml", "15:30", "17:45", {"slot": True}),
    # ("instagram-diario.yml", "18:00", "19:45", {"slot": True}),   # post 2 + story  (PAUSADO 07/12: novo modelo de feed em aprovação)
    ("stories.yml", "20:00", "21:45", {"slot": True}),
]
ANTECEDENCIA = timedelta(minutes=10)  # o relógio pode chegar um pouco antes: espera a hora


def _gh(*args):
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True,
                          env={**os.environ, "GH_REPO": os.environ.get("GITHUB_REPOSITORY", "")}).stdout


def ja_disparado(workflow, titulo):
    runs = json.loads(_gh("run", "list", "--workflow", workflow, "--limit", "30", "--json", "displayTitle"))
    return any(r["displayTitle"] == titulo for r in runs)


def _hora(texto, base):
    return datetime.combine(base.date(), datetime.strptime(texto, "%H:%M").time(), base.tzinfo)


def disparar(workflow, hora, ate, slot=False, sem_modo=False, teste=False):
    agora_ = agora()
    alvo, limite = _hora(hora, agora_), _hora(ate, agora_)
    titulo = f"Automático {agora_.date().isoformat()} {hora}"
    if agora_ > limite:
        print(f"{agora_:%H:%M}: passou da janela ({ate}) do horário {hora}; nada a fazer.")
        return False
    if teste:
        print(f"Esperaria {max(0, (alvo - agora_).total_seconds()) / 60:.0f} min e dispararia "
              f"'{titulo}' em {workflow}.")
        return True
    if ja_disparado(workflow, titulo):
        print(f"'{titulo}' já foi disparado.")
        return False
    espera = (alvo - agora_).total_seconds()
    if espera > 0:
        print(f"Esperando até {hora} ({espera / 60:.0f} min)...", flush=True)
        time.sleep(espera)
        if ja_disparado(workflow, titulo):
            print(f"'{titulo}' já foi disparado enquanto eu esperava.")
            return False
    campos = ["-f", f"origem={titulo}"] + ([] if sem_modo else ["-f", "modo=publicar"])
    if slot:
        campos += ["-f", f"slot={hora}"]
    _gh("workflow", "run", workflow, "--ref", os.environ.get("GITHUB_REF_NAME", "main"), *campos)
    print(f"{agora():%H:%M}: disparado '{titulo}' em {workflow}.")
    return True


def agora_mesmo(teste=False):
    """Relógio: dispara cada horário da agenda que está na janela agora e ainda não saiu hoje
    (normalmente só o desta meia hora; se uma chamada falhou, recupera o que ficou para trás)."""
    agora_ = agora()
    valendo = [x for x in AGENDA if _hora(x[1], agora_) - ANTECEDENCIA <= agora_ <= _hora(x[2], agora_)]
    if not valendo:
        print(f"{agora_:%H:%M}: nenhum horário da agenda agora.")
    for wf, hora, ate, op in valendo:
        disparar(wf, hora, ate, teste=teste, **op)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agora", action="store_true", help="modo Relógio: descobre o horário pela agenda")
    ap.add_argument("--workflow")
    ap.add_argument("--hora", help="HH:MM em Brasília")
    ap.add_argument("--ate", help="depois disso (HH:MM em Brasília) não dispara mais hoje")
    ap.add_argument("--slot", action="store_true", help="passa o horário como slot do story")
    ap.add_argument("--sem-modo", action="store_true", help="o workflow não tem o campo 'modo'")
    ap.add_argument("--teste", action="store_true", help="só mostra o que faria")
    a = ap.parse_args()
    if a.agora:
        agora_mesmo(a.teste)
    else:
        disparar(a.workflow, a.hora, a.ate, a.slot, a.sem_modo, a.teste)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
