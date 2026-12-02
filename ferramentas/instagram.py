"""Instagram pela API oficial da Meta (Instagram API com login do Instagram). Só biblioteca padrão.

Uso:
  python ferramentas/instagram.py verificar
  python ferramentas/instagram.py publicar <pasta_do_episodio> [--video caminho.mp4] [--confirmar]
  python ferramentas/instagram.py metricas [--n 10]
  python ferramentas/instagram.py renovar-token

Credenciais: IG_ACCESS_TOKEN e IG_USER_ID no ambiente ou no arquivo .env da raiz (nunca versionado).
Versão da API: IG_API_VERSION (padrão abaixo). Guia: docs/instagram-api.md
"""
import argparse, json, os, re, sys, time
import urllib.error, urllib.parse, urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
VERSAO = os.environ.get("IG_API_VERSION", "v23.0")
GRAPH = f"https://graph.instagram.com/{VERSAO}"
RUPLOAD = f"https://rupload.facebook.com/ig-api-upload/{VERSAO}"


def carregar_env():
    env = RAIZ / ".env"
    if env.exists():
        for linha in env.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*([A-Z_][A-Z0-9_]*)\s*=\s*(.*?)\s*$", linha)
            if m and not linha.lstrip().startswith("#"):
                os.environ.setdefault(m.group(1), m.group(2).strip('"\''))
    faltando = [v for v in ("IG_ACCESS_TOKEN", "IG_USER_ID") if not os.environ.get(v)]
    if faltando:
        sys.exit(f"Faltam variáveis: {', '.join(faltando)}. Veja docs/instagram-api.md (passo 5).")
    return os.environ["IG_ACCESS_TOKEN"], os.environ["IG_USER_ID"]


def chamar(metodo, url, token, params=None, dados=None, headers=None):
    params = dict(params or {})
    h = {"Authorization": f"Bearer {token}"}
    h.update(headers or {})
    if params:
        url += "?" + urllib.parse.urlencode(params)
    corpo = None
    if isinstance(dados, (bytes, bytearray)):
        corpo = bytes(dados)
    elif dados is not None:
        corpo = urllib.parse.urlencode(dados).encode()
        h["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=corpo, method=metodo, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        txt = e.read().decode(errors="replace")
        try:
            err = json.loads(txt).get("error", {})
            msg = f"{err.get('message')} (code {err.get('code')}, subcode {err.get('error_subcode')})"
        except ValueError:
            msg = txt[:300]
        sys.exit(f"Erro da API ({e.code}): {msg}")
    except urllib.error.URLError as e:
        sys.exit(f"Sem conexão com a API: {e.reason}")


def legenda_reels(ep_dir: Path) -> str:
    """Pega o bloco citado (> ...) logo depois de '**Instagram Reels**' em publicacao.md."""
    p = ep_dir / "publicacao.md"
    if not p.exists():
        sys.exit(f"Não achei {p}")
    linhas, dentro, achou = [], False, False
    for linha in p.read_text(encoding="utf-8").splitlines():
        if linha.strip().startswith("**Instagram Reels**"):
            achou = True
            continue
        if achou:
            if linha.startswith(">"):
                dentro = True
                linhas.append(linha[1:].strip())
            elif dentro:
                break
    if not linhas:
        sys.exit("Não achei a legenda do Instagram Reels em publicacao.md")
    return "\n".join(linhas).strip()


def video_do_episodio(ep_dir: Path) -> Path:
    m = re.match(r"(ep\d+)-(.+)", ep_dir.name)
    if not m:
        sys.exit("Passe --video: não deu para deduzir o arquivo exportado pelo nome da pasta.")
    v = RAIZ / "exportacoes" / f"{m.group(1)}_{m.group(2)}_previa.mp4"
    if not v.exists():
        sys.exit(f"Vídeo não encontrado: {v}. Passe --video.")
    return v


def cmd_verificar(_):
    token, uid = carregar_env()
    eu = chamar("GET", f"{GRAPH}/me", token, {"fields": "user_id,username,account_type,media_count,followers_count"})
    print(f"Conta: @{eu.get('username')} · tipo {eu.get('account_type')} · "
          f"{eu.get('media_count')} posts · {eu.get('followers_count')} seguidores")
    if str(eu.get("user_id")) != str(uid):
        print(f"⚠️  IG_USER_ID do .env difere do user_id da conta do token ({eu.get('user_id')}). Ajuste o .env.")
    lim = chamar("GET", f"{GRAPH}/{uid}/content_publishing_limit", token, {"fields": "quota_usage,config"})
    d = (lim.get("data") or [{}])[0]
    print(f"Publicações nas últimas 24 h: {d.get('quota_usage', '?')} de {d.get('config', {}).get('quota_total', '?')}")
    print("Token OK.")


def cmd_publicar(a):
    ep_dir = Path(a.episodio).resolve()
    video = Path(a.video).resolve() if a.video else video_do_episodio(ep_dir)
    legenda = legenda_reels(ep_dir)
    tam = video.stat().st_size
    print(f"Vídeo:   {video} ({tam / 1e6:.1f} MB)")
    print(f"Legenda ({len(legenda)} caracteres):\n{'-' * 40}\n{legenda}\n{'-' * 40}")
    if len(legenda) > 2200:
        sys.exit("Legenda passa de 2.200 caracteres (limite do Instagram).")
    if not a.confirmar:
        print("Simulação: nada foi publicado. Para publicar de verdade, rode de novo com --confirmar.")
        return
    token, uid = carregar_env()

    print("1/4 criando contêiner de Reels...")
    c = chamar("POST", f"{GRAPH}/{uid}/media", token, dados={
        "media_type": "REELS", "upload_type": "resumable", "caption": legenda, "share_to_feed": "true"})
    cid = c["id"]

    print("2/4 enviando o vídeo...")
    r = chamar("POST", f"{RUPLOAD}/{cid}", token, dados=video.read_bytes(),
               headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(tam),
                        "Content-Type": "application/octet-stream"})
    if not r.get("success", True):
        sys.exit(f"Upload falhou: {r}")

    print("3/4 aguardando o Instagram processar...")
    for _ in range(60):
        st = chamar("GET", f"{GRAPH}/{cid}", token, {"fields": "status_code,status"})
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            sys.exit(f"Processamento falhou: {st.get('status')}")
        time.sleep(10)
    else:
        sys.exit(f"Ainda processando após 10 min. Contêiner {cid}; tente publicar mais tarde.")

    print("4/4 publicando...")
    pub = chamar("POST", f"{GRAPH}/{uid}/media_publish", token, dados={"creation_id": cid})
    info = chamar("GET", f"{GRAPH}/{pub['id']}", token, {"fields": "permalink,timestamp"})
    print(f"Publicado: {info.get('permalink')} ({info.get('timestamp')})")
    log = RAIZ / "ideias" / "publicacoes.log"
    with log.open("a", encoding="utf-8") as f:
        f.write(f"{info.get('timestamp')}\t{ep_dir.name}\tinstagram\t{pub['id']}\t{info.get('permalink')}\n")


METRICAS = "views,reach,likes,comments,saved,shares,total_interactions,ig_reels_avg_watch_time"


def cmd_metricas(a):
    token, uid = carregar_env()
    midias = chamar("GET", f"{GRAPH}/{uid}/media", token,
                    {"fields": "id,caption,media_type,media_product_type,timestamp,permalink", "limit": a.n})
    itens = midias.get("data", [])
    if not itens:
        print("Nenhuma publicação na conta ainda.")
        return
    for m in itens:
        titulo = (m.get("caption") or "").splitlines()[0][:50] if m.get("caption") else "(sem legenda)"
        print(f"\n{m.get('timestamp', '')[:10]}  {m.get('media_product_type')}  {titulo}\n  {m.get('permalink')}")
        metricas = METRICAS if m.get("media_product_type") == "REELS" else "reach,likes,comments,saved,shares"
        ins = chamar("GET", f"{GRAPH}/{m['id']}/insights", token, {"metric": metricas})
        vals = {i["name"]: (i.get("values") or [{}])[0].get("value") for i in ins.get("data", [])}
        if "ig_reels_avg_watch_time" in vals and vals["ig_reels_avg_watch_time"] is not None:
            vals["ig_reels_avg_watch_time"] = f"{vals['ig_reels_avg_watch_time'] / 1000:.1f}s"
        print("  " + " · ".join(f"{k}={v}" for k, v in vals.items()))


def cmd_renovar(_):
    token, _uid = carregar_env()
    r = chamar("GET", "https://graph.instagram.com/refresh_access_token", token,
               {"grant_type": "ig_refresh_token", "access_token": token})
    novo, dias = r.get("access_token"), int(r.get("expires_in", 0)) // 86400
    env = RAIZ / ".env"
    txt = env.read_text(encoding="utf-8") if env.exists() else ""
    if novo and "IG_ACCESS_TOKEN=" in txt:
        env.write_text(re.sub(r"(?m)^IG_ACCESS_TOKEN=.*$", lambda _m: f"IG_ACCESS_TOKEN={novo}", txt), encoding="utf-8")
        print(f"Token renovado e salvo no .env (vale ~{dias} dias).")
    else:
        print(f"Token renovado (vale ~{dias} dias), mas não achei IG_ACCESS_TOKEN no .env para atualizar.")


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Instagram pela API oficial")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verificar").set_defaults(f=cmd_verificar)
    p = sub.add_parser("publicar")
    p.add_argument("episodio")
    p.add_argument("--video")
    p.add_argument("--confirmar", action="store_true", help="publica de verdade (sem isso é só simulação)")
    p.set_defaults(f=cmd_publicar)
    m = sub.add_parser("metricas")
    m.add_argument("--n", type=int, default=10)
    m.set_defaults(f=cmd_metricas)
    sub.add_parser("renovar-token").set_defaults(f=cmd_renovar)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
