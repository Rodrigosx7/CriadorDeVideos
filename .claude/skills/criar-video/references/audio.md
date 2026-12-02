# Som: efeitos e trilha de fundo (vale para todos os estilos)

Ferramenta: `ferramentas/audio_extra.py`. **Efeitos = sons reais CC0** (StoryCut/Freesound, baixados em 26/11/2026, registrados em `recursos/registro-de-recursos.md`); **trilhas = sintéticas** (geradas por código).

## Biblioteca
- `recursos/sfx/` (reais, CC0): whoosh (troca de cena), pop (etiqueta/gráfico), ding (✓), buzz (✗), tick (contador), impacto (clímax/câmera lenta), clique. Originais em `recursos/sfx/original/`; os sintéticos antigos de reserva em `recursos/sfx/sintetico/`.
- Recursos do padrão viral (reais, CC0): `rebobinar` (scratch de vinil, no erro → reverse) ou `rebobinar2` (reverse whoosh, mais suave), `slowmo` (entrada da câmera lenta), `raiox` (carcaça ficando transparente), `suspense` (riser antes da revelação), `sucesso` (✓ forte no "certo"). Use pelo campo manual `"sfx"` do segmento.
- Ambientes (reais, CC0, longos): `zumbido` (eletricidade/bobina), `faisca` (curto, curtíssimo), `agua` (torneira/chuveiro), `agua_cano` (água dentro do cano), `vento` (ar/ventilador), `motor` (motor girando), `vapor` (válvula/pressão). Use com `"dur"` para cortar: `"sfx": [{"tipo": "motor", "t": 0.5, "dur": 4}]` (fade automático de 0,3 s). Volume padrão baixo (-24 a -30 dB) para ficar atrás da voz.
- Sons novos: só com autorização; Freesound pede o login do usuário no navegador. Registrar origem/licença.
- `recursos/musica/` — **reais (CC0, preferir)**: curiosidade → `cur_uplifting`, `cur_rabbit_bop`, `cur_piano`, `cur_space_arp`; tensão → `tensao_trap`; épico → `epico_eternity`, `epico_cine`. **Sintéticas (reserva)**: `curiosidade`, `tensao`, `epico`. Faixa mais curta que o vídeo entra em loop; confira a emenda no ouvido.
- Para refazer: `python ferramentas/audio_extra.py biblioteca`.
- Novos sons reais (Freesound CC0, StoryCut) entram nas mesmas pastas em WAV 48 kHz 16 bits; para trocar um existente, use o mesmo nome. Pedir autorização antes de baixar e registrar origem e licença em `recursos/registro-de-recursos.md`.

## Por episódio (Etapa 6, antes da montagem final)
```powershell
python ferramentas/audio_extra.py episodio episodios/epNNN-slug
```
Gera `audio/sfx.wav` sozinho a partir do `episodio.json`:
- whoosh no começo de cada segmento (menos o 1º; `"whoosh": false` no segmento desliga);
- pop quando há `etiqueta` ou `textos_tela`;
- 2d-criativo: pop/tick/ding/buzz conforme o gráfico, no instante da `palavra` dele;
- efeitos manuais: `"sfx": [{"tipo": "impacto", "t": 1.2, "db": -14}]` no segmento (t = segundos dentro dele). Use `impacto` no plano de clímax.

Trilha: no `episodio.json`, `"musica": {"faixa": "curiosidade", "db": -24}`. A montagem põe a faixa em loop e **abaixa sozinha quando há fala** (ducking). Sugestão: curiosidade para tema leve, tensao para perigo/erro, epico para clímax e história grande. Sem o campo, não há trilha.

## Regras
- Referência medida no @issoexisteig: final -14 LUFS, trilha bem baixa (fundo das pausas ~12–15 dB abaixo da voz, provavelmente ≥24 dB sob a voz), ~3 efeitos/min concentrados na abertura e no fim, e um "sting" de 1,5–2 s depois da última palavra. Teste trilha em -26 a -28 dB.
- Voz sempre à frente: trilha em -22 a -26 dB; nunca subir a ponto de atrapalhar a legenda ser lida pela fala.
- Poucos efeitos: um por troca de cena ou gráfico, não por palavra.
- Rodar o QC depois (alvo -14 LUFS). Som só se confere de verdade no celular, no alto-falante.

### Efeito preso à palavra

Em efeitos manuais, informe `"palavra"` para usar o tempo alinhado da narração, por exemplo `{"tipo":"rebobinar","palavra":"rebobina","db":-21}`. Se a palavra se repetir, `"ocorrencia": 1` escolhe a segunda. Com a palavra, `"t"` é um deslocamento em segundos (negativo antecipa). Sem a palavra, `"t"` continua contando do início do segmento. Palavra ausente no alinhamento interrompe a geração com o segmento e o efeito indicados, evitando um disparo silenciosamente fora de hora.
