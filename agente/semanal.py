# -*- coding: utf-8 -*-
"""Reunião semanal da agência: o analista fecha a semana e o estrategista monta a próxima.

    python -m agente.semanal        # grava relatorios/, dados/aprendizados.md, dados/pauta-semana.json
                                    # e relatorios/ultimo-aviso.md (texto do aviso enviado ao anfitrião)
"""
from .analista import RELATORIOS, analisar
from .estrategista import em_markdown, planejar_semana


def main():
    relatorio = analisar()
    print(f"Analista: {relatorio}")
    pauta = planejar_semana()
    print("Estrategista: pauta da semana pronta")
    aviso = (relatorio.read_text(encoding="utf-8")
             + "\n\n---\n\n## Pauta dos próximos 7 dias\n\n" + em_markdown(pauta)
             + "\n\n_Quer mudar algo? Edite `dados/pauta-semana.json` ou use o campo \"pedido\" ao rodar "
               "o Instagram diário. Esta pauta entra no ar sozinha._\n")
    (RELATORIOS / "ultimo-aviso.md").write_text(aviso, encoding="utf-8")
    print(aviso)


if __name__ == "__main__":
    main()
