---
name: agendar-post
description: Agenda episódios prontos do Na Prática no Instagram Reels e no YouTube Shorts. Use quando o usuário pedir para agendar um vídeo, confirmar um agendamento ou preparar a fila de publicação nessas plataformas.
---

# Agendar post do Na Prática

Trabalhe na pasta do projeto e siga `AGENTS.md`. O fluxo usa o Meta Business Suite e o YouTube Studio. O usuário faz o login. Use a sessão da conta existente e confirme o perfil do Instagram e o canal do YouTube antes de enviar o arquivo. Se for necessário conectar uma conta ou alterar permissões, peça autorização.

## Antes do envio

1. Identifique o episódio, as plataformas solicitadas, a data e a hora de cada envio. Use o horário de Brasília (`America/Sao_Paulo`) por padrão. Resolva expressões como “hoje às 17h30” pela data local e verifique que o horário ainda está no futuro. Recomendar um horário ou pedir para criar esta skill só autoriza planejamento. Um pedido explícito para agendar o episódio no horário e destino definidos autoriza o upload e o agendamento, sem repetir a pergunta.
2. Localize o MP4 final em `exportacoes/` e os textos em `episodios/<ep>/publicacao.md`. Use a legenda de Reels no Instagram e título e descrição de Shorts no YouTube. Preserve créditos, restrições de monetização e as configurações de público autorizadas. Use a capa final do usuário, se disponível e solicitada. O prompt de capa é material de produção.
3. Confira a fila na plataforma de destino para evitar duplicatas. Se já existir um item do mesmo episódio no horário certo, confirme o existente. Se houver um item equivalente em horário diferente, só o altere quando o usuário pedir a mudança.

## Instagram Reels

- Abra o [Meta Business Suite](https://business.facebook.com/) e escolha o perfil @napraticaofc. Crie um Reel com o MP4 e a legenda de Instagram. Confira se apenas o Instagram está selecionado quando esse for o destino solicitado.
- Escolha **Agendar**, confira data, hora e fuso exibidos e confirme o agendamento. Use o fuso que a interface mostrar para converter o horário, se necessário. Se o horário tiver passado ou estiver indisponível, peça outro horário antes de prosseguir.
- Abra o **Planejador**, encontre o Reel no perfil, data e horário corretos e verifique o estado agendado. `ferramentas/instagram.py publicar` é o fluxo de publicação imediata.

## YouTube Shorts

- Abra o [YouTube Studio](https://studio.youtube.com/), confirme o canal e envie o MP4 por **Criar → Enviar vídeos**. Preencha título e descrição do Shorts. Nos Shorts do Na Prática, marque **Não é conteúdo para crianças**, conforme preferência confirmada pelo usuário em 27/11/2026. Se o usuário indicar público infantil para um vídeo ou se houver outra declaração obrigatória sem resposta no projeto, confirme a opção aplicável.
- Em **Visibilidade**, escolha **Programar**, ajuste data, hora e fuso e confirme. Confira o resultado na lista **Conteúdo**, na seção Shorts quando disponível. Verifique o estado programado, a data e o horário. Use o link ou ID exibido no Studio para registrar o vídeo.

## Fechamento

Se a confirmação ficar incerta, consulte o Planejador ou o Conteúdo antes de tentar novamente. Se uma plataforma falhar, siga na outra quando puder e informe o resultado de cada uma. Para cada agendamento confirmado, atualize o item do episódio em `ideias/backlog.md` com plataforma, data, hora de Brasília e link ou ID, se visível. Registre métricas em `ideias/resultados.md` depois da publicação, quando disponíveis.

Referências oficiais: [planejador da Meta](https://business-auth.facebook.com/business/learn/lessons/introduction-meta-business-suite) e [publicação programada no YouTube](https://support.google.com/youtube/answer/1270709).

