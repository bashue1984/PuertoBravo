"""Escenas interiores: teclas y callbacks nativos sobre las mismas personas."""
import copy

import pygame
import pytest

from juego import combate_interiores as CI, menus_juego, necesidades_npc as N, seleccion_robo, vida_sigue as VS
from juego.entidades import Persona, Objeto
from juego.menus import Menu, Opcion


def preparar(robot):
    p = robot.nueva_partida()
    for k, v in dict(permitir_trucos=True, sucesos=False, patrullas_calle=False,
                     ambulancias=False, vida_realista=False, bomberos_acuden=False,
                     invulnerable=True, punteria="completa").items():
        p.cfg[k] = v
    p.personas, p.vehiculos, p.objetos, p.explosiones = [], [], [], []
    p.mision = p.trabajo = None
    p.t_poblar = p.t_evento = 1e9
    l = next(l for l in p.mundo.lugares.values() if l.tipo in ("bar", "comida", "tienda"))
    p.j.x, p.j.y = l.x, l.y
    return p, l


def ocupante(p, l, tipo="enemigo"):
    q = Persona(tipo, l.x, l.y, "Cliente real")
    q.necesidades_lugar, q.necesidades_mapa = l.id, l.mapa
    q.salud = 100
    q.hostil, q.estado, q.arma = tipo == "enemigo", "ataca" if tipo == "enemigo" else "quieto", "pistola"
    p.personas.append(q)
    return q


def abrir(p, l):
    assert CI.abrir(p, l)
    s = p.app.pila[-1]
    assert isinstance(s, CI.Escena)
    return s


def test_duracion_183_necesidades_dentro_y_fuera_avanzan_mismos_minutos(robot):
    p, l = preparar(robot)
    p.cfg["vida_realista"] = True
    p.cfg["duracion_dia"] = "muy_largo"
    p.cfg["ritmo_necesidades"] = "realista"
    dentro = ocupante(p, l, "civil")
    fuera = Persona("civil", l.x+5, l.y, "Persona exterior")
    fuera.arma, fuera.hostil, fuera.activo = None, False, False
    p.personas.append(fuera)
    for q in (dentro, fuera):
        N._preparar(p, q)
        q.hambre = q.sed = q.sueno = q.suciedad = 0
    abrir(p, l)
    reloj = p.reloj
    robot.frames(2, dt=.05)
    minutos = .1 * p.ritmo_reloj()
    assert p.reloj == pytest.approx(reloj + minutos)
    assert dentro.hambre == pytest.approx(minutos * N.HAMBRE_POR_MINUTO)
    assert fuera.hambre == pytest.approx(dentro.hambre)
    assert fuera.sueno == pytest.approx(dentro.sueno)


def test_edificios_reales_mod_y_fuentes_no_confundidos(robot):
    p, l = preparar(robot)
    assert CI.es_edificio(l)
    for ident in ("fabrica", "pl_control", "iglesia", "sl_universidad", "mf_prision"):
        assert CI.es_edificio(p.lugares[ident]), ident
    for ident in ("plaza_vieja", "plaza_mayor", "ff_fuente", "golf", "mirador"):
        assert not CI.es_edificio(p.lugares[ident]), ident
    m = Menu(p.app, l.nombre, [Opcion("Salir", ayuda="Cerrar")])
    CI.con_menu(p, l, m)
    CI.con_menu(p, l, m)
    assert sum(o.texto == "Combatir dentro del edificio" for o in m.opciones) == 1


def test_mismos_clientes_no_blancos_de_calle_y_contexto_restaurado(robot):
    p, l = preparar(robot)
    q = ocupante(p, l)
    fuera = Persona("enemigo", l.x, l.y, "Fuera")
    fuera.hostil = True
    p.personas.append(fuera)
    gente, mundo, pos = p.personas, p.mundo, p.pos()
    assert N.oculto(p, q) and q not in p._objetivos(True)
    p.danar_persona(q, 1000)
    p.herir_por_otro(q, 1000, fuera)
    assert q.salud == 100
    s = abrir(p, l)
    with s.contexto():
        assert p.personas == [q] and not N.oculto(p, q)
        assert q in p._objetivos(True) and fuera not in p._objetivos(True)
        assert p.mundo is s.mundo
    assert p.personas is gente and p.mundo is mundo and p.pos() == pos
    assert (q.x, q.y) == (l.x, l.y) and not hasattr(q, "_interior_pos_original")
    robot.tecla(pygame.K_ESCAPE, pygame.KMOD_SHIFT)
    assert p._combate_interior is None


def test_disparo_y_explosivo_reales_no_hieren_fuera_ni_avanzan_proyectiles_de_calle(robot, monkeypatch):
    p, l = preparar(robot)
    q = ocupante(p, l)
    q.salud = 1000
    fuera = Persona("enemigo", 50, 50, "Exterior en mismas coordenadas")
    fuera.hostil = True
    p.personas.append(fuera)
    exterior = {"t": .01, "x": l.x, "y": l.y, "radio": 20, "dano": 1000, "arma": "granada"}
    p.explosiones = [exterior]
    p.j.armas["pistola"] = {"cargador": 10, "reserva": 0}
    p.j.arma = "pistola"
    s = abrir(p, l)
    s.posiciones[q] = 50, 48
    s.objetivo = q
    monkeypatch.setattr("juego.combate.random.random", lambda: 0)
    robot.tecla(pygame.K_SPACE)
    assert q.salud < 1000 and p.j.armas["pistola"]["cargador"] == 9
    assert fuera.salud == 50 and exterior["t"] == .01
    p.j.armas["granada"] = {"cargador": 1, "reserva": 0}
    p.j.arma, p.j.t_ataque = "granada", 0
    salud = q.salud
    robot.tecla(pygame.K_SPACE)
    assert s.explosiones and p.explosiones == [exterior]
    robot.frames(70)
    assert q.salud < salud and fuera.salud == 50 and exterior["t"] == .01


def test_inventario_armas_y_robo_nativos_sin_duplicar_cliente(robot):
    p, l = preparar(robot)
    q = ocupante(p, l, "civil")
    p.truco_alternar("robar_objetivo")
    p.j.armas["pistola"] = {"cargador": 10, "reserva": 0}
    s = abrir(p, l)
    robot.tecla(pygame.K_q, pygame.KMOD_SHIFT)
    assert s.objetivo is q
    robot.tecla(pygame.K_i)
    menu = p.app.pila[-1]
    menu.i = next(i for i, o in enumerate(menu.opciones) if o.texto == "Armas")
    robot.tecla(pygame.K_RETURN)
    categorias = p.app.pila[-1]
    categorias.i = next(i for i, o in enumerate(categorias.opciones) if o.texto == "A distancia")
    robot.tecla(pygame.K_RETURN)
    armas = p.app.pila[-1]
    armas.i = next(i for i, o in enumerate(armas.opciones) if o.texto.startswith(p.armas_d["pistola"]["nombre"]))
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is s and p.j.arma == "pistola"
    with s.contexto():
        assert seleccion_robo.obtener_seleccion(p) is q
    robot.tecla(pygame.K_e)
    dinero = p.j.dinero
    assert q.tr_robo_tomado
    robot.tecla(pygame.K_e)
    assert p.j.dinero == dinero
    robot.tecla(pygame.K_ESCAPE, pygame.KMOD_SHIFT)
    s2 = abrir(p, l)
    assert s2 is s and s.gente == [q] and q.tr_robo_tomado


def test_cero_mundo_conserva_npc_y_disparo_propio_y_reanuda_represalia(robot, monkeypatch):
    p, l = preparar(robot)
    q = ocupante(p, l)
    q.t_disparo = 0
    p.cfg["invulnerable"] = False
    p.j.salud = p.j.salud_max = 1000
    p.truco_alternar("velocidad_mundo")
    p.tru()["velocidad"] = 0
    p.j.armas["pistola"] = {"cargador": 20, "reserva": 0}
    p.j.arma = "pistola"
    s = abrir(p, l)
    s.objetivo = q
    s.posiciones[q] = 50, 48
    monkeypatch.setattr("juego.combate.random.random", lambda: 0)
    reloj, posicion, salud = p.reloj, s.posiciones[q], p.j.salud
    robot.frames(20)
    assert p.reloj == reloj and s.posiciones[q] == posicion and p.j.salud == salud
    robot.tecla(pygame.K_SPACE)
    assert q.salud < 100
    p.tru()["velocidad"] = 100
    robot.frames(20)
    assert p.reloj > reloj and p.j.salud < salud


def test_vehiculo_real_ocupado_pose_vuelo_y_trabajo_intactos(robot):
    p, l = preparar(robot)
    v = p.crear_vehiculo("helicoptero", l.x, l.y, 72, None)
    p._subir(v, False)
    v.vel, v.alt, v.vz, v.fase = 21, 120, 3, "vuelo"
    p.truco_alternar("edificios_desde_vehiculo")
    trabajo = p.trabajo = {"tipo": "prueba", "ficha": {"pasos": [1, 2]}}
    pose = tuple(getattr(v, k) for k in CI._POSE if hasattr(v, k))
    q = ocupante(p, l)
    s = abrir(p, l)
    with s.contexto():
        from juego import trucos_armas as A
        assert p.j.veh is v and p.vehiculos == [v] and A.posicion(p)[2] == 0
        assert v.vel == 0 and q in p.personas
    robot.frames(2)
    robot.tecla(pygame.K_ESCAPE, pygame.KMOD_SHIFT)
    assert p.j.veh is v and p.trabajo is trabajo
    assert tuple(getattr(v, k) for k in CI._POSE if hasattr(v, k)) == pose


def test_guardado_desde_contexto_usa_puerta_y_botin_se_guarda_una_vez(robot):
    p, l = preparar(robot)
    q = ocupante(p, l)
    pose, mundo = p.pos(), p.mundo
    s = abrir(p, l)
    o = Objeto("dinero", "Dinero real", 50, 44)
    o.valor = 17
    s.objetos.append(o)
    with s.contexto():
        q.salud = 31
        d = p.a_dict()
        assert p.mundo is s.mundo
    assert (d["jugador"]["x"], d["jugador"]["y"]) == pose
    assert d["jugador"]["mapa"] == mundo.id
    assert len(d["interiores_combate"][CI._clave(l)]["objetos"]) == 1
    dinero = p.j.dinero
    robot.tecla(pygame.K_RETURN)
    assert p.j.dinero == dinero + 17 and not s.objetos
    d2 = p.a_dict()
    assert not d2["interiores_combate"][CI._clave(l)]["objetos"]
    assert q.salud == 31 and (q.x, q.y) == pose
    CI.cargar(p, d["interiores_combate"])
    assert isinstance(p._combates_interiores[CI._clave(l)], dict)
    CI.cargar(p, None)
    assert not p._combates_interiores


def test_muerte_restaura_calle_antes_hospital_sin_menu_interior_atrapado(robot):
    p, l = preparar(robot)
    ocupante(p, l)
    mundo = p.mundo
    s = abrir(p, l)
    p.cfg["invulnerable"] = False
    with s.contexto():
        p.danar_jugador(10000, None)
    assert s.terminada and p._combate_interior is None and s not in p.app.pila
    assert p.mundo is mundo and not isinstance(p.mundo, CI.Recinto)
    assert p.j.salud == p.j.salud_max and p.j.stats["muertes"] == 1


def test_red_o_sin_permiso_vehiculo_no_entra_y_guardado_dormido_vacio(robot):
    p, l = preparar(robot)
    assert CI.guardar(p) is None
    p.app.enlace = object()
    assert not CI.abrir(p, l) and CI.guardar(p) is None
    p.app.enlace = None
    v = p.crear_vehiculo("bici", l.x, l.y, 0, None)
    p._subir(v, False)
    assert not CI.abrir(p, l) and p.j.veh is v


def test_fuego_del_recinto_hiere_dentro_y_fisiologia_exterior_envejece_solo_una_vez(robot):
    p, l = preparar(robot)
    p.cfg["vida_realista"] = p.cfg["bomberos_acuden"] = True
    dentro = ocupante(p, l, "civil")
    fuera = Persona("civil", l.x + 25, l.y, "Cliente exterior")
    fuera.activo = False  # Control exterior sin trayecto autónomo al trabajo.
    p.personas.append(fuera)
    for q in (dentro, fuera):
        q.hambre = q.sed = q.sueno = q.suciedad = 0
        q.necesidades_npc = {}
        q.salud = 100
    exterior = (fuera.x, fuera.y)
    s = abrir(p, l)
    with s.contexto():
        f = p.vc_incendio(dentro.x, dentro.y, "Incendio dentro")
        assert not N.oculto(p, dentro)
    robot.frames(10)
    assert dentro.salud < 100 and fuera.salud == 100
    assert (fuera.x, fuera.y) == exterior
    assert dentro.hambre > 0 and fuera.hambre == pytest.approx(dentro.hambre)
    assert fuera.sed == pytest.approx(dentro.sed)
    p.truco_alternar("velocidad_mundo")
    p.tru()["velocidad"] = 0
    antes = dentro.hambre, fuera.hambre, f["t"], dentro.salud
    robot.frames(10)
    assert (dentro.hambre, fuera.hambre, f["t"], dentro.salud) == antes


def test_tripulantes_del_vehiculo_en_recinto_envejecen_una_vez_y_cero_pausa(robot):
    p, l = preparar(robot)
    p.cfg["vida_realista"] = True
    v = p.crear_vehiculo("sedan", l.x, l.y, 0, None)
    p._subir(v, False)
    p.truco_alternar("edificios_desde_vehiculo")
    p.truco_alternar("velocidad_mundo")
    p.tru()["velocidad"] = 100
    dentro = ocupante(p, l, "civil")
    repetido = Persona("civil", l.x, l.y, "Pasajero también presente")
    solo_tripulante = Persona("civil", l.x, l.y, "Pasajero del vehículo")
    fuera = Persona("civil", l.x + 25, l.y, "Peatón exterior")
    fuera.activo = False  # Control exterior sin trayecto autónomo al trabajo.
    p.cfg["ritmo_necesidades"] = "realista"
    p.personas.extend((repetido, fuera))
    v.pasajeros = [repetido, solo_tripulante]
    gente = (dentro, repetido, solo_tripulante, fuera)
    for q in gente:
        q.hambre = q.sed = q.sueno = q.suciedad = 0
        q.necesidades_npc = {}
    s = abrir(p, l)
    assert s.gente == [dentro]
    assert solo_tripulante not in p.personas and repetido in p.personas
    exterior = tuple((q.x, q.y) for q in gente)
    robot.frames(10, dt=.05)
    esperado = 10 * .05 / 2 * N.HAMBRE_POR_MINUTO
    for q in gente:
        assert q.hambre == pytest.approx(esperado)
        assert q.sed == pytest.approx(dentro.sed)
        assert q.sueno == pytest.approx(dentro.sueno)
        assert q.suciedad == pytest.approx(dentro.suciedad)
    assert tuple((q.x, q.y) for q in gente) == exterior
    assert p.j.veh is v and v.pasajeros == [repetido, solo_tripulante]
    antes = tuple(tuple(getattr(q, k) for k in N.CAMPOS) for q in gente)
    p.tru()["velocidad"] = 0
    robot.frames(10, dt=.05)
    assert tuple(tuple(getattr(q, k) for k in N.CAMPOS) for q in gente) == antes
    p.tru()["velocidad"] = 100
    robot.frames(10, dt=.05)
    assert all(q.hambre == pytest.approx(esperado * 2) for q in gente)


def test_guardar_fuego_normal_interior_conserva_cadencia_no_la_marca_del_fotograma(robot):
    from juego import vehiculos_calle as VC
    p, l = preparar(robot)
    p.cfg["vida_realista"] = p.cfg["bomberos_acuden"] = True
    q = ocupante(p, l, "banda")
    q.hostil = q.activo = False
    q.estado, q.vel = "quieto", 0
    s = abrir(p, l)
    with s.contexto():
        f = p.vc_incendio(q.x, q.y, "Incendio guardado")
        f["t_propaga"] = 100
    robot.frames(1, dt=.05)
    salud = q.salud
    assert salud == pytest.approx(100 - VC.AJ("restos_dano"))
    ident, lugar = q.necesidades_id, l.id
    guardado = p.a_dict()
    fila = guardado["interiores_combate"][CI._clave(l)]["fuegos"][0]
    assert fila["rn_quema"] == f["rn_quema"] and "_rn_tick_quema" not in fila
    robot.tecla(pygame.K_ESCAPE, pygame.KMOD_SHIFT)
    p.app.empezar_partida(copy.deepcopy(guardado))
    p = robot.p
    assert p.t == 0
    q = next(q for q in p.personas if getattr(q, "necesidades_id", None) == ident)
    q.hostil = q.activo = False
    q.estado, q.vel = "quieto", 0
    assert q.salud == salud
    s = abrir(p, p.lugares[lugar])
    f = s.fuegos[0]
    assert "_rn_tick_quema" not in f
    robot.frames(10, dt=.05)
    assert q.salud == salud
    robot.frames(12, dt=.05)
    assert q.salud == pytest.approx(salud - VC.AJ("restos_dano"))


def _oferta_honrada_ayuntamiento(robot):
    p, _ = preparar(robot)
    p.cfg["permitir_trucos"] = p.cfg["justicia_carcel"] = False
    for ident in ["m01"] + ["h%02d" % n for n in range(1, 8)]:
        if ident not in p.completadas:
            p.completadas.append(ident)
    l = p.lugares["ayuntamiento"]
    mision = next(m for m in p.datos["misiones"] if m["id"] == "h08")
    p.j.x, p.j.y = l.x, l.y
    p.mision_marcada = mision["id"]
    assert p.mision_en_lugar(l.id) is mision and p.lugar_al_alcance() is l
    robot.tecla(pygame.K_RETURN)
    menu = p.app.pila[-1]
    assert isinstance(menu, Menu) and mision["titulo"] in menu.titulo
    assert [o.texto for o in menu.opciones[:2]] == ["Empezar la misión", "Ahora no"]
    assert menu.opciones[2].texto == "Entrar en %s sin empezar ninguna" % l.nombre
    assert menu.opciones[2].ayuda and p.mision is None
    return p, l, mision, menu


def _sin_despachos(p, l, monkeypatch):
    assert p.vs_es_notaria(l)
    assert p.alc_es_despacho(l)
    p.cfg["alcaldia"] = "no"
    monkeypatch.setitem(VS.AJV.l, "lugares_notario", [lid for lid in VS.AJV.lista("lugares_notario") if lid != l.id])
    assert not p.vs_es_notaria(l)
    assert not p.alc_es_despacho(l)


def test_oferta_honrada_rechazada_vuelve_a_partida_sin_abrir_recinto(robot, monkeypatch):
    p, l, mision, menu = _oferta_honrada_ayuntamiento(robot)
    # Aísla el monumento sin notaría, alcaldía, oficina de correos ni servicios
    # cívicos. Sin otra actividad, rechazar no abre el recinto genérico.
    p.cfg["oficios_jugados"] = False
    p.cfg["informante_prensa"] = p.cfg["juicios_orales"] = "no"
    assert not p.sis.oficios.opciones_lugar(l) and not p.sis.civica.es_suyo(l)
    _sin_despachos(p, l, monkeypatch)
    completadas, dinero = list(p.completadas), p.j.dinero
    menu.i = 1
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and p.mision is None
    assert getattr(p, "_combate_interior", None) is None
    assert p.completadas == completadas and p.j.dinero == dinero
    assert p.mision_en_lugar(l.id) is mision
    # La oferta sigue disponible; Escape tampoco obliga a entrar ni a aceptar.
    robot.tecla(pygame.K_RETURN)
    selector = p.app.pila[-1]
    disponibles = p.misiones_en_lugar(l.id)
    assert p.mision_marcada is None and len(disponibles) > 1
    assert isinstance(selector, Menu) and selector.titulo == "Aquí empiezan %d misiones. ¿Cuál quieres hacer?" % len(disponibles)
    texto = "%s. %s" % (mision["titulo"], p.txt(mision.get("resumen", "")))
    indices = [i for i, opcion in enumerate(selector.opciones) if opcion.texto == texto]
    assert len(indices) == 1
    selector.i = indices[0]
    robot.tecla(pygame.K_RETURN)
    assert selector not in p.app.pila and p.mision is None
    assert isinstance(p.app.pila[-1], Menu) and mision["titulo"] in p.app.pila[-1].titulo
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p and p.mision is None


def test_rechazar_oferta_conserva_archivo_y_cartero_sin_iniciar_otra_actividad(robot, monkeypatch):
    p, l, mision, oferta = _oferta_honrada_ayuntamiento(robot)
    _sin_despachos(p, l, monkeypatch)
    p.cfg["informante_prensa"] = "si"
    p.cfg["oficios_jugados"] = True
    antes = list(p.completadas), p.j.dinero, p.pos()
    oferta.i = 1
    robot.tecla(pygame.K_RETURN)
    m = p.app.pila[-1]
    assert isinstance(m, Menu) and m.escapable and m.titulo.startswith(l.nombre)
    assert sum(o.texto.startswith("Buscar pruebas en el archivo") for o in m.opciones) == 1
    assert sum(o.texto.startswith("Trabajar de carter") for o in m.opciones) == 1
    assert p.mision is None and not getattr(p, "_combate_interior", None)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p and p.mision_en_lugar(l.id) is mision
    assert (p.completadas, p.j.dinero, p.pos()) == antes


def test_oferta_honrada_rechazada_conserva_notaria_nativa_sin_mision(robot):
    p, l, mision, oferta = _oferta_honrada_ayuntamiento(robot)
    assert p.vs_es_notaria(l)
    completadas, dinero = list(p.completadas), p.j.dinero
    testamento, mundo, pose = copy.deepcopy(p.vs_testamento()), p.mundo, p.pos()
    oferta.i = 1
    robot.tecla(pygame.K_RETURN)
    notaria = p.app.pila[-1]
    assert isinstance(notaria, Menu) and notaria is not oferta and oferta not in p.app.pila
    assert notaria.titulo.startswith(l.nombre)
    assert sum(bool(getattr(o, "testamento", False)) for o in notaria.opciones) == 1
    assert p.mision is None and getattr(p, "_combate_interior", None) is None
    assert not any(isinstance(pantalla, CI.Escena) for pantalla in p.app.pila)
    assert p.completadas == completadas and p.j.dinero == dinero
    assert p.vs_testamento() == testamento and p.mundo is mundo and p.pos() == pose
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p and p.mision is None
    assert p.mision_en_lugar(l.id) is mision
    # Rechazar conserva la oferta; Escape vuelve sin abrir ningún servicio.
    robot.tecla(pygame.K_RETURN)
    selector = p.app.pila[-1]
    disponibles = p.misiones_en_lugar(l.id)
    assert p.mision_marcada is None and len(disponibles) > 1
    assert isinstance(selector, Menu) and selector.titulo == "Aquí empiezan %d misiones. ¿Cuál quieres hacer?" % len(disponibles)
    texto = "%s. %s" % (mision["titulo"], p.txt(mision.get("resumen", "")))
    indices = [i for i, opcion in enumerate(selector.opciones) if opcion.texto == texto]
    assert len(indices) == 1
    selector.i = indices[0]
    robot.tecla(pygame.K_RETURN)
    assert selector not in p.app.pila and p.mision is None
    assert isinstance(p.app.pila[-1], Menu) and mision["titulo"] in p.app.pila[-1].titulo
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p and p.mision is None
    assert getattr(p, "_combate_interior", None) is None
    assert p.completadas == completadas and p.j.dinero == dinero
    assert p.vs_testamento() == testamento


def test_oferta_honrada_entrada_explicita_abre_menu_y_persona_real_sin_mision(robot):
    p, l, mision, oferta = _oferta_honrada_ayuntamiento(robot)
    q = ocupante(p, l, "civil")
    completadas, mundo, pose = list(p.completadas), p.mundo, p.pos()
    oferta.i = 2
    robot.tecla(pygame.K_RETURN)
    menu = p.app.pila[-1]
    assert isinstance(menu, Menu) and menu is not oferta and oferta not in p.app.pila
    assert menu.titulo.startswith(l.nombre) and p.mision is None
    menu.i = next(i for i, o in enumerate(menu.opciones) if o.texto == "Combatir dentro del edificio")
    robot.tecla(pygame.K_RETURN)
    escena = p.app.pila[-1]
    assert isinstance(escena, CI.Escena) and escena.l is l and escena.gente == [q]
    assert p.mision is None and p.completadas == completadas
    robot.tecla(pygame.K_ESCAPE, pygame.KMOD_SHIFT)
    assert p.app.pila[-1] is menu and p.mundo is mundo and p.pos() == pose
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p and p.mision is None
    assert p.mision_en_lugar(l.id) is mision and p.personas == [q]


def test_oferta_honrada_entrada_explicita_revalida_cierre_real_del_lugar(robot, monkeypatch):
    p, l, mision, oferta = _oferta_honrada_ayuntamiento(robot)
    assert p.lugar_abierto(l)
    # El requisito cambia mientras la confirmación está abierta: se conserva
    # el control nativo de admisión, no se llama directamente a CI.abrir.
    monkeypatch.setitem(l.d, "requiere", "h09")
    assert "h09" not in p.completadas and not p.lugar_abierto(l)
    marca = len(p.app.voz.registro)
    oferta.i = 2
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and p.mision is None
    assert getattr(p, "_combate_interior", None) is None
    assert "Está cerrado: aquí todavía no te conocen." in " | ".join(p.app.voz.registro[marca:])
    assert p.mision_en_lugar(l.id) is mision


def _entrada_movil(robot, p):
    menus_juego.movil(p)
    m = p.app.pila[-1]
    assert isinstance(m, Menu)
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto == "Entrar en un edificio cercano")
    robot.tecla(pygame.K_F1)
    assert "horarios" in robot.dicho() and "No inicia misiones" in robot.dicho()
    robot.tecla(pygame.K_RETURN)


@pytest.mark.parametrize("ident,opcion", [("estadio", "vida_estadio"), ("biblioteca", "vida_biblioteca"),
                                        ("sl_universidad", "vida_universidad"), ("iglesia", "vida_iglesias")])
def test_actividad_apagada_conserva_descripcion_y_movil_permite_entrada_explicita(robot, ident, opcion):
    p, _ = preparar(robot)
    p.cfg[opcion] = False
    # Dani puede visitar a su hermano aunque no haya clases. Aquí no hay visita.
    if ident == "sl_universidad":
        p.cfg["familia_prota"] = False
    l = p.lugares[ident]
    if l.mapa != p.mundo.id:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.teletransportar(l.x, l.y)
    p.reloj = 11 * 60
    menus_juego.lugar(p, l)
    puerta = p.app.pila[-1]
    assert isinstance(puerta, Menu) and puerta.titulo.startswith(l.nombre)
    assert any(o.texto == "Combatir dentro del edificio" for o in puerta.opciones)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p and not p.mision
    _entrada_movil(robot, p)
    m = p.app.pila[-1]
    assert isinstance(m, Menu) and any(o.texto == "Combatir dentro del edificio" for o in m.opciones)
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto == "Combatir dentro del edificio")
    robot.tecla(pygame.K_RETURN)
    assert isinstance(p.app.pila[-1], CI.Escena) and p.app.pila[-1].l is l
    assert not p.mision


def test_universidad_apagada_conserva_visita_a_nico_y_permite_salir(robot):
    p, _ = preparar(robot)
    p.cfg["vida_universidad"] = False
    p.cfg["familia_prota"] = True
    l = p.lugares["sl_universidad"]
    p.cambiar_mapa(l.mapa, l.x, l.y)
    p.teletransportar(l.x, l.y)
    p.reloj = 11 * 60
    menus_juego.lugar(p, l)
    m = p.app.pila[-1]
    assert isinstance(m, Menu) and m.escapable and m.titulo.startswith(l.nombre)
    assert sum(o.texto.startswith("Visitar a Nico") for o in m.opciones) == 1
    assert p.mision is None and not getattr(p, "_combate_interior", None)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p and not p.mision


def test_entrada_explicita_respeta_iglesia_cerrada_y_congregacion_precintada(robot):
    from juego import iglesias as I
    p, _ = preparar(robot)
    p.cfg["vida_iglesias"] = True
    l = p.lugares["iglesia"]
    p.teletransportar(l.x, l.y)
    ig = I.templo(l)
    p.reloj = (ig["cierra"] % 24) * 60
    assert not p.igl_abierta(ig)
    _entrada_movil(robot, p)
    assert p.app.pila[-1] is p and "cerrada" in robot.dicho().lower()
    assert not getattr(p, "_combate_interior", None)
    cg = I.CONGREGACIONES[0]
    l = p.lugares[cg["lugar"]]
    if l.mapa != p.mundo.id:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.teletransportar(l.x, l.y)
    p.cfg["consecuencias"], p.cfg["impuestos_facturas"] = "normal", True
    p.reloj = 11 * 60
    # Sin dinero negro se puede recorrer el edificio, pero el precinto sigue mandando.
    menus_juego.lugar(p, l)
    assert any(o.texto == "Combatir dentro del edificio" for o in p.app.pila[-1].opciones)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p
    p.igl()["cerradas"][cg["id"]] = p.dia + 2
    _entrada_movil(robot, p)
    assert p.app.pila[-1] is p and "precintado" in robot.dicho().lower()
    # La puerta precintada ofrece forzar la entrada, pero no da acceso por sí sola.
    assert CI.abrir(p, l) and not getattr(p, "_combate_interior", None)
    menu = p.app.pila[-1]
    assert isinstance(menu, Menu) and "precintado" in menu.titulo.lower()
    assert [o.texto for o in menu.opciones] == ["Forzar la cerradura", "Cancelar"]
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p and not getattr(p, "_combate_interior", None)


def test_entrada_movil_revalida_distancia_red_y_conserva_vehiculo(robot):
    from pruebas.test_182_trucos import _poner
    p, _ = preparar(robot)
    l = p.lugares["fabrica"]
    p.teletransportar(l.x, l.y)
    menus_juego.movil(p)
    m = p.app.pila[-1]
    accion = next(o.accion for o in m.opciones if o.texto == "Entrar en un edificio cercano")
    p.j.x, p.j.y = -10000, -10000
    assert accion() is False and p.app.pila[-1] is m and not getattr(p, "_combate_interior", None)
    p.app.cerrar(m)
    p.teletransportar(l.x, l.y)
    v = p.crear_vehiculo("utilitario", l.x, l.y, 0, None)
    p._subir(v, False)
    assert CI.entrada_cercana(p) is False and p.j.veh is v
    _poner(p, "edificios_desde_vehiculo")
    pos = p.pos()
    _entrada_movil(robot, p)
    assert isinstance(p.app.pila[-1], Menu) and p.j.veh is v and p.pos() == pos
    p.en_servidor = True
    assert CI.opciones_movil(p) == [] and CI.entrada_cercana(p) is False


def test_proyectil_especial_npc_guardado_en_recinto_retiene_autor_y_causa_del_jefe(robot):
    import json
    from juego import equipo_especial as E, sucesion_laboral as S
    from pruebas.test_sucesion_laboral import _empleado
    p, l, jefe = _empleado(robot)
    p.cfg["vida_realista"] = p.cfg["invulnerable"] = True
    autor = ocupante(p, l, "banda")
    autor.activo, autor.hostil, autor.arma = True, False, "especial_gas_doloroso"
    jefe_id = jefe._sucesion_jefe
    s = abrir(p, l)
    with s.contexto():
        assert E.turno_npc(p, autor, .05, jefe)
        assert len(p.explosiones) == 1 and p.explosiones[0]["autor"] is autor
        assert p.explosiones[0]["jugador"] is False
        token = p.explosiones[0]["autor_id"]
        assert token == E.fuente_id(autor)
    autor.arma = None  # el lanzamiento ya existe; no se inicia otro durante la prueba
    d = json.loads(json.dumps(p.a_dict()))
    f = d["interiores_combate"][CI._clave(l)]["explosiones"][0]
    assert f["jugador"] is False and f["defensa_uso"] is False and f["autor_id"] == token
    assert "autor" not in f
    p.app.cerrar(s)
    p.app.empezar_partida(d)
    p = robot.p
    jefe = next(q for q in p.personas if getattr(q, "_sucesion_jefe", None) == jefe_id)
    fuente = E.resolver_fuente(p, token)
    assert fuente is not None and fuente is not autor
    s = abrir(p, p.lugares[l.id])
    with s.contexto():
        puntos, bajas = p.j.puntos_busqueda, p.j.stats.get("enemigos", 0)
        p.actualizar_combate(1)
        assert not p.explosiones
        nube = E._nubes(p)[0]
        assert nube["jugador"] is False and nube["autor"] is fuente
        E.paso(p, 10)
        assert jefe.muerto and jefe._causa_baja_jugador is False
        assert p.j.puntos_busqueda == puntos and p.j.stats.get("enemigos", 0) == bajas
    registro = S.estados(p)[l.id]
    assert registro["causa_jugador"] is False
    assert S.opciones_lugar(p, p.lugares[l.id])[0].texto.startswith("Heredar")


def test_cadaver_real_sigue_en_recinto_al_salir_y_reentrar_sin_duplicarlo(robot):
    from juego import recoleccion_cuerpos as R
    p, l = preparar(robot)
    q = ocupante(p, l, "banda")
    q.hostil = q.activo = False
    s = abrir(p, l)
    s.posiciones[q] = (s.xy[0] + 1, s.xy[1])
    with s.contexto():
        p.herir_por_otro(q, q.salud, None)
        assert q.muerto and R.valido(p, q)
    p.app.cerrar(s)
    assert q in p.personas and N.oculto(p, q)
    s = abrir(p, l)
    assert s.gente.count(q) == 1
    with s.contexto():
        assert R.valido(p, q) and R.recoger(p, q)
    p.app.cerrar(s)
    s = abrir(p, l)
    with s.contexto():
        assert R.tomado(p, q) and not R.recoger(p, q)
    assert p.j.objetos[R.ORGANOS] == p.j.objetos[R.CARNE] == 1


def test_cargar_partida_antigua_en_instancia_viva_limpia_equipo_npc_y_nubes(robot):
    from juego import equipo_especial as E
    p, l = preparar(robot)
    q = ocupante(p, l, "banda")
    q.hostil = q.activo = False
    viejo = copy.deepcopy(p.a_dict())
    viejo.pop("necesidades_npc", None)
    viejo.pop("equipo_nubes", None)
    E.estado(q)["dormido"] = 8
    E.estado(q)["id_fuente"] = "solo-de-la-partida-actual"
    p._estallar({"arma": "especial_humo", "x": l.x, "y": l.y, "z": 0, "radio": 8, "dano": 0})
    assert E.incapacitado(p, q) and E.guardar(p)
    p.cargar_dict(viejo)
    assert q in p.personas and not q.muerto and not E.incapacitado(p, q)
    assert not getattr(q, "equipo_especial", None) and not E.guardar(p)
    cuerpo = N.guardar_persona(q)
    E.estado(q)["dormido"] = 6
    q.cuerpo_recolectado = True
    N.cargar_persona(q, cuerpo)
    assert not getattr(q, "equipo_especial", None) and not getattr(q, "cuerpo_recolectado", False)
