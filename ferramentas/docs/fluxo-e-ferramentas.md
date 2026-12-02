# Fluxo de produção e ferramentas

## Fluxo (1 episódio ≈ 1 tarde quando o desenho é reaproveitável)

| Etapa | Saída | Ferramenta sem custo (padrão) | Opção paga (só onde compensa) |
|---|---|---|---|
| 1. Pesquisa | `fontes.md` com página e status | Manuais e guias de fabricantes (WEG, Schneider, Intel…), livros-texto; Claude para resumir e checar | — |
| 2. Roteiro | `episodio.json` (segmentos) + `roteiro.md` | Claude + modelo em `episodios/_modelo/` | — |
| 3. Storyboard | `storyboard.md` | Tabela do modelo | — |
| 4. Visuais do mecanismo | `cenas.py` (animação controlável) | Python + Pillow (instalado) | — (precisão > estética aqui) |
| 4b. Visuais de ambiente / capa | `visuais/*.png` | Foto própria da peça real (celular) | API de imagens da OpenAI (abaixo) |
| 5. Narração | `audio/gravado/sN.wav` | **Sua voz** no celular ou OBS (instalado). Voz offline do Windows só para rascunho | Voz neural (ElevenLabs, conectado nesta sessão; gasta créditos) se não quiser gravar |
| 6. Edição/montagem | MP4 | `ferramentas/previa.py` (FFmpeg) — monta tudo automaticamente | CapCut Pro / DaVinci Resolve Studio só se quiser efeitos manuais |
| 7. Legendas | `legendas.srt` + legenda queimada | Geradas pelo pipeline a partir do roteiro; ajuste fino manual | Transcrição automática (Whisper local ou serviço) para sincronizar com a voz real |
| 8. Revisão | checklist marcado | `checklist-revisao.md` + celular | — |
| 9. Exportação | `exportacoes/*.mp4` 1080×1920 30 fps | FFmpeg | — |

**Regra da casa:** se a posição das peças, o sentido do movimento ou a ordem dos eventos importa, é **animação por código**. IA generativa só para imagem "bonita" sem compromisso técnico, sempre revisada.

## Ferramentas — para que serve, se está disponível, custo
| Ferramenta | Para quê | Disponível? | Como entra | Custo |
|---|---|---|---|---|
| FFmpeg | render, áudio, legendas, exportação | ✅ instalado | `previa.py` chama | Grátis |
| Python + Pillow | desenhar a animação | ✅ instalado | `cenas.py` de cada episódio | Grátis |
| Voz Windows (Maria) | guia de tempo | ✅ | automático quando não há gravação | Grátis |
| OBS / gravador do celular | gravar narração | ✅ OBS instalado | 1 arquivo por segmento | Grátis |
| Git | versionar roteiros e código | ✅ | `git commit` após cada episódio | Grátis |
| Manim / Blender | animações matemáticas / 3D | ❌ | só para episódios "Alta" | Grátis (instalação precisa de autorização) |
| ElevenLabs (conector da sessão) | voz neural pt-BR | ⚠️ disponível na conta | `creative_generate_speech` | Créditos do seu plano — confirme o saldo antes |
| OpenAI Images API | capa e tomadas realistas | ❌ chave ausente | script de 1 imagem por vez | Pago por imagem (abaixo) |

## API de imagens da OpenAI (opcional)
Verificado na documentação oficial em 25/11/2026 (developers.openai.com/api/docs/guides/image-generation):
- Identificadores atuais listados: `gpt-image-2.6-sunburst` e `gpt-image-2.6-flare` (mais recentes); também `gpt-image-2.5-*`, `gpt-image-2`, `gpt-image-1`. Antes do primeiro uso, leia a página de cada variante 2.6 para escolher entre `sunburst` e `flare`. A documentação não deixou clara a diferença no trecho consultado.
- Tamanhos: `1024x1536` (retrato) recomendado; tamanhos customizados múltiplos de 16, proporção até 1:3 (9:16 é aceito, ex.: `1088x1920`).
- Qualidade: `low`, `medium`, `high`, `xhigh`, `max`, `auto`.
- Custo: cobrado por tokens de imagem (tabela em developers.openai.com/api/docs/pricing). Referência publicada para o `gpt-image-2` em retrato 1024×1536: ~US$ 0,005 (low), ~US$ 0,041 (medium), ~US$ 0,165 (high) por imagem. Para o 2.6, use a **calculadora** da página antes de gerar.

**Onde entra:** capa/thumbnail e, no máximo, 1 tomada realista de abertura por episódio. Nunca para o diagrama do mecanismo.

**Configurar a chave com segurança**
1. platform.openai.com → crie um **projeto separado** ("videos-como-funciona") e uma chave só dele.
2. No projeto, defina **limite de orçamento mensal** (ex.: US$ 5) e alerta de uso.
3. Guarde a chave como variável de usuário (não fica em arquivo do projeto):
   ```powershell
   [Environment]::SetEnvironmentVariable("OPENAI_API_KEY", (Read-Host "Cole a chave"), "User")
   ```
   Reabra o terminal. `.env` já está no `.gitignore` se preferir arquivo local.
4. Controle de gasto: `quality: "low"` para testar composição, `medium` para a versão final, `n: 1`, e registre cada geração em `recursos/registro-de-recursos.md`.

**Alternativa sem API:** foto da peça real (sua contribuição mais valiosa), ou o próprio quadro da animação como capa (o pipeline já gera).
