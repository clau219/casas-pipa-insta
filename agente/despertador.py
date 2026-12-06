# -*- coding: utf-8 -*-
"""Despertador: garante o horário das publicações apesar dos atrasos do agendamento do GitHub.

O cron do GitHub Actions atrasa horas. O gatilho principal é EXTERNO: o cron-job.org chama o
workflow "Relógio" (relogio.yml) nos horários da AGENDA; o relógio roda `--agora`, que descobre
qual horário é este e dispara o workflow certo (disparo manual/API começa em segundos).
Os despertadores com cron do GitHub (despertador-*.yml) ficam de reserva: chegam cedo, esperam a
hora, e não fazem nada se o horário já foi disparado (título "Automático DATA HORA").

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
    ("aviso-diario.yml", "07:15", "08:40", {"sem_modo": True}),
    ("stories.yml", "09:00", "12:00", {"slot": True}),
    ("stories.yml", "12:30", "15:00", {"slot": True}),
    ("stories.yml", "15:30", "17:30", {"slot": True}),
    ("instagram-diario.yml", "18:00", "23:00", {}),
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
    """Relógio: dispara o horário da agenda que está valendo agora (o mais recente dentro da janela)."""
    agora_ = agora()
    valendo = [x for x in AGENDA if _hora(x[1], agora_) - ANTECEDENCIA <= agora_ <= _hora(x[2], agora_)]
    if not valendo:
        print(f"{agora_:%H:%M}: nenhum horário da agenda agora.")
        return
    wf, hora, ate, op = valendo[-1]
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
