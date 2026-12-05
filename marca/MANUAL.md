# Casas em Pipa: manual de identidade visual (Instagram)

![Painel da marca](manual.png)

## Conceito: modernismo tropical
A marca vem da arquitetura das próprias casas: o **cobogó** (tijolo vazado), as **cores fortes**
(parede terracota, móveis amarelos, fachada azul) e a luz quente do fim de tarde em Pipa.
O resultado parece uma revista de viagem: fundo cor de papel, títulos em serifa e fotos bem tratadas.
Nada de caixas pretas genéricas nem de fontes de "promoção".

## Assinatura
- **Símbolo**: a casinha sobre as ondas, o mesmo do site. Na cor terracota, ou na cor da casa.
- **Nome**: *Casas em Pipa*, em Fraunces, com "Pipa" em itálico terracota.
- **Perfil**: use o símbolo terracota sobre fundo areia como foto de perfil (`marca/perfil.png`).

## Cores
| Cor | Hex | Uso |
|---|---|---|
| Terracota | #B04A26 | cor-mãe da marca · Casa Terracota |
| Ocre | #C98A1B (texto: #96620C) | Casa Frida |
| Azul Pipa | #2A6585 | Casa Azul |
| Areia | #FAF6F0 | fundos, cartões, painéis |
| Areia funda | #F1E8DC | cobogó suave, detalhes |
| Tinta | #231A15 | texto |

Regra das cores: **cada casa tem a sua cor**. O selo, a ênfase e a faixa de cobogó seguem a casa da foto.

## Tipografia
- **Fraunces** (serifa), para títulos e legendas na tela. A ênfase vai em *itálico*, na cor da casa,
  com **uma** ênfase por texto (no plano: `*palavra*`).
- **Inter**, para rótulos em CAIXA-ALTA espaçada ("PRAIA DA PIPA · RN"), selos, contador e apoio.
- Nunca usar outra fonte, contorno grosso, sombra dura ou texto todo em caixa-alta nos títulos.

## Grafismos
- **Cobogó**: padrão de quadrados com círculo vazado. Aparece como faixa abaixo do gancho, no topo da
  cartela final e, em areia sobre areia, como textura de fundo dos cartões.
- **Selo da casa**: pílula na cor da casa com o nome em Inter.
- **Onda**: traço fino, ondulado, usado como separador nos stories.

## Tratamento de foto
Um pouco mais de contraste (+5%) e de cor (+8%), com luz levemente quente. Sem filtros pesados.
Fotos horizontais nunca são esticadas no vertical: viram **cartão** arredondado sobre fundo areia.

## Formatos
**Reels (1080×1920)**
1. Capa: foto em tela cheia, com um painel areia no topo, rótulo "PRAIA DA PIPA · RN", gancho em
   Fraunces e faixa de cobogó na cor da casa. O painel fica dentro do recorte 3:4 da grade.
2. Cenas: zoom lento alternando aproximar e afastar; selo da casa e legenda em Fraunces branca,
   alinhada à esquerda, acima da área dos botões do Instagram. A legenda entra subindo com fade.
3. Transições em fade de 0,35 s.
4. Cartela final (2,8 s): cobogó, símbolo, "Casas em *Pipa*", botão "Reserve direto pelo WhatsApp",
   número e "link na bio".

**Carrossel (1080×1350)**: capa editorial (foto emoldurada + rótulo + título + assinatura +
"arraste →"); slides com foto cheia, contador e cartão areia com selo e texto; slide final de reserva.

**Story (1080×1920)**: foto cheia com cartão areia embaixo (casa, texto, onda e "link na bio") e
símbolo no topo.

## Áreas seguras
- Reels: nada importante acima de 250 px (interface do Instagram) nem abaixo de 1500 px (legenda e
  botões); deixe 170 px livres à direita.
- Grade do perfil: a capa é recortada em 3:4 (de 240 px a 1680 px), por isso o gancho fica nessa faixa.

## Onde isso vive no código
`agente/marca.py` (cores, fontes, símbolo, cobogó, texto) e `agente/renderizar.py` (layouts).
Para regerar este painel: `python -m agente.manual_marca`.
