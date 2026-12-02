"""Direção e movimentos do EP014 no mesmo gerador e quintal."""
import math
import re

import bpy
from mathutils import Vector

from alternador_3d import animar_alternador, construir_alternador, definir_modo, explodir_alternador
from boneco_3d import aceno_mao, construir_boneco, expressao, piscar, pose
from cenario_3d import animar_bicicleta, compactar_cenario, construir_cenario, estado_lampada
from estrutura_3d import (construir_estrutura, esfera, explodir_estrutura, haste, material,
                          modo_estrutura, mostrar, texto, vazio)
from motor_3d import animar_motor, construir_motor, explodir_motor, modo_motor, raio_x_motor


def q(t, palavra, fallback):
    for entrada in t["pal"]:
        if re.sub(r"[^\w]", "", entrada["palavra"].casefold()) == palavra.casefold():
            return max(1, int(1 + round(entrada["inicio"] * t["fps"])))
    return max(1, int(1 + fallback * (t["n"] - 1)))


def luz(nome, local, alvo, energia, tamanho, cor):
    dados = bpy.data.lights.new(nome, "AREA")
    dados.energy, dados.size, dados.color = energia, tamanho, cor
    obj = bpy.data.objects.new(nome, dados)
    bpy.context.collection.objects.link(obj)
    obj.location = local
    obj.rotation_euler = (Vector(alvo) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


def _posicionar_camera(camera, pos, alvo, frame):
    camera.location = pos
    camera.rotation_euler = (Vector(alvo) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.keyframe_insert(data_path="location", frame=frame)
    camera.keyframe_insert(data_path="rotation_euler", frame=frame)


def corte(cena, frame, pos, alvo, lente, fim=None, pos_final=None, alvo_final=None):
    dados = bpy.data.cameras.new("Enquadramento vertical")
    dados.lens, dados.sensor_fit, dados.sensor_height = lente, "VERTICAL", 36
    obj = bpy.data.objects.new("Câmera", dados)
    bpy.context.collection.objects.link(obj)
    _posicionar_camera(obj, pos, alvo, frame)
    if fim is not None and fim > frame:
        _posicionar_camera(obj, pos_final if pos_final is not None else pos,
                           alvo_final if alvo_final is not None else alvo, fim)
    marcador = cena.timeline_markers.new(f"Plano {frame:04d}", frame=int(frame))
    marcador.camera = obj
    if cena.camera is None:
        cena.camera = obj


def mundo(modo, quente=False):
    cena = bpy.context.scene
    cena.render.engine = "BLENDER_EEVEE"
    cena.view_settings.view_transform = "AgX"
    cena.world = bpy.data.worlds.new("Céu azul do apagão")
    cena.world.use_nodes = True
    fundo = cena.world.node_tree.nodes.get("Background")
    fundo.inputs["Color"].default_value = (.14, .23, .41, 1)
    fundo.inputs["Strength"].default_value = .37
    luz("Céu sobre o quintal", (-3.5, -4.2, 6.8), (0, 1, .4), 1450, 5.7, (.66, .79, 1))
    luz("Reflexo quente à direita", (2.55, -1.7, 3.8), (0, .3, .5),
        730 if quente else 510, 3.65, (1, .68 if quente else .77, .49 if quente else .61))
    luz("Recorte superior", (-1.65, 2.8, 3.4), (0, 0, .65), 560, 2.8, (.66, .80, 1))
    luz("Preenchimento bem difuso do mecanismo", (-.1, -1.25, 1.28), (0, 0, .4), 62, 1.1,
        (.93, .90, 1))
    motor = construir_motor(modo)
    alternador = construir_alternador(modo)
    estrutura = construir_estrutura(modo)
    morador = personagem("Caio", (-.91, -.48, 0), (.06, .07), (.034, .29, .23), escala=.72)
    vizinha = personagem("Nina", (1.55, 1.19, 0), (.32, 0), (.37, .13, .42),
                         pele=(.29, .107, .065), escala=.73)
    vizinha["raiz"].rotation_euler.z = -.46
    dados = construir_cenario()
    removidos = compactar_cenario(dados)
    print(f"Cenário: {removidos} malhas agrupadas.", flush=True)
    dados.update(cena=cena, motor=motor, alternador=alternador, estrutura=estrutura,
                 morador=morador, vizinha=vizinha)
    return dados


def personagem(nome, local, mira, camisa, pele=(.56, .284, .14), escala=.83):
    boneco = construir_boneco(nome, local, pele=pele, camisa=camisa, bermuda=(.035, .063, .11))
    boneco["raiz"].scale = (escala,) * 3
    virar(boneco, mira)
    return boneco


def virar(boneco, mira, frame=None):
    raiz = boneco["raiz"]
    raiz.rotation_euler.z = math.atan2(mira[0] - raiz.location.x, raiz.location.y - mira[1])
    if frame is not None:
        raiz.keyframe_insert(data_path="rotation_euler", frame=frame)


def mover(obj, frame, local):
    obj.location = local
    obj.keyframe_insert(data_path="location", frame=frame)


def modo(d, nome, frame):
    modo_estrutura(d["estrutura"], nome, frame)
    modo_motor(d["motor"], nome, frame)
    definir_modo(d["alternador"], nome, frame)


def chave_motor(d, f, angulo, campo=1, acelerador=.35, puxada=0):
    animar_motor(d["motor"], f, angulo, acelerador=acelerador, puxada=puxada)
    animar_alternador(d["alternador"], f, angulo, campo=campo)


def girar(d, frames, angulo=lambda f: f * .21, campo=lambda f: 1.0, carga=lambda f: .35):
    for f in frames:
        chave_motor(d, f, angulo(f), campo(f), carga(f))


def mostra(d, nome, frame, valor):
    mostrar(d[nome]["raiz"], valor, frame)


def sinal(nome, corpo, pos, tamanho, cor):
    return texto(nome, corpo, pos, tamanho, material(nome, cor, emissao=.36))


def pisca(d, t):
    for nome in ("morador", "vizinha"):
        for f in range(47 if nome == "morador" else 81, t["n"] - 4, 97):
            piscar(d[nome], f)


def overlay_sequencia(nome, pontos, cor, raio=.010):
    mat = material(nome, cor, .05, .27, .6)
    return haste(nome, pontos, raio, mat, suave=len(pontos) > 2)


def fluir(nome, caminho, cor, inicio, fim, raio=.010, qtd=6):
    pontos = [Vector(p) for p in caminho]
    segmentos = [q - p for p, q in zip(pontos, pontos[1:])]
    acumulado = [0.0]
    for trecho in segmentos:
        acumulado.append(acumulado[-1] + trecho.length)
    mat = material(nome, cor, 0, .31, .8)
    for k in range(qtd):
        item = esfera(nome, pontos[0], (raio,) * 3, mat)
        mostrar(item, False, 1)
        mostrar(item, True, inicio)
        mostrar(item, False, fim)
        for f in range(inicio, fim, 3):
            distancia = ((f - inicio) / 52 + k / qtd) % 1 * acumulado[-1]
            for j, trecho in enumerate(segmentos):
                if distancia < acumulado[j + 1]:
                    mover(item, f, pontos[j] + trecho * ((distancia - acumulado[j]) / trecho.length))
                    break


def _plano_aberto(c, frame=1, fim=None):
    corte(c, frame, (2.95, -6.4, 2.64), (.17, .08, .92), 36, fim,
          (2.65, -6.0, 2.49), (.16, .09, .89))


def s1(d, t):
    c, b = d["cena"], d["morador"]
    f_corda = q(t, "corda", .48)
    f_acende = max(f_corda + 25, q(t, "acende", .71) + 5)
    _plano_aberto(c, fim=f_corda - 1)
    corte(c, f_corda, (-.62, -2.2, 1.24), (-.46, -.13, .47), 57,
          f_acende - 1, (-.46, -1.89, 1.09), (-.46, -.13, .47))
    corte(c, f_acende, (1.94, -3.85, 1.75), (.35, -.04, .63), 52, t["n"],
          (1.38, -3.48, 1.51), (.31, -.05, .64))
    chave_motor(d, 1, 0, 0)
    chave_motor(d, f_corda, 0, 0)
    chave_motor(d, f_corda + 11, math.tau * 1.8, .3, puxada=.94)
    chave_motor(d, f_corda + 23, math.tau * 4, 1)
    for f in range(f_corda + 26, t["n"] + 1, 3):
        chave_motor(d, f, math.tau * 4 + (f - f_corda - 25) * .29)
    estado_lampada(d, 1, False, 1)
    estado_lampada(d, 1, True, f_acende)
    expressao(b, "pensativo", 1)
    pose(b, "queixo", 1)
    # O ombro e o cotovelo estendem o braço durante o puxão.
    pose(b, "aponta", f_corda - 12)
    b["tronco"].rotation_euler.x = math.radians(-25)
    b["tronco"].keyframe_insert(data_path="rotation_euler", frame=f_corda - 12)
    b["tronco"].rotation_euler.x = math.radians(-9)
    b["tronco"].keyframe_insert(data_path="rotation_euler", frame=f_corda + 16)
    pose(b, "neutro", f_acende)
    expressao(b, "surpreso", f_acende + 8)
    virar(b, (1.0, .06), f_acende + 12)
    pose(b, "aponta", f_acende + 20)


def s2(d, t):
    c = d["cena"]
    fx = max(18, q(t, "gasolina", .30))
    fcarb = max(fx + 40, q(t, "carburador", .51))
    corte(c, 1, (1.05, -3.1, 1.32), (0, 0, .54), 50,
          fx - 1, (.95, -2.75, 1.23), (0, 0, .54))
    corte(c, fx, (1.37, -3.35, 1.7), (.04, 0, .66), 42,
          fcarb - 1, (1.18, -3.14, 1.53), (.02, 0, .65))
    corte(c, fcarb, (-.83, -1.28, .93), (-.36, -.064, .55), 57,
          t["n"], (-.71, -1.12, .86), (-.35, -.04, .55))
    modo(d, "externo", 1)
    raio_x_motor(d['motor'], 0, max(1, fx-13))
    raio_x_motor(d['motor'], .92, fx-1)
    modo(d, 'corte', fx)
    for f, v in ((1, 0), (fx, 0), (fx + 23, .88), (max(fx + 24, fcarb-18), .88), (fcarb-1, 0)):
        explodir_motor(d["motor"], v, f)
        explodir_alternador(d["alternador"], v * .72, f)
        explodir_estrutura(d["estrutura"], v, f)
    mostrar(d["estrutura"]["quadro"], True, 1)
    mostrar(d["estrutura"]["quadro"], False, fcarb)
    mover(d["estrutura"]["tanque"], fcarb, (0, .23, .16))
    girar(d, range(1, t["n"] + 1, 3))
    estado_lampada(d, 1, True, 1)
    fluir("Gasolina até o carburador", [(-.443,.005,.692),(-.479,-.044,.652),(-.498,-.088,.609),(-.485,-.114,.581)],
          (1,.30,.025), fcarb, t["n"], .011, 4)
    fluir("Ar da admissão", [(-.466,-.16,.532),(-.466,-.114,.532),(-.441,-.009,.548),(-.397,.031,.563),(-.285,.075,.569)],
          (.21,.73,1), fcarb, t["n"], .009, 5)


def s3(d, t):
    c = d["cena"]
    mostrar(d["estrutura"]["quadro"], False)
    mostrar(d["estrutura"]["tanque"], False)
    f_adm, f_comp = q(t, "desce", .13), q(t, "comprime", .29)
    f_ign, f_exp = q(t, "faísca", .47), q(t, "expandem", .56)
    f_escape = q(t, "escape", .74)
    corte(c, 1, (-.68,-1.48,.77), (-.28,0,.49), 60)
    corte(c, f_ign, (-.24,-.68,.91), (-.284,.085,.584), 71)
    corte(c, f_exp, (-.74,-1.24,.77), (-.28,.038,.51), 65)
    corte(c, f_escape, (.76,.94,.89), (-.08,.255,.515), 53,
          t["n"], (.90,1.04,.83), (-.06,.262,.51))
    chave_motor(d, 1, 0)
    chaves = [(1, 0.0), (f_adm, .03), (max(f_adm+1, f_comp-1), math.pi-.03),
              (f_ign, math.tau-.028), (f_exp, math.tau+.22),
              (f_escape, 2.97 * math.pi), (max(f_escape+2,t["n"]-7), 2*math.tau)]
    for (a, alfa), (b, beta) in zip(chaves, chaves[1:]):
        for f in range(a, b+1, 2):
            chave_motor(d, f, alfa+(beta-alfa)*(f-a)/(b-a))
    spark = overlay_sequencia("Faísca ampliada",
          [(-.285,.078,.576),(-.281,.082,.574),(-.286,.083,.571),(-.284,.086,.568)],
          (.58,.78,1), .004)
    mostrar(spark, False, 1)
    mostrar(spark, True, f_ign)
    mostrar(spark, False, f_ign+3)
    fluir("Mistura entrando", [(-.44,-.125,.530),(-.34,-.053,.553),(-.285,.075,.592),(-.285,.059,.534)],
          (.29,.74,1), f_adm, f_comp, .010, 5)
    fluir("Gases avançam ao abafador", [(-.285,.086,.58),(-.23,.172,.576),(-.12,.258,.523),(-.054,.307,.511),(-.054,.43,.51)],
          (1,.34,.08), f_escape, t["n"], .012, 6)


def s4(d, t):
    c = d["cena"]
    f_bike, f_biela, f_eixo = q(t, "pedal", .21), q(t, "biela", .53), q(t, "eixo", .78)
    corte(c, 1, (-1.7,-3.2,1.54), (-.3,.04,.72), 46)
    corte(c, f_bike, (-2.26,-.08,.83), (-2.06,1.48,.46), 59,
          f_biela-1, (-2.18,.29,.71), (-2.06,1.48,.42))
    corte(c, f_biela, (-.75,-1.20,.73), (-.27,.009,.43), 59)
    corte(c, f_eixo, (.50,-1.91,.73), (-.01,0,.36), 56,
          t["n"], (.87,-1.78,.69), (.14,.0,.37))
    for f in range(1, t["n"]+1, 3):
        animar_bicicleta(d, (f-f_bike)*.065, frame=f)
        chave_motor(d, f, (f-f_biela)*.093)
    bike_boneco = personagem("Ciclista", (-2.06, 1.47, .25), (0,1.5), (.78,.25,.037), escala=.60)
    pose(bike_boneco, "aponta", 1)


def s5(d, t):
    c = d["cena"]
    f_volta = q(t, "volta", .51)
    f_giro = max(f_volta+13, q(t, "girar", .60))
    f_luz = max(f_giro+35, q(t, "tensão", .92))
    corte(c, 1, (.73,-1.55,.77), (.22,0,.41), 60)
    f_apaga = q(t, "apagada", .47)
    corte(c, f_apaga, (1.88,-3.8,1.60), (.48,-.03,.62), 49)
    corte(c, f_giro, (.83,-1.31,.85), (.23,0,.42), 55,
          t["n"], (.97,-1.18,.80), (.27,0,.42))
    chave_motor(d, 1, 0)
    chave_motor(d, f_giro-1, 0)
    for f in range(f_giro, t["n"]+1, 3):
        chave_motor(d, f, (f-f_giro)*.15)
    estado_lampada(d, 1, False, 1)
    estado_lampada(d, 1, True, f_luz)
    expressao(d["morador"], "pensativo", 1)
    expressao(d["morador"], "surpreso", f_luz + 6)
    # P&B no erro e no rebobinar. A chave do compositor usa o frame da cena.
    arvore = bpy.data.node_groups.new("Rebobinar · preto e branco", "CompositorNodeTree")
    c.compositing_node_group = arvore
    arvore.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    origem = arvore.nodes.new("CompositorNodeRLayers")
    sat = arvore.nodes.new("CompositorNodeHueSat")
    saida = arvore.nodes.new("NodeGroupOutput")
    arvore.links.new(origem.outputs["Image"], sat.inputs["Image"])
    arvore.links.new(sat.outputs["Image"], saida.inputs["Image"])
    for f, v in ((1,0.0),(f_giro-1,0.0),(f_giro,1.0)):
        sat.inputs["Saturation"].default_value = v
        sat.inputs["Saturation"].keyframe_insert(data_path="default_value", frame=f)


def _onda():
    pontos = [(.055 + k*.0075,-.133,.66 + .036*math.sin(k*math.tau/54)) for k in range(55)]
    return overlay_sequencia("Um ciclo de tensão alternada", pontos, (1,.57,.026), .006)


def s6(d, t):
    c = d["cena"]
    f_rpm, f_circuito, f_outra = q(t,"três",.38), q(t,"circuito",.67), q(t,"outra",.84)
    corte(c, 1, (1.12,-1.60,.85), (.23,-.025,.47), 53, f_rpm-1,
          (1.00,-1.38,.79), (.23,-.015,.48))
    corte(c, f_rpm, (.86,-1.93,1.1), (.15,0,.5), 57)
    corte(c, f_circuito, (1.35,-2.25,.98), (.55,-.13,.54), 52, f_outra-1,
          (1.85,-2.20,1.43), (.71,.03,.73))
    corte(c, f_outra, (2.46,-3.03,1.77), (.92,.06,.75), 48)
    f_ritmo = max(25,f_rpm-2)
    girar(d, range(1,t["n"]+1,2), lambda f: math.tau*min(f/f_ritmo,1) + max(0,f-f_ritmo)*.23)
    onda = _onda()
    mostrar(onda, False, 1)
    mostrar(onda, True, q(t,"ciclo",.29))
    mostrar(onda, False, f_circuito)
    estado_lampada(d, 1, True, 1)
    estado_lampada(d, 2, False, 1)
    estado_lampada(d, 2, True, f_outra+10)
    fluir("Circuito da tomada", [(.25,-.39,.48),(.3,-.485,.29),(.60,-.47,.06),(.95,.13,.06),(.97,.1,.9)],
          (1,.53,.022), f_circuito, t["n"], .011, 6)


def s7(d, t):
    c = d["cena"]
    mostrar(d["estrutura"]["quadro"], False)
    mostrar(d["estrutura"]["tanque"], False)
    f_rot, f_avr, f_campo = q(t,"rotação",.24), q(t,"tensão",.48), q(t,"corrente",.73)
    corte(c, 1, (.64,-1.92,1.12), (-.05,0,.5), 56)
    corte(c, f_rot, (-.81,-1.15,.79), (-.36,-.09,.53), 66)
    corte(c, f_avr, (1.22,-1.29,.98), (.365,.035,.44), 61,
          t["n"], (1.08,-1.17,.91), (.36,.023,.42))
    ang = 0
    for f in range(1,t["n"]+1,3):
        acel = .29 + .32 * min(1,max(0,(f-f_rot)/32))
        ajuste = .64 + .32 * min(1,max(0,(f-f_campo)/26))
        queda = .18 * max(0, 1-abs(f-f_rot+10)/32)
        ang += 3*(.25-queda)
        chave_motor(d, f, ang, ajuste, acel)
    estado_lampada(d, 1, True, 1)
    estado_lampada(d, 2, True, 1)
    giro = sinal("Indicador de giro", "RPM", (-.35,-.18,.665), .043, (.46,.80,1))
    tensao = sinal("Indicador de tensão", "V", (.41,-.145,.66), .049, (1,.67,.17))
    mostrar(giro, False, 1)
    mostrar(giro, True, f_rot)
    mostrar(giro, False, f_avr)
    mostrar(tensao, False, 1)
    mostrar(tensao, True, f_avr)


def s8(d, t):
    c = d["cena"]
    f_gas, f_caminho, f_tomada = q(t,"monóxido",.30), q(t,"caminho",.58), q(t,"tomada",.96)
    corte(c, 1, (3.2,-6.6,7.7), (-.88,2.65,.2), 29, f_gas-1,
          (3.65,-6.4,6.6), (-.76,2.37,.15))
    corte(c, f_gas, (1.61,-3.31,1.76), (.07,.15,.62), 48)
    corte(c, f_caminho, (-.73,-2.42,1.08), (-.21,0,.49), 60, f_tomada-1,
          (.89,-2.32,1.05), (.25,0,.45))
    corte(c, f_tomada, (1.97,-3.95,1.60), (.52,.04,.72), 49)
    modo(d,"externo",1)
    modo(d,"corte",f_caminho)
    modo(d,"externo",f_tomada)
    girar(d, range(1,t["n"]+1,3))
    estado_lampada(d,1,True,1)
    estado_lampada(d,2,True,1)


def s9(d, t):
    c,b = d["cena"],d["morador"]
    f_comenta, f_olha = q(t,"comenta",.43), q(t,"olha",.69)
    corte(c,1,(-.11,-3.2,1.43),(-.58,-.18,.86),51,f_olha-1,
          (.04,-3.02,1.46),(-.57,-.18,.86))
    _plano_aberto(c,f_olha)
    estado_lampada(d,1,True,1)
    estado_lampada(d,2,True,1)
    expressao(b,"feliz",1)
    virar(b,(.0,-3.9),1)
    pose(b,"aceno",f_comenta)
    aceno_mao(b,f_comenta,f_olha, ciclo=15)
    virar(b,(.98,.1),f_olha+4)
    pose(b,"aponta",f_olha+4)
    girar(d,range(1,t["n"]+1,3))


CENAS = {f"s{i}": cena for i, cena in enumerate((s1,s2,s3,s4,s5,s6,s7,s8,s9),1)}


def construir_cena(sid, tempo):
    inicial = "externo" if sid in {"s1","s2","s8","s9"} else "corte"
    d = mundo(inicial, quente=sid == "s9")
    pisca(d,tempo)
    CENAS[sid](d,tempo)
    return d["cena"]
