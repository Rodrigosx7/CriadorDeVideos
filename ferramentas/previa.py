"""Gera a prévia vertical (9:16) de um episódio.

Uso (na raiz do projeto):
    python ferramentas/previa.py episodios/ep001-motor-inducao            # 1080x1920 final
    python ferramentas/previa.py episodios/ep001-motor-inducao --rascunho # 540x960, rápido

O que faz:
  1. Lê episodio.json (roteiro dividido em segmentos).
  2. Narração: usa audio/gravado/<id>.wav (ou .mp3/.m4a) se existir; senão gera
     voz PROVISÓRIA offline com o Windows (ferramentas/tts_windows.ps1).
  3. Mede a duração de cada segmento e monta a linha do tempo.
  4. Gera legendas: legendas.srt (para subir nas plataformas) e build/legendas.ass (queimadas na prévia).
  5. Renderiza a animação do episódio (cenas.py da pasta do episódio) e junta tudo com FFmpeg.
Saída: exportacoes/<id>_<slug>_previa[_rascunho].mp4
"""
import argparse
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import wave
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TTS_PS1 = RAIZ / "ferramentas" / "tts_windows.ps1"


def rodar(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    if r.returncode != 0:
        sys.exit(f"Falhou: {' '.join(map(str, cmd))}\n{r.stderr[-2000:]}")
    return r


def duracao_wav(p: Path) -> float:
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def preparar_audio(ep_dir: Path, ep: dict, build: Path) -> list[dict]:
    tts_dir = build / "audio"
    tts_dir.mkdir(parents=True, exist_ok=True)
    gravado = ep_dir / "audio" / "gravado"
    out = []
    for seg in ep["segmentos"]:
        sid = seg["id"]
        origem = next((gravado / f"{sid}{ext}" for ext in (".wav", ".mp3", ".m4a")
                       if (gravado / f"{sid}{ext}").exists()), None)
        destino = tts_dir / f"{sid}.wav"
        if origem:
            rodar(["ffmpeg", "-y", "-v", "error", "-i", str(origem), "-ac", "1", "-ar", "48000", str(destino)])
            tipo = "gravado"
        else:
            chave = hashlib.sha1((seg["texto"] + ep["voz_provisoria"] + str(ep["velocidade_voz_provisoria"])).encode()).hexdigest()[:10]
            cache = tts_dir / f"{sid}_tts_{chave}.wav"
            if not cache.exists():
                txt = tts_dir / f"{sid}.txt"
                txt.write_text(seg["texto"], encoding="utf-8")
                rodar(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(TTS_PS1),
                       "-ArquivoTexto", str(txt), "-Saida", str(cache), "-Voz", ep["voz_provisoria"],
                       "-Velocidade", str(ep["velocidade_voz_provisoria"])])
            # corta silêncio do começo/fim para o ritmo ficar ágil
            rodar(["ffmpeg", "-y", "-v", "error", "-i", str(cache), "-af",
                   "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse",
                   str(destino)])
            tipo = "provisorio (TTS Windows)"
        out.append({**seg, "wav": destino, "dur": duracao_wav(destino), "tipo_audio": tipo})
    return out


def linha_do_tempo(segs: list[dict], pausa: float, cauda: float):
    t = 0.0
    for s in segs:
        s["ini"] = t
        s["fim"] = t + s["dur"]
        t = s["fim"] + pausa
    segs[-1]["fim_cena"] = segs[-1]["fim"] + cauda
    for a, b in zip(segs, segs[1:]):
        a["fim_cena"] = b["ini"]
    return segs[-1]["fim_cena"]


# palavras que "puxam" a próxima: um bloco não deve terminar nelas
PALAVRAS_PUXAM = set("""a o as os um uma uns umas de do da dos das em no na nos nas num numa por pelo pela pelos pelas
para pra com sem e ou mas que se não nem três dois duas quer vai tem é sofre dentro cada seu sua seus suas ao aos à às
como quando onde mais muito já só são foi era será há ter ser está estão vão""".split())


def _termina_em_puxa(palavra: str) -> bool:
    return palavra[-1] not in ",.?!:;" and palavra.lower() in PALAVRAS_PUXAM


def quebrar_legendas(texto: str, max_chars=24, max_extra=26, min_chars=9):
    """Divide o texto em blocos de 1 linha (até ~24 caracteres, no máximo 26), por programação dinâmica.
    Prefere quebrar em pontuação, nunca termina bloco em palavra funcional (de, que, não, três...)
    e evita blocos muito curtos (flash de legenda)."""
    palavras = texto.split()
    n = len(palavras)
    if n == 0:
        return []
    INF = float("inf")

    def custo(i, j):  # bloco = palavras[i:j]
        bloco = palavras[i:j]
        tam = len(" ".join(bloco))
        if len(bloco) > 1 and tam > max_extra:
            return INF
        c = 6.0  # custo por bloco: prefere menos blocos
        if tam > max_chars:
            c += 40
        ult = bloco[-1]
        if j < n and _termina_em_puxa(ult):
            c += 100
        if ult[-1] in ".?!":
            c -= 10
        elif ult[-1] in ",;:":
            c -= 6
        # pontuação no meio do bloco: quebrar ali seria melhor
        for w in bloco[:-1]:
            if w[-1] in ".?!":
                c += 25
            elif w[-1] in ",;:":
                c += 6
        if tam < min_chars and not (i == 0 and j == n):
            c += 30
        c += 0.08 * (max_chars - min(tam, max_chars)) ** 2
        return c

    melhor = [INF] * (n + 1)
    volta = [0] * (n + 1)
    melhor[0] = 0.0
    for j in range(1, n + 1):
        for i in range(j - 1, -1, -1):
            if i < j - 1 and len(" ".join(palavras[i:j])) > max_extra:
                break
            c = custo(i, j)
            if melhor[i] + c < melhor[j]:
                melhor[j], volta[j] = melhor[i] + c, i
    blocos, j = [], n
    while j > 0:
        i = volta[j]
        blocos.append(" ".join(palavras[i:j]))
        j = i
    return blocos[::-1]


def distribuir_duracoes(blocos, dur, minimo=0.8):
    """Tempo proporcional aos caracteres, com duração mínima por bloco (tirando o excesso dos blocos longos)."""
    pesos = [max(1, len(b)) for b in blocos]
    ds = [dur * p / sum(pesos) for p in pesos]
    if dur < minimo * len(blocos):  # não dá para cumprir o mínimo: divide igualmente
        return [dur / len(blocos)] * len(blocos)
    for _ in range(len(blocos)):
        curtos = [k for k, d in enumerate(ds) if d < minimo - 1e-9]
        if not curtos:
            break
        falta = sum(minimo - ds[k] for k in curtos)
        livres = [k for k, d in enumerate(ds) if d > minimo + 1e-9]
        folga = sum(ds[k] - minimo for k in livres)
        if folga <= 0:
            break
        for k in curtos:
            ds[k] = minimo
        for k in livres:
            ds[k] -= falta * (ds[k] - minimo) / folga
    return ds


def fmt_srt(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def fmt_ass(t):
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02}:{s:02}.{cs:02}"


def gerar_legendas(segs, srt_path: Path, ass_path: Path, w: int, h: int):
    itens = []
    for s in segs:
        blocos = quebrar_legendas(s.get("legenda", s["texto"]))  # "legenda" opcional: versão com números (3.600, 60 Hz)
        t = s["ini"]
        for b, d in zip(blocos, distribuir_duracoes(blocos, s["dur"])):
            itens.append((t, t + d, b))
            t += d
    srt = "\n".join(f"{i}\n{fmt_srt(a)} --> {fmt_srt(b)}\n{txt}\n" for i, (a, b, txt) in enumerate(itens, 1))
    srt_path.write_text(srt, encoding="utf-8")
    k = h / 1920
    ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Leg,Arial,{int(64*k)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,{max(2,int(7*k))},0,2,{int(90*k)},{int(90*k)},{int(345*k)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ass += "\n".join(f"Dialogue: 0,{fmt_ass(a)},{fmt_ass(b)},Leg,,0,0,0,,{txt}" for a, b, txt in itens) + "\n"
    ass_path.write_text(ass, encoding="utf-8")
    return len(itens)


def main():
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("episodio", help="pasta do episódio")
    ap.add_argument("--rascunho", action="store_true", help="540x960 sem supersampling (rápido)")
    a = ap.parse_args()

    ep_dir = (RAIZ / a.episodio).resolve() if not Path(a.episodio).is_absolute() else Path(a.episodio)
    ep = json.loads((ep_dir / "episodio.json").read_text(encoding="utf-8"))
    build = ep_dir / "build"
    build.mkdir(exist_ok=True)
    w, h = (540, 960) if a.rascunho else (ep["largura"], ep["altura"])
    ss = 1 if a.rascunho else 2
    fps = ep["fps"]

    print("1/4 narração...")
    segs = preparar_audio(ep_dir, ep, build)
    total = linha_do_tempo(segs, ep["pausa_entre_segmentos"], ep["cauda_final"])
    for s in segs:
        print(f"   {s['id']}: {s['ini']:5.2f}s → {s['fim']:5.2f}s ({s['dur']:.2f}s) [{s['tipo_audio']}]")
    print(f"   duração total: {total:.1f}s")

    # áudio contínuo: cada segmento posicionado no seu início
    narr = build / "narracao.wav"
    entradas, filtros = [], []
    for i, s in enumerate(segs):
        entradas += ["-i", str(s["wav"])]
        filtros.append(f"[{i}]adelay={int(s['ini']*1000)}:all=1[a{i}]")
    filtros.append("".join(f"[a{i}]" for i in range(len(segs))) + f"amix=inputs={len(segs)}:normalize=0,apad=whole_dur={total:.3f}[out]")
    rodar(["ffmpeg", "-y", "-v", "error", *entradas, "-filter_complex", ";".join(filtros), "-map", "[out]", "-t", f"{total:.3f}", str(narr)])

    print("2/4 legendas...")
    n = gerar_legendas(segs, ep_dir / "legendas.srt", build / "legendas.ass", w, h)
    print(f"   {n} blocos → {ep_dir / 'legendas.srt'}")
    (build / "timeline.json").write_text(json.dumps([{k: s[k] for k in ("id", "cena", "ini", "fim", "fim_cena", "dur", "tipo_audio")} for s in segs], indent=2, ensure_ascii=False), encoding="utf-8")

    print("3/4 animação...")
    spec = importlib.util.spec_from_file_location("cenas", ep_dir / "cenas.py")
    cenas = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cenas)
    renderer = cenas.Renderer(w, h, ss, segs, ep)
    video = build / "video_mudo.mp4"
    nframes = int(total * fps)
    proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                             "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                             "-pix_fmt", "yuv420p", str(video)], stdin=subprocess.PIPE)
    for f in range(nframes):
        img = renderer.frame(f / fps)
        proc.stdin.write(img.tobytes())
        if f % (fps * 5) == 0:
            print(f"   {f/fps:5.1f}s / {total:.1f}s", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        sys.exit("FFmpeg falhou ao codificar o vídeo")

    print("4/4 montagem final...")
    exp = RAIZ / "exportacoes"
    exp.mkdir(exist_ok=True)
    saida = exp / f"{ep['id']}_{ep['slug']}_previa{'_rascunho' if a.rascunho else ''}.mp4"
    # zumbido de 120 Hz (2x a frequência da rede) bem baixo a partir do 2º segmento, sob a narração
    t_hum = segs[1]["ini"]
    hum = (f"aevalsrc='0.018*sin(2*PI*120*t)+0.006*sin(2*PI*240*t)':s=48000:d={total:.3f},"
           f"afade=t=in:st={t_hum:.2f}:d=1.5,afade=t=out:st={total-1:.2f}:d=1[hum]")
    rodar(["ffmpeg", "-y", "-v", "error", "-i", "video_mudo.mp4", "-i", "narracao.wav",
           "-filter_complex", f"{hum};[1:a][hum]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a];[0:v]ass=legendas.ass[v]",
           "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(saida)], cwd=build)
    print(f"OK → {saida}")


if __name__ == "__main__":
    main()
