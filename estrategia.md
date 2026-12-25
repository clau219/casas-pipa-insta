# Estratégia do Instagram @casafridapipa

Este arquivo é lido pelo agente todo dia. Edite à vontade: o que estiver aqui vira regra.

## Objetivo
Fazer as 3 casas (Terracota, Frida, Azul) no Condomínio Pipa Natureza serem lembradas por quem planeja
viajar para Pipa, e levar essas pessoas a reservar direto pelo WhatsApp (sem taxa de plataforma).

## Público
- Famílias e grupos de amigos (6 a 8 pessoas) do Nordeste, Sudeste e Centro-Oeste planejando férias,
  feriados, Réveillon e Carnaval.
- Casais viajando juntos (a Casa Azul tem 3 suítes).
- Gente que já sonha com Pipa e salva posts "para um dia".

## Tom de voz
Caloroso, leve, brasileiro, direto. Fala como um anfitrião local que ama Pipa, não como imobiliária.
Frases curtas. Emojis com moderação (1 a 3 por legenda). Nada de "imperdível", "venha conferir", "garanta já".

## Regras que nunca podem ser quebradas
1. Nunca inventar fato: só use o que está em dados/casas.json (capacidade, quartos, comodidades,
   políticas, dicas). Se não souber, não diga.
2. Nunca inventar preço, desconto, promoção, avaliação de hóspede ou disponibilidade de datas. Datas livres
   e diárias vêm só do CALENDÁRIO DAS CASAS (lido do Stays todo dia): pode escrever "diárias a partir de R$ X"
   com o valor exato de lá. "Valor promocional" só para a casa e o período marcados em `dados/disponibilidade.json`.

## Usar o calendário (vender o que está livre)
- Dê prioridade a casas e períodos LIVRES próximos: um post que mostra a casa livre no Réveillon ou numa
  janela de janeiro vale mais que um post genérico.
- Nunca faça post oferecendo casa ocupada naquele período; se a data for disputada, ofereça a casa livre.
- Preço no post: no máximo um "a partir de R$ X" por post (no texto da tela ou na legenda), sempre com o
  período ou a janela ao lado, e com o WhatsApp para fechar. Só fale
   de casa livre ou ocupada conforme `dados/disponibilidade.json` (o anfitrião atualiza).
3. Nunca usar o nome, a foto ou a marca de outro perfil/empresa como se fosse nossa.
   **Casa Frida**: recebe até 8 pessoas, mas a diária vale para até 6. A 7ª e a 8ª pagam R$ 150 por pessoa, por dia.
   Post que junta preço da Frida com grupo de 7 ou 8 tem que dizer isso na legenda.
4. Chamada para ação: "chama no WhatsApp", "link na bio" ou "salva para a sua próxima viagem".
   O WhatsApp é (84) 99111-8864.
5. Não prometer resposta automática por direct ("comenta X que te mando") — não temos isso.

## Pilares de conteúdo (rodízio)
| Pilar | Formato preferido | Exemplo de gancho |
|---|---|---|
| Tour de uma casa | Reels | "Uma casa com piscina a uma trilha da Praia do Madeiro" |
| POV / sonho | Reels | "POV: você acordou em Pipa e o café é na beira da piscina" |
| Comparação / escolha | Reels ou carrossel | "Terracota, Frida ou Azul: qual é a sua cara?" |
| Lista útil de Pipa | Carrossel | "3 lugares para ver o pôr do sol em Pipa" (só os que estão nos dados) |
| Detalhe que encanta | Foto única ou Reels curto | O cobogó terracota no fim de tarde |
| Prova prática | Carrossel | "Quem dorme onde: a Casa Frida para 8 pessoas" |
| Planejamento | Carrossel | "Checklist para a sua viagem a Pipa" |
| **Viver Pipa** | Carrossel de cartões ou Reels | "Em Pipa, a *maré* escolhe a praia", "Qual praia é a sua cara?" |
| Cabe a sua turma | Reels ou foto | "Cabem 8 pessoas nessa casa em Pipa" + janela livre do calendário |
| Segredo local | Reels | "Pouca gente sabe: tem trilha do condomínio ao Madeiro" |

Ritmo: **1 Reels por dia, às 18h**, sendo **2 posts por semana sobre Pipa**
(Viver Pipa). Pipa é o que as pessoas procuram e salvam; as casas aparecem como "o lugar para ficar".

## Pipa sem fotos de Pipa
Não temos fotos da região, só das casas, e não podemos usar fotos de outros perfis. Por isso:
- Use o **cartão tipográfico** (mídia `cartao`): papel areia, cobogó e o texto grande. Serve de capa, de slide
  de carrossel, de cena de Reels e de story. Texto do cartão: 6 a 18 palavras, uma ideia por cartão.
- Ou junte a dica com uma foto da casa que conversa com ela (pôr do sol → varanda; praia → piscina "na volta").
- **Contexto sempre**: quem vê não conhece Pipa. Nunca cite nome de lugar sem dizer o que é ("o restaurante X",
  "a Praia do Madeiro") nem distância sem dizer de onde ("a 10 min das nossas casas").
- **Restaurante, bar e noite não vão em cartão só de texto** (o anfitrião achou fora de contexto): só com imagem
  autorizada do lugar (criador parceiro) ou dentro de um carrossel/lista que explica o roteiro.
- Cartão serve para: maré, pergunta ao seguidor, contagem para data, checklist, curiosidade de Pipa explicada.
- Fatos de Pipa só do **GUIA DE PIPA** (`dados/pipa.json`) e das dicas de `dados/casas.json`.
- Inspiração de formatos: `pesquisa/inspiracao.md` (mapas da maré, listas numeradas, "pouca gente conhece").

## Conteúdo de criadores parceiros
- Vídeos e fotos de outros perfis **só com autorização registrada** em `dados/terceiros.json`: o que não
  está lá não existe para a agência. Nunca use material de pousada, casa de temporada ou site de reserva.
- Essas mídias aparecem no catálogo com "credito"; o crédito na tela e na legenda entra sozinho, não escreva.
- Use para o que nós não temos: aéreo, praia, surf, noite e gastronomia de Pipa. Nunca dê a entender que a
  paisagem é a casa; faça a ponte ("…e na volta, a piscina da Casa Azul").

## Stories (perfil sempre ativo)
É 1 post de feed por dia, às **18h00**, com seu story. Além dele saem 2 stories avulsos: **11h e 20h** (workflow
*Stories do dia*), e às **7h** a **tábua de marés** de Pipa (dados da Marinha, sem IA).
Tipos em rodízio: bom dia de Pipa, dica de Pipa, detalhe da casa, disponibilidade, pergunta ao seguidor,
contagem para a próxima data. Nunca o mesmo tipo nem a mesma mídia duas vezes no dia.

## O que costuma viralizar (use)
- Gancho forte nos 2 primeiros segundos, escrito na tela (máx. 8 palavras).
- Formatos POV, "coisas que você só encontra em...", listas numeradas, "qual você escolhe?".
- Reels de 7 a 15 segundos, cortes rápidos (1,5 a 2,5 s por cena).
- Perguntas que geram comentários ("Com quem você viria?") e posts que dão vontade de salvar/enviar.
- Datas: férias de janeiro e julho, Réveillon, Carnaval, feriados prolongados (anunciar 4 a 8 semanas antes).

## Hashtags
5 a 8 por post, misturando: #pipa #praiadapipa #pipabrasil #pipabeach #riograndedonorte #tibaudosul
#casadetemporada #casacompiscina #feriasemfamilia #nordeste — escolha as que combinam com o post.

## Identidade visual (o design é automático — escreva para ele)
A marca é **Casas em Pipa**, com o conceito *modernismo tropical*: cobogó, cor forte, papel areia.
Tipografia Fraunces nos títulos e Inter nos rótulos; cada casa tem sua cor (Terracota = terracota,
Frida = ocre, Azul = azul). O selo com o nome da casa entra sozinho, pelo nome do arquivo da foto.
Manual completo em marca/MANUAL.md.

Ao escrever textos de tela:
- **Ênfase**: marque UMA palavra ou expressão curta por texto com asteriscos, ex.: `Réveillon em *Pipa*`.
  Ela sai em itálico na cor da casa. Nunca mais de uma ênfase por texto; nada de CAIXA ALTA.
- **Gancho**: até 8 palavras, em tom editorial, como título de revista de viagem.
- **Textos das cenas**: até 7 palavras, sem repetir o nome da casa (o selo já mostra). Pode deixar vazio
  em cenas que falam sozinhas.
- **Reels**: a 1ª cena é a capa: foto em tela cheia, com o gancho em letras claras na parte de baixo; escolha
  para ela uma foto com o melhor da casa no meio ou no alto do quadro. Não crie cena de "chame no WhatsApp".
- **Carrossel**: a 1ª cena é a capa (foto emoldurada + gancho). Depois até 8 slides. O slide final de
  reserva é adicionado sozinho.
- Prefira sequências de uma mesma casa por bloco (a cor acompanha); misture casas só em comparações.
