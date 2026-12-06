# Agência de Instagram com IA: como funciona (e como replicar)

Este guia explica a "agência" que cuida sozinha do Instagram **@casafridapipa** (Casas em Pipa). Uma equipe de
agentes de IA planeja, escreve, revisa, cria as peças visuais e publica todos os dias. O guia também diz o que
muda para replicar a agência em outra marca, como o Instagram da **Argila Lab**.

---

## 1. A ideia em uma frase

Todo dia, uma equipe de agentes (Claude) lê a estratégia, os dados e os resultados da marca. Ela escreve o post e
os stories, um revisor confere tudo e o código monta as imagens e vídeos com a identidade visual. Um diretor de
arte olha as peças prontas, e o post é publicado pela API oficial do Instagram. Tudo roda no **GitHub Actions**
(grátis), sem computador ligado.

```
 estratégia + dados + calendário + histórico/métricas
                     │
   segunda ──► ANALISTA ──► ESTRATEGISTA ──► pauta da semana
                     │
   07h00 ───► tábua de marés (dados da Marinha, sem IA) ─► story
   07h30 ───► REDATOR ─► REVISOR (veto) ─► ARTE (código) ─► DIRETOR DE ARTE ─► prévia por e-mail
                     │
   09h/11h/15h30/20h ─► stories planejados de manhã ─► publica
   12h30 e 18h ──► posts + stories aprovados de manhã ─► publica ─► histórico
```

---

## 2. A equipe (agentes)

Cada agente é **uma chamada ao Claude** com um papel, um prompt de sistema e uma resposta em **JSON com esquema
fixo** (`output_config.format = json_schema`). Assim o código sempre consegue ler o que o agente decidiu.

| Agente | Arquivo | Quando | Entrada | Saída |
|---|---|---|---|---|
| **Analista** | `agente/analista.py` | segunda | histórico com métricas (alcance, salvamentos, compartilhamentos) | relatório da semana + `dados/aprendizados.md` |
| **Estrategista** | `agente/estrategista.py` | segunda | estratégia, aprendizados, calendário, catálogo | `dados/pauta-semana.json` (7 dias: formato, pilar, tema, gancho, mídias) |
| **Redator** | `agente/planejar.py` | todo dia | pauta do dia, catálogo de mídia, histórico | plano: formato, gancho, cenas (mídia + texto), legenda, hashtags, story |
| **Revisor** | `agente/revisor.py` | todo dia | plano + catálogo | `{aprovado, problemas[]}`; **tem veto** |
| **Diretor de arte** | `agente/diretor_arte.py` | todo dia | **as imagens renderizadas** (visão) | `{aprovado, nota, problemas[]}` |
| **Redator de stories** | `agente/stories.py` | todo dia, de manhã | catálogo, stories recentes, post do dia | 4 stories (tipo, mídia, rótulo, texto), cada um revisado |
| **Publicador** | `agente/publicar.py` | 18h | peças + plano | posta no Instagram e grava `dados/historico.json` |

**Ciclo de qualidade (até 3 rodadas):**
1. O redator escreve.
2. O revisor confere. Se reprovar, o redator reescreve com as correções. Na 3ª reprovação, **nada é publicado**.
3. O código renderiza as peças.
4. O diretor de arte avalia as imagens. Se pedir ajustes, o redator refaz. Na última rodada, o diretor só registra
   o aviso e não trava a publicação.
5. Tudo vira uma **ata**, que aparece no resumo da execução e no e-mail.

**Briefing comum** (`agente/ia.py → contexto_marca()`): todo agente recebe o mesmo pacote:
- estratégia
- dados da marca
- guia da região
- calendário/estoque
- aprendizados do analista

---

## 3. O dia a dia (horários de Brasília)

| Hora | Workflow | O que acontece |
|---|---|---|
| 07h00 | `stories.yml` | Story da **tábua de marés** de Pipa, desenhado pelo código com os dados oficiais da Marinha (`agente/mares.py`, `dados/mares/`). |
| 07h30 | `aviso-diario.yml` | Planeja e revisa os 4 stories do dia. Monta os posts das 12h30 e 18h com a equipe inteira (temas diferentes). Gera **prévias em imagem**. Abre uma Issue "Programação de hoje", que chega por **e-mail**, e fecha a do dia anterior. |
| 09h00, 11h00, 15h30, 20h00 | `stories.yml` | Publica o story planejado para aquele horário. Se não houver plano, cria um na hora. |
| 12h30 e 18h00 | `instagram-diario.yml` | Publica **exatamente** o post e o story que estavam na prévia. Se não houver prévia, a equipe faz na hora. |
| Segunda 09h00 | `agencia-semanal.yml` | Analista e estrategista rodam e mandam o relatório + a pauta da semana por Issue/e-mail. |

Os workflows usam `concurrency: group: instagram` para nunca rodarem ao mesmo tempo, o que evita conflito no
histórico.

**Relógio externo (horário garantido):** o cron do GitHub atrasa, às vezes 4–5 horas (em 05/12 o post das 18h saiu
às 23h16, e cron com antecedência também não resolveu). Por isso os workflows de publicação não têm cron:
- O **cron-job.org** (grátis) chama a API do GitHub a cada 30 min, das 07h00 às 21h30, disparando o workflow
  `relogio.yml`. Disparo por API começa em segundos.
- O relógio roda `agente/despertador.py --agora`: olha a `AGENDA` e dispara o workflow do horário (título
  "Automático DATA HORA"). Se já saiu, não faz nada; se uma chamada falhou, a seguinte recupera dentro da janela.
- Para mudar horários, mude só a `AGENDA` (em :00 ou :30).
- Precisa de um token do GitHub de escopo mínimo (só aquele repositório, só *Actions: read and write*), colado
  no cabeçalho `Authorization: Bearer …` do job no cron-job.org.

**Para corrigir antes de sair:** edite ou apague `dados/post-hoje.json` ou a entrada em `dados/stories-hoje.json`.
A equipe refaz na hora. Também dá para rodar o workflow manualmente com o campo "pedido".

---

## 4. Peças visuais (sem designer, sem Canva)

O código desenha tudo com **Pillow** (imagens) e **ffmpeg** (vídeo). A IA só escolhe as mídias e escreve os
textos; o layout é fixo e segue a identidade da marca.

- `agente/marca.py`: cores, fontes, logo, padrão gráfico (aqui o cobogó) e texto com *ênfase* em itálico colorido.
- `agente/renderizar.py`:
  - **Reels 1080×1920:** capa com painel do gancho, cenas com zoom lento, legenda animada, transições e cartela
    final com o WhatsApp.
  - **Carrossel 1080×1350:** capa, slides com cartão de legenda e contador, slide final de reserva.
  - **Story 1080×1920:** foto + cartão com o texto.
  - **Cartão tipográfico** (mídia `cartao`): fundo da marca + texto grande, para conteúdo sem foto (dicas,
    perguntas, contagens).
  - **Crédito automático** "Imagens: @autor" para mídia de terceiros autorizada.
- `marca/MANUAL.md` + `manual.png`: manual da marca gerado pelo próprio código (`python -m agente.manual_marca`).

A IA escreve **para o layout**:
- gancho até 8 palavras;
- textos de cena até 7;
- no máximo uma *ênfase* por texto, sem emojis na tela.

O revisor cobra esses limites.

---

## 5. Os arquivos que "ensinam" a agência

| Arquivo | Para quê | Quem edita |
|---|---|---|
| `estrategia.md` | Objetivo, público, tom de voz, **regras que nunca podem ser quebradas**, pilares de conteúdo, ritmo semanal, hashtags | Você |
| `dados/casas.json` | Fatos da marca (produtos, políticas, contato). **O que não está aqui, a IA não afirma.** | Você |
| `dados/pipa.json` | Guia da região: fatos conferidos que podem ir aos posts | Você |
| `dados/catalogo_fotos.json` | Cada foto com casa/produto e descrição (a IA "vê" pelo texto) | Você, ao subir fotos |
| `midia/fotos/`, `midia/videos/` (+ `.txt` com a descrição) | Acervo próprio | Você |
| `dados/precos.csv` + `agente/calendario.py` | Disponibilidade ao vivo (iCal do Stays) + preços → a IA só oferece o que está livre, com o preço exato | Automático / você |
| `dados/disponibilidade.json` | Promoções | Você |
| `dados/criadores.json`, `dados/terceiros.json`, `midia/terceiros/` | Criadores parceiros e **autorizações** para repostar com crédito | Você |
| `dados/aprendizados.md` | O que funcionou/não funcionou | Analista |
| `dados/pauta-semana.json` | Pauta dos 7 dias | Estrategista |
| `dados/historico.json` | Tudo que saiu, com métricas | Publicador |

---

## 6. Regras de segurança de conteúdo (aprendidas na prática)

- **Nunca inventar:** fato, preço, desconto, depoimento ou disponibilidade. Só o que está nos dados.
- **Contexto sempre:** quem vê não conhece o lugar ou o produto. Nunca cite um nome próprio sem dizer o que é. Um
  cartão "Tapas: clássico de Pipa…" saiu sem dizer que era restaurante e foi apagado.
- **Restaurante, bar e noite não vão em cartão só de texto:** só com imagem.
- **Conteúdo de outros perfis só com autorização por escrito**, com crédito automático. Crédito sozinho **não**
  dá direito de uso. Concorrentes nunca entram.
- **Contato único e correto** em todos os lugares: estratégia, dados, cartela final e site. Trocar o número
  exigiu atualizar tudo e apagar posts antigos.
- Fotos de baixa resolução ficam marcadas no catálogo e não vão em story nem em capa.

---

## 7. Infraestrutura

- **Repositório no GitHub** (público, para ter o GitHub Pages grátis). Os segredos ficam em *Settings → Secrets*:
  - `ANTHROPIC_API_KEY`: chave da API do Claude (console.anthropic.com).
  - `IG_USER_ID`: id da conta profissional do Instagram.
  - `IG_ACCESS_TOKEN`: token da **Página do Facebook** ligada à conta (não expira).
- **GitHub Pages** hospeda as mídias do dia, porque a API do Instagram baixa de um link público.
- **API oficial do Instagram (Graph API)** (`agente/instagram.py`): foto, carrossel, Reels (com capa) e story.
  Limites:
  - sem figurinhas (enquete, link, música) nos stories;
  - sem músicas do Instagram;
  - até 50 publicações/dia.
- **Modelo:** `claude-opus-5-5`, com `output_config.effort` e JSON schema. O fallback de servidor fica ligado
  para não falhar por indisponibilidade.
- **Avisos por e-mail:** Issues do GitHub. Precisa ligar o *Watch → Custom → Issues* no repositório, senão o
  e-mail não chega.
- **Custo:** cerca de US$ 35–45/mês de API do Claude, com 2 posts por dia, 4 stories e relatório semanal (a tábua de marés não usa IA). GitHub e
  Instagram: grátis.
  - Mantenha **crédito na conta da Anthropic**. Sem saldo, tudo para; aconteceu uma vez.

---

## 8. Passo a passo para replicar (ex.: Argila Lab)

### 8.1 O que copiar sem mudar
`agente/ia.py`, `config.py`, `instagram.py`, `publicar.py`, `revisor.py`, `diretor_arte.py`, `gerar.py`,
`stories.py`, `aviso_diario.py`, `analista.py`, `estrategista.py`, `semanal.py`, `terceiros.py`, os 4 workflows e
`requirements.txt`.

### 8.2 O que reescrever para a nova marca
1. **`estrategia.md`:** é o coração. Para a Argila Lab, por exemplo:
   - **Objetivo:** vender peças, encher aulas/workshops, encomendas.
   - **Público:** quem quer aprender cerâmica, quem compra peça autoral, presente.
   - **Tom:** artesanal, calmo, sensorial.
   - **Pilares:**
     - processo (torno, modelagem, esmaltação, queima);
     - peça pronta / coleção;
     - bastidores do ateliê;
     - antes e depois da queima;
     - aula/workshop;
     - cuidados com a peça;
     - "quem fez".
   - **Regras:** nunca inventar preço, prazo ou vaga em turma.
2. **`dados/casas.json` → `dados/marca.json`:** produtos/coleções, preços (se puder citar), aulas (dias, vagas,
   valor), endereço, formas de pagamento, prazos de encomenda, WhatsApp/link de compra.
3. **Catálogo de mídia:**
   - fotos de peças, processo e ateliê em `midia/fotos/` + `catalogo_fotos.json`;
   - **vídeos curtos do torno e da queima** em `midia/videos/` com `.txt` descrevendo cada um (rende muito em
     Reels).
   - Em cerâmica, vídeo de processo é o conteúdo que mais viraliza.
4. **Identidade visual (`agente/marca.py`):**
   - Troque cores (ex.: barro, esmalte, areia), fontes, logo e o padrão gráfico (cobogó → textura de argila,
     marcas do torno).
   - Troque "selo da casa" por **selo da coleção/linha** (o código usa o prefixo do nome do arquivo).
   - Gere o manual com `python -m agente.manual_marca`.
5. **Calendário (`agente/calendario.py`):** não se aplica a cerâmica do mesmo jeito. Troque por **estoque/agenda**:
   - planilha ou JSON de peças disponíveis;
   - turmas com vagas;
   - datas de fornada ou feira.
   - A regra é a mesma: a IA só oferece o que existe.
6. **Guia da região (`pipa.json`):** vira um **guia de cerâmica**: técnicas, tipos de argila, cuidados, glossário.
   Só fatos conferidos.
7. **Stories (`stories.py → TIPOS`):** ex.:
   - bom dia do ateliê;
   - processo do dia;
   - peça disponível;
   - vaga na turma;
   - pergunta ("prefere esmalte fosco ou brilhante?");
   - dica de cuidado.
8. **Cartela final:** troque "Reserve direto pelo WhatsApp" pelo CTA da Argila Lab ("Encomendas e aulas pelo
   WhatsApp" / "link na bio").

### 8.3 Configuração (uma vez, ~1 hora)
1. **Instagram:**
   - conta da Argila Lab como **profissional** (Criador ou Empresa);
   - **ligada a uma Página do Facebook**.
2. **Meta for Developers:**
   - criar app tipo Empresa;
   - adicionar o produto Instagram;
   - gerar o token com `instagram_basic`, `instagram_content_publish`, `instagram_manage_insights`,
     `pages_show_list`, `pages_read_engagement`;
   - trocar por um token longo;
   - pegar o token da **Página** (não expira) e o `IG_USER_ID`.
   - Passo a passo detalhado no `LEIA-ME.md`.
3. **Anthropic:** criar uma chave em console.anthropic.com e colocar crédito.
4. **GitHub:**
   - novo repositório público;
   - Pages → Source: GitHub Actions;
   - criar os 3 segredos;
   - **Watch → Custom → Issues** para receber os e-mails.
5. **Primeiro teste:**
   - Actions → Instagram diário → *Run workflow* em modo **ensaio**: gera sem postar; veja em Artifacts.
   - Depois, modo **publicar**.
6. Ajuste a estratégia vendo as primeiras atas e prévias.

### 8.4 Dicas do que deu certo
- **Prévia por e-mail de manhã** dá controle sem trabalho: dá para trocar uma foto antes de sair.
- **Revisor com veto** e regra de clareza evitam post sem sentido.
- **Diretor de arte com visão** pega foto feia, texto ilegível e capa fraca.
- Conteúdo da região/tema (aqui, Pipa) **atrai seguidores**; o produto aparece como consequência.
- Começar com **1 post/dia + 3 stories** e deixar o analista ajustar pela métrica.
- Pesquisar perfis do nicho no Instagram para formatos (listas, mapas, "pouca gente sabe…").
- Para usar vídeo de outros criadores, **pedir autorização**; há um modelo em `pesquisa/pedido-de-autorizacao.md`.

---

## 9. Comandos úteis (no computador)

```
pip install -r requirements.txt
python -m agente.gerar --exemplo          # renderiza um Reels de exemplo, sem IA
python -m agente.stories gerar --exemplo  # renderiza um story de exemplo, sem IA
python -m agente.calendario               # mostra o calendário que a equipe lê hoje
python -m agente.aviso_diario             # monta o texto da programação do dia
python -m agente.manual_marca             # regera o manual da marca
```
