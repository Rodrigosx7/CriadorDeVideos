# Na Prática (@napraticaofc)

Vídeos verticais curtos (Reels, Shorts e TikTok) em PT-BR mostrando como máquinas do dia a dia funcionam por dentro. O formato padrão é animação 3D no Blender.

## Estrutura
```
.claude/skills/criar-video/  processo de produção, da pauta à entrega
.agents/skills/criar-video/  entrada do fluxo de criação no Codex
.agents/skills/agendar-post/  agendamento de Reels e Shorts
ideias/        pautas, análises e resultados
episodios/     fontes de produção organizadas em epNNN-tema/
exportacoes/   vídeos finais e carrosséis
ferramentas/   scripts, ambiente da voz e documentação técnica
recursos/      fontes, músicas, efeitos sonoros, licenças e referência Cartum 3D
```

O fluxo inicial e o diagnóstico de 25/11/2026 ficam em `ferramentas/docs/`. As pautas e o modelo de métricas da mesma fase ficam em `ideias/`. Os modelos legados e o `.git` foram removidos em 29/11/2026.

## Regras
- As sequências de quadros e os testes ficam em `episodios/<ep>/build/`. Antes de limpar essa pasta, confira se ela contém arquivos de cena, scripts ou referências que serão reaproveitados.
- Consulte [AGENTS.md](AGENTS.md) para as regras de produção, publicação e limpeza.
