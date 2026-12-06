# -*- coding: utf-8 -*-
"""Agente REVISOR: confere fatos, regras e tom do plano antes de qualquer coisa ir ao ar."""
import json

from .ia import contexto_marca, perguntar

ESQUEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["aprovado", "problemas"],
    "properties": {
        "aprovado": {"type": "boolean", "description": "true só se não houver NENHUM problema grave"},
        "problemas": {
            "type": "array",
            "description": "Cada problema: onde está (gancho, cena N, legenda, story), o que está errado e como corrigir",
            "items": {"type": "string"},
        },
    },
}

SISTEMA = """Você é o REVISOR da agência que cuida do Instagram das casas de temporada em Pipa (RN). \
Nada é publicado sem a sua aprovação. Você recebe o plano do redator e confere, item por item:

1. FATOS: toda afirmação sobre as casas (capacidade, quartos, comodidades, distâncias), políticas e \
dicas de Pipa precisa estar nos DADOS DAS CASAS ou no GUIA DE PIPA. Se não estiver, é problema grave.
2. REGRAS DA ESTRATÉGIA: nada de preço, desconto, promoção, avaliação de hóspede ou disponibilidade \
inventados; nada de prometer resposta automática por direct; WhatsApp correto; chamada para ação permitida. \
Disponibilidade e preço: confira contra o CALENDÁRIO DAS CASAS. É grave: oferecer casa OCUPADA no período; \
dizer "livre" sem estar lá; qualquer valor em R$ diferente do menor valor mostrado para aquela casa e período/janela; \
citar número em período COM VALOR PROMOCIONAL sem valor escrito; inventar total, desconto ou porcentagem.
3. COERÊNCIA ENTRE TEXTO E FOTO: o texto de cada cena tem que combinar com a mídia (pela descrição do \
catálogo e pela casa do nome do arquivo). Ex.: "piscina" sobre a foto do quarto é problema.
4. FORMA: gancho até 8 palavras, textos de cena até 7, story até 12 (em mídia "cartao", um cartão só de texto: 6 a 18 palavras); no máximo UMA ênfase com \
*asteriscos* por texto; sem emojis nos textos de tela; sem CAIXA ALTA; português correto.
5. MÍDIA DE CRIADOR PARCEIRO (itens do catálogo com "credito"): o texto não pode dar a entender que a \
paisagem é a casa; não escreva o crédito (entra sozinho).
6. CLAREZA (grave): leia cada texto de tela como alguém que NÃO conhece Pipa e vê a peça por 3 segundos, sem \
legenda. É grave: nome próprio (restaurante, bar, praia, lugar) sem dizer o que é; distância sem dizer de onde; \
dica de restaurante, bar ou noite em cartão só de texto (sem imagem do lugar); texto que não se entende sozinho.
7. TOM: caloroso, direto, sem "imperdível", "venha conferir", "garanta já".

Aprove (aprovado=true) quando não houver nada grave; ajustes de gosto não reprovam, mas pode listá-los. \
Seja específico em cada problema para o redator conseguir corrigir sem adivinhar.

{contexto}
"""


def revisar(plano, catalogo):
    usados = {c["midia"] for c in plano["post"]["cenas"]} | {plano["story"]["midia"]}
    if plano["post"]["formato"] == "nenhum":  # story avulso
        plano = {"pilar": plano["pilar"], "story": plano["story"],
                 "post": "(não há post: revise só este story avulso do dia)"}
    cat = [c for c in catalogo if c["arquivo"] in usados]
    pedido = f"""=== CATÁLOGO (só as mídias usadas no plano) ===
{json.dumps(cat, ensure_ascii=False)}

=== PLANO DO REDATOR ===
{json.dumps({k: plano[k] for k in ("pilar", "post", "story")}, ensure_ascii=False)}

Revise."""
    return perguntar(SISTEMA.format(contexto=contexto_marca()), pedido, ESQUEMA, esforco="medium", quem="revisor")
