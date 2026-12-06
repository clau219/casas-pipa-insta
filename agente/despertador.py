# -*- coding: utf-8 -*-
"""Despertador: garante o horário das publicações apesar dos atrasos do agendamento do GitHub.

O cron do GitHub Actions pode atrasar horas. Por isso o despertador é agendado várias vezes,
começando ~2h antes do horário. A primeira tentativa que chegar espera até a hora certa e dispara
o workflow de verdade (que leva ~3 min). As outras veem que ele já foi disparado e não fazem nada.
Se todas atrasarem, a primeira que chegar dentro da janela (até --ate) dispara na hora em que chegar.

    python -m agente.despertador --workflow instagram-diario.yml --hora 18:00 --ate 23:00
    python -m agente.despertador --workflow stories.yml --hora 09:00 --ate 12:00 --slot
"""
import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime

from .config import agora


def _gh(*args):
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True,
                          env={**os.environ, "GH_REPO": os.environ.get("GITHUB_REPOSITORY", "")}).stdout


def ja_disparado(workflow, titulo):
    runs = json.loads(_gh("run", "list", "--workflow", workflow, "--limit", "30", "--json", "displayTitle"))
    return any(r["displayTitle"] == titulo for r in runs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workflow", required=True)
    ap.add_argument("--hora", required=True, help="HH:MM em Brasília")
    ap.add_argument("--ate", required=True, help="depois disso (HH:MM em Brasília) não dispara mais hoje")
    ap.add_argument("--slot", action="store_true", help="passa o horário como slot do story")
    ap.add_argument("--sem-modo", action="store_true", help="o workflow não tem o campo 'modo'")
    ap.add_argument("--teste", action="store_true", help="só mostra o que faria")
    a = ap.parse_args()

    agora_ = agora()
    hoje = agora_.date()
    alvo = datetime.combine(hoje, datetime.strptime(a.hora, "%H:%M").time(), agora_.tzinfo)
    limite = datetime.combine(hoje, datetime.strptime(a.ate, "%H:%M").time(), agora_.tzinfo)
    titulo = f"Automático {hoje.isoformat()} {a.hora}"

    if agora_ > limite:
        print(f"{agora_:%H:%M}: passou da janela ({a.ate}) do horário {a.hora}; nada a fazer hoje.")
        return
    if a.teste:
        print(f"Esperaria {max(0, (alvo - agora_).total_seconds()) / 60:.0f} min e dispararia '{titulo}'.")
        return
    if ja_disparado(a.workflow, titulo):
        print(f"'{titulo}' já foi disparado por outra tentativa.")
        return
    espera = (alvo - agora_).total_seconds()
    if espera > 0:
        print(f"Esperando até {a.hora} ({espera / 60:.0f} min)...", flush=True)
        time.sleep(espera)
    if ja_disparado(a.workflow, titulo):
        print(f"'{titulo}' já foi disparado enquanto eu esperava.")
        return
    campos = ["-f", f"origem={titulo}"] + ([] if a.sem_modo else ["-f", "modo=publicar"])
    if a.slot:
        campos += ["-f", f"slot={a.hora}"]
    _gh("workflow", "run", a.workflow, "--ref", os.environ.get("GITHUB_REF_NAME", "main"), *campos)
    print(f"{agora():%H:%M}: disparado '{titulo}'.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
