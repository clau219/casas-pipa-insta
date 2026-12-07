# Vídeos e fotos de criadores parceiros

Só coloque aqui material com **autorização por escrito** do autor (resposta no direct ou WhatsApp).

1. Salve o vídeo/foto original que o criador mandou (vertical de preferência; vídeo até ~100 MB).
2. Dê um nome descritivo: `drone-baia-golfinhos-sergio.mp4`.
3. Registre em `dados/terceiros.json` (autor, descrição, data da autorização) e guarde o print em
   `pesquisa/autorizacoes/`.

A agência coloca o crédito sozinha: "Imagens: @autor" na tela e "🎥 Imagens: @autor (com autorização)" na legenda.
Nunca use material de pousadas, casas de temporada ou sites de reserva.

Atenção: este repositório é público, então quem olhar o código consegue ver estes arquivos. Isso está dito no
pedido de autorização.

## Baixar direto do Instagram (depois da autorização)

No seu computador (uma vez: `pip install yt-dlp`):

    python -m agente.baixar listar
    python -m agente.baixar LINK_DO_REELS --descricao "vista aérea da Baía dos Golfinhos" --autorizado-em 2026-12-08 --prova pesquisa/autorizacoes/sergio_drone93.png

O agente confere o @autor do post, recusa perfis de hospedagem e qualquer criador sem autorização + print,
baixa para esta pasta e já registra em `dados/terceiros.json` (e marca o criador como "autorizado").
Se o Instagram pedir login, acrescente `--cookies chrome` (ou `edge`).

## Bancos públicos (Pexels e Wikimedia Commons) e a TRIAGEM

`python -m agente.bancos buscar` lista fotos/vídeos de Pipa com licença livre; `python -m agente.bancos commons ...`
ou `... pexels ID` baixa (o Pexels pede a chave grátis em https://www.pexels.com/api/ em `PEXELS_API_KEY`).

**Tudo entra como PENDENTE** (inclusive o que vem do `agente.baixar`). A agência só usa o que você aprovar:

    python -m agente.triagem

abre `relatorios/triagem.html`: marque Aprovar/Recusar, corrija a descrição se quiser, copie os comandos e cole no
PowerShell. Recusado = arquivo apagado e nunca mais oferecido.
