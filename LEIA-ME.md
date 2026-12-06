# Agente do Instagram — @casafridapipa

## A agência (equipe de agentes)

| Agente | Arquivo | Quando | O que faz |
|---|---|---|---|
| Analista | `agente/analista.py` | segunda 9h | Lê as métricas, escreve o relatório da semana (`relatorios/`) e os aprendizados da equipe (`dados/aprendizados.md`) |
| Estrategista | `agente/estrategista.py` | segunda 9h | Monta a pauta dos próximos 7 dias (`dados/pauta-semana.json`) |
| Redator | `agente/planejar.py` | todo dia 18h | Escreve o post do dia seguindo a pauta: gancho, cenas, legenda, hashtags, story |
| Revisor | `agente/revisor.py` | todo dia | Confere fatos e regras; se reprovar, o redator reescreve; na 3ª reprovação **nada é publicado** |
| Diretor de arte | `agente/diretor_arte.py` | todo dia | Olha as peças prontas (capa, quadros do Reels, slides, story) e pede ajustes se algo ficou feio |
| Publicador | `agente/publicar.py` | todo dia | Posta no Instagram e registra no histórico |
| Redator de stories | `agente/stories.py` | 9h, 12h30 e 15h30 | Um story avulso por vez (dica de Pipa, detalhe da casa, pergunta…), conferido pelo revisor |

- **Segunda-feira** (workflow *Agência semanal*): você recebe um aviso do GitHub (Issue, chega por e-mail)
  com o relatório e a pauta da semana. Ela entra no ar sozinha; para mudar, edite `dados/pauta-semana.json`
  ou use o campo "pedido" do Instagram diário.
- **Todo dia às 7h** sai o story da **tábua de marés** de Pipa (dados oficiais da Marinha, sem IA; `agente/mares.py`).
- **Todo dia às ~7h30** (workflow *Programação do dia*): a equipe já planeja e revisa os 4 stories do dia
  (9h, 11h, 15h30, 20h) e você recebe uma Issue "Programação de hoje" com o texto e a **prévia em imagem** de cada
  story, a tábua de marés, os 2 posts e o que saiu ontem. Chega por e-mail; a do dia anterior é fechada.
  Os **posts das 12h30 e das 18h já vêm prontos e aprovados** (revisor e diretor de arte), com a prévia da capa,
  das cenas ou slides, a legenda e o story; nos horários sai exatamente o que está lá (`dados/post-hoje.json`).
  Não gostou? Me avise ou apague `dados/post-hoje.json` / a entrada em `dados/stories-hoje.json`: a equipe refaz na hora.
- **Todo dia**: o resumo da execução do *Instagram diário* mostra a **ata da agência** (quem aprovou,
  o que foi corrigido).

Todo dia às 18h (Brasília), no GitHub Actions:

1. **Aprende**: busca as métricas dos últimos posts (alcance, visualizações, salvamentos, compartilhamentos).
2. **Planeja**: o Claude lê `estrategia.md`, `dados/casas.json`, o catálogo de mídia e o histórico, e decide
   o post do dia (Reels, carrossel ou foto) + um story: gancho, cenas, textos na tela, legenda e hashtags.
3. **Produz**: monta o Reels, o carrossel ou o story com a identidade visual **Casas em Pipa**
   (ver `marca/MANUAL.md`): painel de gancho, selo da casa, cobogó, cartela final com WhatsApp.
4. **Publica**: coloca os arquivos num link público temporário (GitHub Pages) e publica pela API oficial
   do Instagram. Registra tudo em `dados/historico.json`.

## Configuração (uma vez)

### 1. Token do Instagram (Meta) — ~15 min
A conta @casafridapipa já é profissional e ligada a uma Página do Facebook. Falta um token:

1. Entre em <https://developers.facebook.com/apps> → **Criar app** → tipo **Empresa (Business)**.
2. No app, adicione o produto **Instagram** → "API setup with Facebook login".
3. Abra o **Graph API Explorer** (<https://developers.facebook.com/tools/explorer>), escolha o seu app,
   clique em **Generate Access Token** e marque as permissões:
   `instagram_basic`, `instagram_content_publish`, `instagram_manage_insights`,
   `pages_show_list`, `pages_read_engagement`, `business_management`.
4. Troque por um token de longa duração: no Explorer, rode
   `oauth/access_token?grant_type=fb_exchange_token&client_id=ID_DO_APP&client_secret=CHAVE_SECRETA&fb_exchange_token=TOKEN_GERADO`
5. Com esse token longo, rode `me/accounts` → copie o `access_token` da Página (este **não expira**)
   e o `id` da Página.
6. Rode `ID_DA_PAGINA?fields=instagram_business_account` → o número que aparece é o **IG_USER_ID**.
7. Confira em <https://developers.facebook.com/tools/debug/accesstoken> que o token da Página diz
   "Expires: Never".

O app pode ficar em modo de desenvolvimento: você é administrador, então ele pode publicar na sua própria conta.

### 2. Chave da API do Claude
<https://console.anthropic.com> → API Keys → crie uma chave. Custo estimado da agência: cerca de US$ 0,30 a 0,50 por dia no post (5 a 6 chamadas ao Claude) + uns US$ 0,10 por story avulso; uns US$ 20 a 25 por mês ao todo.

### 3. Repositório no GitHub
1. Crie um repositório **público** vazio, ex.: `casas-pipa-insta` (Pages grátis exige público;
   só ficam visíveis o código, as fotos que já estão no site e o histórico de posts — as chaves ficam em segredo).
2. Envie esta pasta para ele.
3. Em **Settings → Pages → Source**, escolha **GitHub Actions**.
4. Em **Settings → Secrets and variables → Actions → New repository secret**, crie:
   - `ANTHROPIC_API_KEY`
   - `IG_USER_ID`
   - `IG_ACCESS_TOKEN` (o token da Página)

### 4. Primeiro teste
**Actions → Instagram diário → Run workflow**, modo **ensaio**. Ele gera o conteúdo sem postar:
o plano aparece no resumo da execução e os arquivos em *Artifacts → conteudo-do-dia*.
Quando gostar, rode com modo **publicar**. A partir daí ele posta sozinho todo dia às 18h.

## Uso no dia a dia

- **Calendário e diárias** (`agente/calendario.py`): a cada execução a agência lê a disponibilidade ao vivo
  no Stays (iCal de exportação, sem nomes de hóspedes) e as diárias de `dados/precos.csv` (tabela do Stays,
  valor da reserva direta). Para ver o que a equipe lê hoje: `python -m agente.calendario`.
  **Mudou preço no Stays? Atualize `dados/precos.csv`** (ou me peça) — o Stays não libera preços sem a API paga.
- **Promoções**: `dados/disponibilidade.json` → lista `promocoes` (casa, período, valor ou `null`). Atualize
  `atualizado_em`; depois de 14 dias sem atualizar, as promoções deixam de valer.
- **Mudar o tom, os temas, as regras**: edite `estrategia.md`.
- **Guia de Pipa** (`dados/pipa.json`): os fatos sobre praias, marés e passeios que a agência pode usar.
  Corrija ou acrescente o que quiser; o que não estiver lá a equipe não afirma.
- **Stories do dia**: workflow *Stories do dia* (7h marés, 9h, 11h, 15h30, 20h). Para pausar só os stories:
  Actions → Stories do dia → "…" → Disable workflow.
- **Horários**: quem dispara tudo é o **cron-job.org** (conta própria, job "Casas Pipa - relogio a cada 30 min"),
  que chama o workflow *Relógio* a cada 30 min das 7h às 21h30; os horários ficam em `AGENDA`, no
  `agente/despertador.py`. O cron do próprio GitHub atrasava 4–5 h e não é mais usado nesses workflows.
  O token do GitHub usado lá ("cron-job relogio") só pode disparar workflows deste repositório.
- **Tábua de marés do ano seguinte** (todo dezembro): baixe em marinha.mil.br/chm → Tábuas de Maré → ano →
  "22 - PORTO DE NATAL" e rode `python -m agente.mares importar "arquivo.pdf"` (grava `dados/mares/natal-AAAA.json`).
  Já estão importados 2026 e 2027.
- **Mudar cores, fontes, layouts**: `agente/marca.py` e `agente/renderizar.py`; regere o painel com
  `python -m agente.manual_marca`.
- **Pedir um post específico**: Run workflow → modo publicar → campo "pedido"
  (ex.: "post sobre o Réveillon, ainda temos a Casa Azul livre").
- **Vídeos seus**: coloque `.mp4` em `midia/videos/` (vertical, até ~100 MB) e, ao lado, um `.txt`
  com o mesmo nome descrevendo o vídeo (ex.: `por-do-sol-madeiro.txt` → "pôr do sol visto da trilha do Madeiro").
  O agente usa a descrição para encaixá-lo nos Reels.
- **Vídeos de criadores de Pipa** (drone, praia, surf, noite): só com autorização. Lista de criadores em
  `dados/criadores.json`, mensagem pronta em `pesquisa/pedido-de-autorizacao.md`. Autorizou? Arquivo em
  `midia/terceiros/` + linha em `dados/terceiros.json`; o crédito "@autor" entra sozinho na tela e na legenda.
- **Fotos novas**: coloque o `.jpg` em `midia/fotos/` e adicione uma linha em `dados/catalogo_fotos.json`.
- **Música**: a API do Instagram não permite usar as músicas do próprio Instagram. Coloque faixas
  **livres de direitos** (ex.: Biblioteca de Áudio do YouTube, Pixabay Music) em `midia/musica/`;
  sem música, o Reels sai sem som.
- **Pausar**: Actions → Instagram diário → "…" → **Disable workflow**.

## Limites da API do Instagram
Stories via API não têm figurinhas (enquete, link, música). Reels sem música do Instagram.
Até 50 publicações por dia. Se algo falhar, o GitHub manda e-mail e o histórico mostra o que saiu.

## Testar no computador
```
pip install -r requirements.txt
python -m agente.gerar --exemplo      # renderiza um Reels de exemplo em saida/, sem IA
```
