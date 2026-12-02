"""Cooktop portátil e panela do EP007, em metros e com frente em -Y."""

import math

import bpy


VIDRO_Z = 0.955
BOBINA_Z = 0.940
FUNDO_MAGNETICO = (0.955, 0.9572)
ALTURA_AGUA = 1.016
CORTE_Y = -0.022


def _material(nome, cor, rug=0.4, metal=0.0, brilho=0.0):
    mat = bpy.data.materials.get("Indução • " + nome)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new("Indução • " + nome)
    mat.diffuse_color = (*cor, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*cor, 1)
    shader.inputs["Roughness"].default_value = rug
    shader.inputs["Metallic"].default_value = metal
    if brilho:
        shader.inputs["Emission Color"].default_value = (*cor, 1)
        shader.inputs["Emission Strength"].default_value = brilho
    return mat


def _grupo(nome, pai=None):
    obj = bpy.data.objects.new(nome, None)
    bpy.context.collection.objects.link(obj)
    obj.parent = pai
    return obj


def _malha(nome, vertices, faces, mat, pai):
    mesh = bpy.data.meshes.new(nome)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(nome, mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = pai
    mesh.materials.append(mat)
    return obj


def _bisel(obj, largura, segmentos=3):
    mod = obj.modifiers.new("Arestas suaves", "BEVEL")
    mod.width = largura
    mod.segments = segmentos
    pesos = obj.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    pesos.keep_sharp = True


def _caixa(nome, centro, medida, mat, pai, raio=0.0005, giro=0.0):
    dx, dy, dz = (dim / 2 for dim in medida)
    vertices = [(x * dx, y * dy, z * dz) for x, y, z in (
        (-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
        (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1),
    )]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
             (2, 3, 7, 6), (3, 0, 4, 7)]
    obj = _malha(nome, vertices, faces, mat, pai)
    obj.location = centro
    obj.rotation_euler.z = giro
    if raio:
        _bisel(obj, raio)
    return obj


def _laje(nome, y0, y1, z, espessura, mat, pai, largura=0.290, canto=0.018):
    """Perfil arredondado em planta, com o bisel vertical próprio do vidro."""
    contorno = []
    for x, y, a0 in (
        (largura / 2 - canto, y1 - canto, 0),
        (-largura / 2 + canto, y1 - canto, 90),
        (-largura / 2 + canto, y0 + canto, 180),
        (largura / 2 - canto, y0 + canto, 270),
    ):
        for passo in range(7):
            ang = math.radians(a0 + 15 * passo)
            contorno.append((x + canto * math.cos(ang), y + canto * math.sin(ang)))
    n = len(contorno)
    vertices = [(x, y, h) for h in (z, z + espessura) for x, y in contorno]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    faces.extend((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))
    obj = _malha(nome, vertices, faces, mat, pai)
    _bisel(obj, min(0.0018, espessura * 0.2))
    return obj


def _linha(nome, pontos, raio, mat, pai, fechar=False):
    curva = bpy.data.curves.new(nome, "CURVE")
    curva.dimensions = "3D"
    curva.bevel_depth = raio
    curva.bevel_resolution = 3
    curva.use_fill_caps = True
    linha = curva.splines.new("POLY")
    linha.points.add(len(pontos) - 1)
    for ponto, pos in zip(linha.points, pontos):
        ponto.co = (*pos, 1)
    linha.use_cyclic_u = fechar
    obj = bpy.data.objects.new(nome, curva)
    bpy.context.collection.objects.link(obj)
    obj.parent = pai
    curva.materials.append(mat)
    return obj


def _anel(nome, centro, raio, esp, mat, pai, inicio=0.0, fim=math.tau):
    x, y, z = centro
    pts = [(x + raio * math.cos(a), y + raio * math.sin(a), z)
           for a in (inicio + (fim - inicio) * i / 80 for i in range(81))]
    return _linha(nome, pts, esp, mat, pai, fim - inicio >= math.tau)


def _torno(nome, perfil, mat, pai, corte=None, mat_secao=None, centro=(0, 0), passos=80):
    """Revolve o perfil fechado e secciona em um plano Y que pode deslocar do eixo."""
    vertices = []
    cx, cy = centro
    passo_angular = passos + 1
    for r, z in perfil:
        if corte is None:
            inicio, fim = 0, math.tau
        else:
            inicio = math.asin(max(-1.0, min(1.0, (corte - cy) / r)))
            fim = math.pi - inicio
        for i in range(passo_angular):
            a = inicio + (fim - inicio) * i / passos
            vertices.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    faces = []
    for j in range(len(perfil)):
        prox = (j + 1) % len(perfil)
        for i in range(passos):
            k = j * passo_angular
            l = prox * passo_angular
            faces.append((k + i, k + i + 1, l + i + 1, l + i))
    # Na volta inteira os dois ângulos coincidem. Em corte, cada borda
    # recebe uma face de fechamento no mesmo plano da serra.
    if corte is not None:
        faces.append(tuple(j * passo_angular for j in reversed(range(len(perfil)))))
        faces.append(tuple(j * passo_angular + passos for j in range(len(perfil))))
    obj = _malha(nome, vertices, faces, mat, pai)
    for pol in obj.data.polygons:
        pol.use_smooth = True
    if corte is not None:
        if mat_secao is not None:
            obj.data.materials.append(mat_secao)
        for pol in list(obj.data.polygons)[-2:]:
            pol.use_smooth = False
            pol.material_index = 1 if mat_secao is not None else 0
    return obj


def _disco(nome, raio, z0, z1, mat, pai, corte=None, mat_secao=None, centro=(0, 0),
           raio_topo=None):
    raio_topo = raio if raio_topo is None else raio_topo
    if corte is not None and centro == (0, 0):
        # D recortado com tampa planar, sem duplicar a face do corte.
        n = 81
        vertices = []
        for r, z in ((raio, z0), (raio_topo, z1)):
            a0 = math.asin(corte / r)
            for i in range(n):
                a = a0 + (math.pi - 2 * a0) * i / (n - 1)
                vertices.append((r * math.cos(a), r * math.sin(a), z))
        faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
        faces.extend((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))
        obj = _malha(nome, vertices, faces, mat, pai)
        if mat_secao is not None:
            obj.data.materials.append(mat_secao)
            obj.data.polygons[-1].material_index = 1
        for pol in list(obj.data.polygons)[2:-1]:
            pol.use_smooth = True
        return obj
    return _torno(nome, [(0.00002, z0), (raio, z0), (raio_topo, z1), (0.00002, z1)],
                  mat, pai, centro=centro, passos=52)


def _texto(nome, corpo, pos, tamanho, mat, pai):
    data = bpy.data.curves.new(nome, "FONT")
    data.body = corpo
    data.align_x = "CENTER"
    data.align_y = "CENTER"
    data.size = tamanho
    data.extrude = 0.00002
    obj = bpy.data.objects.new(nome, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = pai
    obj.location = pos
    data.materials.append(mat)
    return obj


def _controles(pai, vidro, tinta, led, corte):
    if corte:
        return
    _caixa("Janela do visor touch", (0, -0.162, VIDRO_Z + 0.00024),
           (0.037, 0.019, 0.00035), vidro, pai, 0.0001)
    _texto("Potência selecionada", "1000", (0, -0.162, VIDRO_Z + 0.00046), 0.012, led, pai)
    for x, nome in (
        (-0.109, "AQUECER"), (-0.085, "RÁPIDO"), (-0.058, "FRITAR"),
        (-0.032, "GRELHAR"), (0.032, "FERVER"), (0.057, "LENTO"),
        (0.084, "VAPOR"), (0.108, "SOPA"),
    ):
        _texto("Serigrafia " + nome, nome, (x, -0.160, VIDRO_Z + 0.00025), 0.004, tinta, pai)
        _anel("Pictograma " + nome, (x, -0.150, VIDRO_Z + 0.0003), 0.0025, 0.00025, tinta, pai)
    _texto("Selo do modelo", "SLIM TOUCH", (0, -0.134, VIDRO_Z + 0.0003), 0.006, tinta, pai)
    _texto("Tecla timer", "TIMER", (-0.108, -0.186, VIDRO_Z + 0.00025), 0.0057, tinta, pai)
    _texto("Tecla trava", "TRAVA", (-0.062, -0.186, VIDRO_Z + 0.00025), 0.0057, tinta, pai)
    for i in range(16):
        x = -0.036 + i * 0.006
        h = 0.002 + i * 0.00021
        _linha("Barra de potência", [(x, -0.192, VIDRO_Z + 0.0003),
                (x, -0.192 + h, VIDRO_Z + 0.0003)], 0.00024, tinta, pai)
    _anel("Símbolo ligar", (0.107, -0.186, VIDRO_Z + 0.0003), 0.006, 0.00042,
          tinta, pai, 1.96, math.tau + 1.18)
    _linha("Traço da tecla ligar", [(0.107, -0.188, VIDRO_Z + 0.0003),
          (0.107, -0.177, VIDRO_Z + 0.0003)], 0.00045, tinta, pai)


def _carcaca(pai, plastico, borracha, corte):
    _laje("Bandeja inferior", -0.220, 0.150, 0.922, 0.0040, plastico, pai, 0.282)
    _caixa("Parede traseira", (0, 0.146, 0.934), (0.250, 0.006, 0.022), plastico, pai, 0.0014)
    for lado in (-1, 1):
        _caixa("Parede lateral", (lado * 0.138, -0.031, 0.934),
               (0.008, 0.320, 0.023), plastico, pai, 0.0014)
        for y in (-0.176, 0.108):
            _caixa("Pé de borracha", (lado * 0.104, y, 0.9208),
                   (0.031, 0.021, 0.0020), borracha, pai, 0.0008)
    if not corte:
        _caixa("Perfil frontal", (0, -0.213, 0.933), (0.250, 0.008, 0.021),
               plastico, pai, 0.0016)
    for i in range(23):
        _caixa("Nervura da saída traseira", (-0.102 + i * 0.009, 0.150, 0.937),
               (0.003, 0.003, 0.008), borracha, pai, 0.0005)


def _ventoinha(pai, plastico, borracha, inox, cobre):
    x, y, z = 0.083, -0.130, 0.932
    _caixa("Caixa do ventilador", (x, y, z - 0.005), (0.073, 0.069, 0.005), plastico, pai)
    _anel("Aro do ventilador", (x, y, z + 0.001), 0.032, 0.0023, plastico, pai)
    _disco("Cubo do ventilador", 0.011, z, z + 0.009, borracha, pai, centro=(x, y))
    _disco("Etiqueta do ventilador", 0.0065, z + 0.009, z + 0.0092,
           inox, pai, centro=(x, y))
    for i in range(7):
        a = i * math.tau / 7
        pontos = []
        for r, t, h in ((0.009, 0.0, 0), (0.028, 0.30, 0.002),
                        (0.029, 0.77, 0.004), (0.015, 0.51, 0.005)):
            pontos.append((x + r * math.cos(a + t), y + r * math.sin(a + t), z + h))
        pa = _malha("Pá curvada do ventilador", pontos, [(0, 1, 2, 3)], plastico, pai)
        mod = pa.modifiers.new("Espessura da pá", "SOLIDIFY")
        mod.thickness = 0.0012
    _linha("Par do ventilador", [(x + 0.020, y + 0.026, z),
           (0.132, -0.106, z), (0.133, 0.025, z), (0.087, 0.060, z)], 0.001, cobre, pai)


def _placa(pai, placa, inox, azul, plastico, cobre, solda):
    coords = [(-0.115, 0.032), (-0.072, 0.032), (-0.060, 0.058),
              (0.106, 0.058), (0.125, 0.083), (0.125, 0.126), (-0.115, 0.126)]
    n = len(coords)
    verts = [(x, y, z) for z in (0.929, 0.931) for x, y in coords]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    faces.extend((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))
    _malha("Placa de potência ocre recortada", verts, faces, placa, pai)
    _caixa("Base do dissipador", (-0.067, 0.101, 0.934), (0.085, 0.043, 0.004), inox, pai)
    for i in range(10):
        _caixa("Aleta do dissipador", (-0.103 + i * 0.0080, 0.101, 0.941),
               (0.0022, 0.042, 0.013), inox, pai, 0.0002)
    for x, y, w in ((-0.084, 0.052, 0.025), (-0.019, 0.105, 0.025), (0.093, 0.092, 0.033)):
        _caixa("Capacitor de filme", (x, y, 0.938), (w, 0.018, 0.014), azul, pai, 0.0017)
    for x, y, r in ((-0.003, 0.073, 0.006), (0.021, 0.064, 0.0045),
                    (0.073, 0.115, 0.005), (0.070, 0.071, 0.004)):
        _disco("Capacitor eletrolítico", r, 0.931, 0.944, plastico, pai, centro=(x, y))
        _disco("Topo metálico", r * 0.86, 0.944, 0.9445, inox, pai, centro=(x, y))
    for i in range(36):
        a = i * math.tau / 36
        _linha("Volta do toroide da placa", [
            (0.034 + (0.010 + 0.004 * math.cos(t)) * math.cos(a),
             0.091 + (0.010 + 0.004 * math.cos(t)) * math.sin(a),
             0.940 + 0.004 * math.sin(t))
            for t in (j * math.tau / 14 for j in range(14))
        ], 0.00055, cobre, pai, True)
    for x, y in ((-0.044, 0.074), (-0.006, 0.121), (0.057, 0.075), (0.113, 0.113)):
        _caixa("Circuito integrado", (x, y, 0.9333), (0.012, 0.006, 0.004), plastico, pai)
        for i in range(5):
            for s in (-1, 1):
                _caixa("Terminal soldado", (x - 0.0045 + i * 0.0022, y + s * 0.0037, 0.9316),
                       (0.0011, 0.002, 0.001), solda, pai, 0)
    for x, y in ((-0.109, 0.118), (-0.108, 0.036), (0.115, 0.118)):
        _anel("Ilhós de fixação", (x, y, 0.9314), 0.0021, 0.00065, solda, pai)


def _comando(pai, placa, plastico, solda):
    _caixa("Placa de comando sob o touch", (0, -0.167, 0.944),
           (0.246, 0.036, 0.0016), placa, pai)
    _caixa("Bloco do display", (0, -0.163, 0.947), (0.038, 0.019, 0.0045),
           plastico, pai, 0.0006)
    for i in range(9):
        x = (i - 4) * 0.023
        if i != 4:
            _anel("Contato do comando touch", (x, -0.167, 0.946), 0.005,
                  0.00055, solda, pai)


def _bobina(pai, ferrites, cobre, suporte, inox, isolamento):
    for i in range(6):
        a = math.tau * i / 6
        _caixa("Ferrite radial", (0.057 * math.cos(a), 0.057 * math.sin(a), 0.931),
               (0.063, 0.016, 0.0034), ferrites, pai, 0.0006, a)
    _torno("Suporte circular da bobina", [(0.016, 0.933), (0.097, 0.933),
           (0.097, 0.937), (0.016, 0.937)], suporte, pai)
    pontos = []
    voltas = 19
    limite = voltas * math.tau
    for i in range(voltas * 48 + 1):
        a = -0.32 + limite * i / (voltas * 48)
        r = 0.018 + (0.092 - 0.018) * i / (voltas * 48)
        pontos.append((r * math.cos(a), r * math.sin(a), BOBINA_Z))
    espiral = _linha("Espiral contínua de cobre", pontos, 0.00165, cobre, pai)
    _linha("Terminal externo da bobina", [pontos[-1], (0.102, -0.031, BOBINA_Z),
           (0.112, -0.006, 0.937), (0.081, 0.049, 0.937)], 0.0016, cobre, pai)
    _linha("Terminal interno da bobina", [pontos[0], (0.024, -0.009, 0.933),
           (0.039, 0.019, 0.931), (0.069, 0.051, 0.931)], 0.00135, cobre, pai)
    _disco("Sensor central do tampo", 0.007, 0.943, 0.952, inox, pai)
    _anel("Isolante do sensor", (0, 0, 0.9435), 0.010, 0.0022, isolamento, pai)
    _linha("Cabo do sensor", [(0.006, 0, 0.943), (0.013, 0.010, 0.932),
           (0.049, 0.023, 0.929), (0.074, 0.062, 0.930)], 0.0011, isolamento, pai)
    return espiral


def _panela(pai, corte, inox, aluminio, ferro, agua, agua_secao, borracha, brilho):
    secao = CORTE_Y if corte else None
    base = []
    for nome, z0, z1, mat in (
        ("Fundo magnético", *FUNDO_MAGNETICO, ferro),
        ("Núcleo de alumínio", 0.9572, 0.961, aluminio),
        ("Fundo interno de inox", 0.961, 0.963, inox),
    ):
        base.append(_disco(nome, 0.090, z0, z1, mat, pai, secao))
    _torno("Parede de inox da panela", [
        (0.088, 0.961), (0.092, 0.963), (0.096, 0.978), (0.101, 1.034),
        (0.101, 1.039), (0.097, 1.039), (0.096, 1.035), (0.0915, 0.979),
        (0.087, 0.967), (0.087, 0.962),
    ], inox, pai, secao, aluminio)
    if corte:
        a = math.asin(CORTE_Y / 0.100)
        _anel("Borda polida da panela", (0, 0, 1.039), 0.100, 0.002,
              inox, pai, a, math.pi - a)
    else:
        _anel("Borda polida da panela", (0, 0, 1.039), 0.100, 0.002, inox, pai)
    for lado in (-1, 1):
        x = lado * 0.098
        for y in (-0.012, 0.020):
            _caixa("Chapa de pega da panela", (x, y, 1.012), (0.008, 0.015, 0.012),
                   inox, pai, 0.0018)
        _linha("Pega de inox", [(x, -0.012, 1.014), (lado * 0.117, -0.016, 1.016),
               (lado * 0.133, -0.008, 1.017), (lado * 0.137, 0.009, 1.017),
               (lado * 0.124, 0.020, 1.015), (x, 0.020, 1.014)], 0.0044, inox, pai)
        _linha("Revestimento da pega", [(lado * 0.130, -0.009, 1.017),
               (lado * 0.136, 0.000, 1.017), (lado * 0.137, 0.012, 1.017)],
               0.0048, borracha, pai)
    agua_obj = _disco("Água dentro da panela", 0.086, 0.964, ALTURA_AGUA,
                      agua, pai, secao, agua_secao, raio_topo=0.0935)
    if corte:
        # Bolhas superficiais pequenas. O crescimento e a convecção são outra camada.
        for i, (x, y, r) in enumerate((
            (-0.054, 0.018, 0.004), (0.024, 0.042, 0.003), (0.045, 0.008, 0.004),
            (-0.016, 0.035, 0.005), (0.058, 0.031, 0.003), (-0.025, 0.073, 0.003),
        )):
            _anel("Marca de bolha na água", (x, y, ALTURA_AGUA + 0.0004),
                  r, 0.00055, brilho, pai)
            if i % 2 == 0:
                _anel("Ondulação curta", (x, y, ALTURA_AGUA + 0.00025),
                      r * 1.8, 0.00024, brilho, pai)
    return base, agua_obj


def construir_fogao_inducao(modo="normal"):
    """Constrói a mesma montagem nos estados normal, explodido ou em corte."""
    if modo not in {"normal", "explodido", "corte"}:
        raise ValueError(f"Modo de visualização desconhecido: {modo}")
    corte = modo == "corte"
    raiz = _grupo("Cooktop • conjunto")
    carcaca = _grupo("Cooktop • carcaça", raiz)
    ventilacao = _grupo("Cooktop • ventilação", raiz)
    potencia = _grupo("Cooktop • placa de potência", raiz)
    comandos = _grupo("Cooktop • placa de comando", raiz)
    conjunto_bobina = _grupo("Cooktop • conjunto de indução", raiz)
    mesa = _grupo("Cooktop • mesa vitrocerâmica", raiz)
    recipiente = _grupo("Panela • conjunto", raiz)

    plastico = _material("polímero grafite", (0.026, 0.032, 0.042), 0.40)
    borracha = _material("borracha escura", (0.009, 0.010, 0.013), 0.52)
    vidro = _material("vitrocerâmica preta", (0.008, 0.012, 0.017), 0.18, 0.28)
    face_vidro = _material("seção do tampo", (0.08, 0.15, 0.17), 0.29, 0.23)
    visor = _material("vidro do visor", (0.015, 0.025, 0.029), 0.20)
    tinta = _material("serigrafia do painel", (0.52, 0.64, 0.63), 0.31, brilho=0.13)
    led = _material("visor vermelho", (0.90, 0.029, 0.013), 0.32, brilho=1.4)
    cobre = _material("cobre esmaltado", (0.76, 0.22, 0.074), 0.29, 0.63)
    inox = _material("inox escovado", (0.60, 0.69, 0.73), 0.28, 0.79)
    aluminio = _material("alumínio acetinado", (0.47, 0.51, 0.54), 0.35, 0.53)
    ferro = _material("inox magnético", (0.28, 0.31, 0.32), 0.38, 0.66)
    ferrites = _material("ferrite fosca", (0.085, 0.093, 0.104), 0.66, 0.17)
    placa = _material("circuito ocre", (0.55, 0.35, 0.13), 0.42, 0.14)
    solda = _material("solda e contatos", (0.61, 0.63, 0.60), 0.29, 0.75)
    azul = _material("capacitor azul", (0.031, 0.074, 0.19), 0.37, 0.13)
    isolamento = _material("isolamento e fibra", (0.28, 0.24, 0.17), 0.63)
    agua = _material("superfície azul da água", (0.021, 0.265, 0.42), 0.155, 0.18)
    agua_secao = _material("água em corte", (0.017, 0.18, 0.31), 0.33, 0.13, 0.12)
    brilho = _material("ondulações de água", (0.26, 0.70, 0.83), 0.27, brilho=0.22)

    _carcaca(carcaca, plastico, borracha, corte)
    _ventoinha(ventilacao, plastico, borracha, inox, cobre)
    _placa(potencia, placa, inox, azul, plastico, cobre, solda)
    _comando(comandos, placa, plastico, solda)
    espiral = _bobina(conjunto_bobina, ferrites, cobre, borracha, inox, isolamento)
    if corte:
        _laje("Mesa vitrocerâmica em corte", CORTE_Y, 0.150, 0.951, 0.004,
              vidro, mesa, canto=0.0008)
        _caixa("Borda didática da mesa", (0, CORTE_Y - 0.0004, 0.953),
               (0.288, 0.0007, 0.0034), face_vidro, mesa, 0)
        a = math.asin(CORTE_Y / 0.100)
        _anel("Círculo de 200 mm", (0, 0, VIDRO_Z + 0.0002), 0.100, 0.0005,
              tinta, mesa, a, math.pi - a)
    else:
        _laje("Mesa vitrocerâmica", -0.220, 0.150, 0.951, 0.004, vidro, mesa)
        _anel("Círculo de 200 mm", (0, 0, VIDRO_Z + 0.0002), 0.100, 0.00050, tinta, mesa)
    _controles(mesa, visor, tinta, led, corte)
    bases, agua_obj = _panela(recipiente, corte, inox, aluminio, ferro, agua,
                             agua_secao, borracha, brilho)
    if modo == "explodido":
        ventilacao.location.z = 0.033
        potencia.location.z = 0.067
        comandos.location.z = 0.090
        conjunto_bobina.location.z = 0.152
        mesa.location.z = 0.225
        recipiente.location.z = 0.279

    return {
        "raiz": raiz, "carcaca": carcaca, "ventilacao": ventilacao, "potencia": potencia,
        "comando": comandos, "bobina": conjunto_bobina, "espiral": espiral, "mesa": mesa,
        "panela": recipiente, "bases": bases, "agua": agua_obj,
        "vidro_z": VIDRO_Z, "bobina_z": BOBINA_Z, "fundo_magnetico": FUNDO_MAGNETICO,
        "altura_agua": ALTURA_AGUA, "corte_y": CORTE_Y,
    }

