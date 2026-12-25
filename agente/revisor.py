# -*- coding: utf-8 -*-
"""Agente REVISOR: confere fatos, regras e tom do plano antes de qualquer coisa ir ao ar."""
import json

from .config import MODELO
from .ia import contexto_marca, perguntar

ESQUEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["graves", "ajustes"],
    "properties": {
        "graves": {
            "type": "array",
            "description": "SÓ problemas graves (quebram as regras 1 a 6). Cada um: onde está (gancho, cena N, legenda, "
                           "story), o que está errado e como corrigir. Vazio = aprovado.",
            "items": {"type": "string"},
        },
        "ajustes": {
            "type": "array",
            "description": "Sugestões de gosto, que NÃO impedem a publicação. Não liste o que está certo.",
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
citar número em período COM VALOR PROMOCIONAL sem valor escrito; \
dar preço da Casa Frida para 7 ou 8 pessoas sem dizer que a diária vale até 6 e que a 7ª e a 8ª pagam R$ 150 por pessoa, por dia; inventar total, desconto ou porcentagem.
3. REELS DE UM TEMA: o post do feed é um Reels com UMA história só. Todas as cenas são da MESMA casa, ou todas paisagens de Pipa (banco); misturar casa com banco ou duas casas é grave. Os textos de cena ficam vazios: a única frase é o GANCHO, que aparece na capa e tem que dizer o tema do vídeo e combinar com as imagens. Sem repetir foto. Confira a LEGENDA contra as imagens: falar de piscina sem nenhuma imagem de piscina, ou tratar paisagem de banco como se fosse a casa, é grave. No STORY, o texto tem que combinar com a mídia.
4. FORMA: gancho de 3 a 7 palavras; story até 12 (em mídia "cartao", um cartão só de texto: 6 a 18 palavras); no máximo UMA ênfase com \
*asteriscos* por texto; sem emojis nos textos de tela; sem CAIXA ALTA; português correto.
5. MÍDIA DE CRIADOR PARCEIRO (itens do catálogo com "credito"): o texto não pode dar a entender que a \
paisagem é a casa; não escreva o crédito (entra sozinho).
6. CLAREZA (grave): leia o gancho da capa e o texto do story como alguém que NÃO conhece Pipa e vê a peça por 3 segundos, sem \
legenda. É grave: nome próprio (restaurante, bar, praia, lugar) sem dizer o que é; distância sem dizer de onde; \
dica de restaurante, bar ou noite em cartão só de texto (sem imagem do lugar); texto que não se entende sozinho.
7. TOM: caloroso, direto, sem "imperdível", "venha conferir", "garanta já".

Separe bem: em "graves" entra só o que quebra as regras acima (fato fora dos DADOS, regra da estratégia, texto \
ou legenda que não combina com as imagens, forma fora do limite, falta de clareza grave, tom proibido). Tudo o que for gosto, \
melhoria ou "poderia ficar melhor" vai em "ajustes" e NÃO barra o post. Não liste itens que estão certos. \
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
    r = perguntar(SISTEMA.format(contexto=contexto_marca()), pedido, ESQUEMA, esforco="high", modelo=MODELO,
                  quem="revisor")
    # o revisor é o portão de qualidade: no Sonnet ele barrava posts por "ajustes de gosto"; fica no Opus
    # mesmo formato de antes para quem chama: aprovado = nenhum problema grave
    return {"aprovado": not r["graves"], "problemas": r["graves"] or r["ajustes"]}
