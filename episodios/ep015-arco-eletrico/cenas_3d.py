"""EP015 - despachante das cenas 3D (bonecos, Blender 5.2, EEVEE).

    blender -b --factory-startup -P cenas_3d.py -- <pasta_saida> s1,s3,... [--rascunho] [--quadro N]

Etapa 6 (teste rapido de visual): cada cena registrada em QUADROS gera UM quadro estatico em 540x960
na pasta de saida (q1_gancho.png, q2_corte.png, q3_raio.png, q4_solda.png). Aliases: s6 = s3 (corte).
As animacoes completas (todos os quadros do segmento) entram na etapa 7 reutilizando as mesmas
funcoes montar_*() (que constroem a cena); --quadro N escolhe o quadro do timeline a renderizar.
"""
import os
import sys

import bpy

_AQUI = os.path.dirname(os.path.abspath(__file__))
if _AQUI not in sys.path:
    sys.path.insert(0, _AQUI)

import comum as cm  # noqa: E402


# ======================================================================= s1 - gancho
def montar_s1(res=(540, 960), rascunho=True):
    cm.nova_cena("tarde", res, rascunho)
    sala = cm.mundo(["sala"])["sala"]
    cm.enfeites_sala()
    c = cm.tp.construir_tomada_plugue(local=cm.TOMADA, modo="externo")
    pull = 0.85
    cm.tp.puxar(c, pull)
    cm.cabo_ventilador(sala, pull, fan_dx=0.75)
    cm.cn.gato_acordar(sala, 0.85)
    cm.cn.ventilador_angulo(sala, 0.6)
    # faisca azul entre a ponta do pino e o furo da tomada (exagerada para ler no celular)
    pino = cm.tp.ponto(c, "ponta_pino_fase")
    furo = (pino[0], cm.TOMADA[1] - 0.007, pino[2])
    g = cm.ac.construir_faisca(pino, furo, seed=3, ramos=5)
    k = 14.0                                   # exagero: cresce a partir do furo, para fora da parede
    g.scale = (k, k, k)
    from mathutils import Vector
    f0 = Vector(furo)
    g.location = f0 + (g.location - f0) * k
    L = (Vector(pino) - f0).length
    glow = cm.ac._mat_em("glow faisca", (0.25, 0.5, 1.0), 14.0, alpha=0.45)
    cm.ac._esfera("glow faisca", (0, 0, 0), 0.2 * L, glow, g)      # clarao azul em volta da faisca (cresce com g)
    cm.luz_ponto("luz faisca", (pino[0], pino[1] - 0.10, pino[2]), 25, (0.45, 0.65, 1.0), 0.05)
    # ventilador afastado para dar lugar ao boneco (o cabo acompanha)
    vent = cm.bpy.data.objects.get("EP15 Sala.ventilador")
    vent.location.x += 0.75
    # boneco a direita da tomada, olhando -x, dobrado na cintura; mao esquerda (lado da parede) no cabo do plugue
    b = cm.boneco("Leo", (1.05, 1.58, 0), rotz=-cm.PI / 2, camisa=(0.1, 0.55, 0.75))
    cm.inclinar(b, 70)
    dist, alc = cm.alcancar(b, "E", (0.72, 1.80, 0.18))
    print("alcance braco:", round(dist, 2), "de", alc)
    cm.braco(b, "D", 10, 15, -20, 0)
    cm.bn.expressao(b, "surpreso")
    cm.cara_para_camera(b, yaw=-5, pitch=8)
    cm.camera((-1.5, -1.2, 1.3), (-0.1, 1.9, 0.55), 30)
    return dict(sala=sala, tomada=c, boneco=b)


# ======================================================================= s3 / s6 - tomada em corte
def montar_s3(res=(540, 960), rascunho=True):
    cm.nova_cena("escuro", res, rascunho, bloom=0.3)
    c = cm.tp.construir_tomada_plugue(local=cm.TOMADA, modo="corte")
    cm.tp.puxar(c, 0.88)
    p0 = cm.tp.ponto(c, "ponta_pino_fase")
    p1 = cm.tp.ponto(c, "mola_fase")
    pl = cm.ac.construir_plasma(p0, p1)
    cm.ac.plasma_estado(pl, 1.0)
    mn, mm, mh = cm.ac._REG[pl.name]["mats"]
    cm.ac._forca(mn, 9); cm.ac._forca(mm, 5); cm.ac._forca(mh, 1.2)     # menos estourado: o canal precisa aparecer
    centro = (p0 + p1) / 2
    cm.luz_area("luz topo", (centro.x, centro.y, centro.z + 0.30), centro, 3.5, 0.25, (1.0, 0.95, 0.9))
    cm.luz_area("luz lado", (centro.x + 0.2, centro.y - 0.2, centro.z + 0.2), centro, 0.6, 0.2, (0.8, 0.85, 1.0))
    cm.camera((centro.x, centro.y - 0.02, centro.z + 0.15), (centro.x, centro.y + 0.005, centro.z), 50)
    return dict(tomada=c, plasma=pl)


# ======================================================================= s7 - raio (climax)
def montar_s7(res=(540, 960), rascunho=True):
    cm.nova_cena("noite", res, rascunho, bloom=0.25, exposicao=0.1)
    bairro = cm.mundo(["bairro"])["bairro"]
    arv = cm.cn.ARVORE_BAIRRO
    topo_arv = (arv[0], arv[1], 9.6)
    alt_st = 7.0
    base_raio = (arv[0] + 0.3, arv[1] + 0.2, topo_arv[2] + alt_st)
    raio = cm.ac.construir_raio((arv[0] - 6, arv[1] + 4, 36.0), base_raio, seed=5, passos=14, espessura=0.12)
    st = cm.ac.construir_streamer(topo_arv, alt_st)
    cm.ac.raio_estado(raio, 1.0, 1.0)
    cm.ac.streamer_estado(st, 1.0, 1.0)
    # clarao: luz no ponto do raio banha casas e postes
    cm.luz_ponto("clarao raio", (arv[0] - 2, arv[1] - 8, 11.0), 70000, (0.75, 0.82, 1.0), 1.5)
    cm.luz_ponto("clarao nuvem", (arv[0] - 6, arv[1] + 4, 33.0), 0, (0.6, 0.55, 1.0), 3.0)
    cm.camera((-14.0, -34.0, 20.0), (arv[0] - 1.5, arv[1], 13.0), 34)
    return dict(bairro=bairro, raio=raio)


# ======================================================================= s8 - solda em vista explodida
def montar_s8(res=(540, 960), rascunho=True):
    cm.nova_cena("tarde", res, rascunho)
    gar = cm.mundo(["garagem"])["garagem"]
    cm.enfeites_garagem()
    c = cm.sd.construir_solda(local=cm.cn.BANCADA_TOPO, escala=1.3)
    cm.sd.explodir(c, 0.7)
    cm.sd.destacar(c, "eletrodo", fraca=0.4)
    b = cm.boneco("Gil", (9.95, 1.0, 0), rotz=cm.PI * 0.12, camisa=(0.85, 0.2, 0.15), bermuda=(0.12, 0.14, 0.2))
    cm.bn.pose(b, "aponta")
    cm.bn.expressao(b, "feliz")
    b["raiz"].scale = (0.85, 0.85, 0.85)
    cm.camera((8.8, -1.45, 1.4), (8.8, 1.0, 1.25), 36, dof=(2.45, 2.2))
    return dict(garagem=gar, solda=c, boneco=b)


QUADROS = {
    "s1": ("q1_gancho", montar_s1),
    "s3": ("q2_corte", montar_s3),
    "s6": ("q2_corte", montar_s3),
    "s7": ("q3_raio", montar_s7),
    "s8": ("q4_solda", montar_s8),
}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    flags = [a for a in argv if a.startswith("--")]
    pos = [a for a in argv if not a.startswith("--")]
    pasta = pos[0] if pos else os.path.join(_AQUI, "build", "teste_visual")
    quais = pos[1].split(",") if len(pos) > 1 else ["s1", "s3", "s7", "s8"]
    rascunho = "--rascunho" in flags or True      # etapa 6: sempre rascunho (540x960)
    quadro = None
    if "--quadro" in argv:
        quadro = int(argv[argv.index("--quadro") + 1])
        pos = [a for a in pos if a != str(quadro)]
        pasta = pos[0] if pos else pasta
        quais = pos[1].split(",") if len(pos) > 1 else quais
    for q in quais:
        nome, fn = QUADROS[q]
        fn(res=(540, 960), rascunho=rascunho)
        cm.render(os.path.join(pasta, nome + ".png"), frame=quadro)


if __name__ == "__main__":
    main()
