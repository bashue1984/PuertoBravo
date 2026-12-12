"""Relevos reales, mortalidad independiente y recibos persistentes del doble."""
import copy
import json

import pytest
import pygame

from juego import causas_combate, ciclo_vida as C, doble_jugador as D
from juego.menus import Menu
from juego import doble_recompensa as R, guardado_mundo as G, herencia_personaje as H
from juego import encuentros as E
from juego import menus_juego as MJ, necesidades_npc as N, realismo_npc as RN
from juego import vida, vida_protagonista as VP
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_183_mente_vida import _hijo_adulto
from pruebas.test_herencia_personaje import perfil


def preparar(robot):
    p = _partida(robot, varios_protagonistas=True, muerte_permanente=False)
    p.mision = p.trabajo = None
    p.app.pila[:] = [p]
    _poner(p, D.TRUCO)
    return p


def cambiar(robot, p, personaje="alex", genero="m"):
    o, texto = p.vp_crear(personaje, genero)
    assert o, texto
    o["jugador"]["hab"]["punteria"] = 2345.
    assert p.vp_cambiar_a(o)[0]
    q = robot.p
    q.app.pila[:] = [q]
    return q, q.sis.doble_jugador.actor


def registro(p):
    return p.j.comunidad.doble["actual"]


def matar(p, q):
    RN.herir(p, q, q.salud + 1000, responsable=False)
    assert q.muerto


def test_activar_crear_protagonista_y_cargar_sin_relevo_no_crea_doble(robot):
    p = preparar(robot)
    assert p.sis.doble_jugador.actor is None and p.j.comunidad.doble == {}
    o, _ = p.vp_crear("alex", "m")
    assert o and p.sis.doble_jugador.actor is None
    robot.frames(2)
    assert p.j.comunidad.doble == {}
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    robot.frames(2)
    assert robot.p.sis.doble_jugador.actor is None
    assert robot.p.j.comunidad.doble == {}


@pytest.mark.parametrize("propio", [False, True])
def test_cambio_nativo_crea_el_nuevo_personaje_en_su_posicion_con_cuerpo_propio(robot, propio):
    p = preparar(robot)
    personaje = vida.personaje_propio("Luz", "Futura", "m",
        {"conduccion": 2, "punteria": 3, "resistencia": 2, "pesca": 1}, "fortaleza", "sam") if propio else "alex"
    q, doble = cambiar(robot, p, personaje, None if propio else "m")
    r = registro(q)
    assert doble in q.personas and r["estado"] == "vivo"
    assert (doble.x, doble.y, doble.alt) == D.A.posicion(q)
    assert doble.nombre == (q.j.nombre + " " + q.j.apellido).strip()
    assert (doble.genero, doble.voz, doble.personaje) == (q.j.genero, q.j.voz, q.j.personaje)
    assert r["dueno"] == C.cuerpo(q)["id"] != C.cuerpo(q, doble)["id"]
    assert C.cuerpo(q, doble)["id"] == r["id"]
    assert C.cuerpo(q, doble) is not C.cuerpo(q)
    assert r["premio"] == R.capturar(q)
    assert doble.arma is None and not hasattr(doble, "trucos") and not hasattr(doble, "inventario")
    assert not hasattr(doble, "dinero") and doble.hambre == doble.sed == 0
    assert "Un doble mortal" in robot.dicho()


def test_muerte_nativa_paga_snapshot_una_vez_y_no_presta_inmortalidad(robot):
    p, doble = cambiar(robot, preparar(robot))
    _poner(p, "inmortal", "invencible", "progreso_protegido")
    r = registro(p)
    capturado = copy.deepcopy(r["premio"])
    p.j.salud = p.j.salud_max = 400
    p.j.hab["punteria"] = 7000
    antes = p.j.salud, p.j.salud_max, p.j.hab["punteria"]
    matar(p, doble)
    assert C.cuerpo(p, doble)["muerto"] and not C.cuerpo(p)["muerto"]
    assert p.j.salud == antes[0] + capturado["atributos"]["salud"]
    assert p.j.salud_max == antes[1] + capturado["atributos"]["salud_max"]
    assert p.j.hab["punteria"] == antes[2] + capturado["hab"]["punteria"]
    assert r["estado"] == "cobrado" and r["recibo"]["doble"] == r["id"]
    premio = copy.deepcopy(r["recibo"])
    total = p.j.salud, p.j.salud_max, p.j.hab["punteria"]
    causas_combate.baja(p, doble, False)
    p.sis.doble_jugador.baja(doble)
    assert (p.j.salud, p.j.salud_max, p.j.hab["punteria"]) == total and r["recibo"] == premio
    datos = copy.deepcopy(p.a_dict())
    json.dumps(datos, allow_nan=False)
    p.app.empezar_partida(datos)
    robot.frames(2)
    nuevo = robot.p
    assert nuevo.sis.doble_jugador.actor is None and registro(nuevo)["recibo"] == premio
    assert nuevo.j.hab["punteria"] == total[2]


def test_guardado_real_con_doble_herido_restaura_una_sola_instancia(robot):
    p, doble = cambiar(robot, preparar(robot))
    RN.herir(p, doble, 7, responsable=False)
    doble.x += 3
    assert MJ.escribir_ranura(p, "8")
    r = copy.deepcopy(registro(p))
    assert r["fisico"]["salud"] == doble.salud
    p.app.empezar_partida(MJ.leer_ranura("8"))
    robot.frames(2)
    nuevo, sistema = robot.p, robot.p.sis.doble_jugador
    restaurado = sistema.actor
    assert restaurado is not doble and restaurado._doble_id == doble._doble_id
    assert restaurado.salud == doble.salud and restaurado.x == doble.x
    for _ in range(3):
        sistema.restaurar()
        sistema.actualizar(0)
    assert sum(getattr(q, "_doble_id", None) == r["id"] for q in nuevo.personas) == 1
    assert registro(nuevo)["estado"] == "vivo" and "recibo" not in registro(nuevo)


def test_otro_relevo_retira_sin_matar_ni_pagar_y_no_restaura_la_copia_inactiva(robot):
    p, primero = cambiar(robot, preparar(robot))
    registro_primero = copy.deepcopy(registro(p))
    o = p.vp_otros[0]
    assert p.vp_cambiar_a(o)[0]
    nuevo, segundo = robot.p, robot.p.sis.doble_jugador.actor
    assert segundo is not None and segundo._doble_id != primero._doble_id and not primero.muerto
    assert primero not in nuevo.personas and "recibo" not in registro(nuevo)
    antes = R.capturar(nuevo)
    primero.muerto = True
    nuevo.sis.doble_jugador.baja(primero)
    assert R.capturar(nuevo) == antes and registro(nuevo)["estado"] == "vivo"
    o = nuevo.vp_otros[0]
    assert nuevo.vp_cambiar_a(o)[0]
    tercero = robot.p.sis.doble_jugador.actor
    assert tercero._doble_id not in (primero._doble_id, segundo._doble_id)
    assert registro(robot.p)["id"] != registro_primero["id"]


@pytest.mark.parametrize("motivo", ["apagado", "permiso", "servidor", "anfitrion", "muerto", "otro_cuerpo"])
def test_muerte_sin_destinatario_autorizado_no_paga_despues(robot, monkeypatch, motivo):
    p, doble = cambiar(robot, preparar(robot))
    if motivo == "apagado":
        p.truco_alternar(D.TRUCO)
    elif motivo == "permiso":
        p.cfg["permitir_trucos"] = False
    elif motivo == "servidor":
        p.en_servidor = True
    elif motivo == "anfitrion":
        monkeypatch.setattr(p, "es_anfitrion", lambda: True)
    elif motivo == "muerto":
        p.j.salud = 0
        C.cuerpo(p)["muerto"] = True
    else:
        p.j.ciclo_vida["jugador"] = C.nuevo_cuerpo(p, 40)
    antes = R.capturar(p)
    doble.muerto = True
    causas_combate.baja(p, doble, False)
    assert R.capturar(p) == antes and "recibo" not in registro(p)
    # Ni rehabilitar permisos ni volver a cargar convierten una retirada en muerte.
    if motivo in ("apagado", "permiso", "servidor", "anfitrion"):
        p.cfg["permitir_trucos"] = True
        p.en_servidor = False
        monkeypatch.setattr(p, "es_anfitrion", lambda: False)
        if not p.truco(D.TRUCO):
            _poner(p, D.TRUCO)
        causas_combate.baja(p, doble, False)
        p.sis.doble_jugador.baja(doble)
        assert R.capturar(p) == antes and "recibo" not in registro(p)


def test_despawn_cadaver_sin_evento_y_desactivar_no_pagan(robot):
    p, doble = cambiar(robot, preparar(robot))
    antes = R.capturar(p)
    p.truco_alternar(D.TRUCO)
    assert not doble.muerto and doble not in p.personas
    assert registro(p)["estado"] == "retirado" and R.capturar(p) == antes
    _poner(p, D.TRUCO)
    assert p.sis.doble_jugador.actor is None
    o = p.vp_otros[0]
    assert p.vp_cambiar_a(o)[0]
    p, doble = robot.p, robot.p.sis.doble_jugador.actor
    antes = R.capturar(p)
    doble.muerto = True
    p.a_dict()
    p.sis.doble_jugador.baja(doble)
    assert registro(p)["estado"] == "sin_premio" and R.capturar(p) == antes


def test_cambio_de_mapa_conserva_doble_y_no_entra_en_cache_nativa(robot):
    p, doble = cambiar(robot, preparar(robot))
    origen = p.mundo.id
    otro = next(k for k, m in p.mapas.items() if k != origen and m.tipo == "ciudad" and p.mapa_jugable(k)
                and not p.sis.mundo_abierto.cerrada(k))
    destino = p.mapas[otro].punto_libre(50, 50)
    r = copy.deepcopy(registro(p))
    p.cambiar_mapa(otro, *destino)
    assert p.mundo.id == otro and p.sis.doble_jugador.actor is None
    assert registro(p)["estado"] == "vivo"
    assert all(f.get("tag") != D.TAG for filas in getattr(p, "_necesidades_npc", {}).get("mapas", {}).values() for f in filas)
    p.cambiar_mapa(origen, r["fisico"]["x"], r["fisico"]["y"])
    restaurado = p.sis.doble_jugador.actor
    assert restaurado is not None and restaurado._doble_id == r["id"] and not doble.muerto
    assert sum(getattr(q, "_doble_id", None) == r["id"] for q in p.personas) == 1


def test_testamento_nativo_crea_solo_el_doble_del_sucesor(robot):
    p = preparar(robot)
    p.cfg["muerte_permanente"], p.cfg["muerte_permanente_relevo"] = True, "heredero"
    h = _hijo_adulto(p, "Heredera", "m")
    edad = p.fam_anios(h)
    viejo = C.cuerpo(p)["id"]
    p.j.salud = 0
    p.morir()
    assert robot.p is p and C.cuerpo(p)["id"] != viejo
    doble = p.sis.doble_jugador.actor
    assert doble is not None and doble.nombre.startswith("Heredera") and not doble.muerto
    assert C.edad(p) == edad and C.edad(p, doble) == edad
    assert registro(p)["dueno"] == C.cuerpo(p)["id"]


def test_hospital_ignora_perfil_ngplus_y_crea_doble_del_nuevo_cuerpo(robot):
    p = preparar(robot)
    p.cfg[H.PREFERENCIAS] = perfil()
    viejo = C.cuerpo(p)["id"]
    nombre = (p.j.nombre + " " + p.j.apellido).strip()
    p.j.salud = 0
    assert H.muerte_natural(p, automatico=True)
    nuevo = robot.p
    assert nuevo is p and C.edad(p) == 18
    doble = nuevo.sis.doble_jugador.actor
    assert doble is not None and C.cuerpo(nuevo)["id"] != viejo
    assert registro(nuevo)["dueno"] == C.cuerpo(nuevo)["id"]
    assert doble.nombre == nombre

def test_hospital_fatal_renueva_cuerpo_y_crea_solo_un_doble(robot):
    p = preparar(robot)
    C.cuerpo(p)["edad_dias"] = 53 * C.ANIO
    ident = C.cuerpo(p)["id"]
    p.cfg["muerte_permanente"] = False
    p.j.salud = 0
    p.morir()
    robot.saltar_dialogos()
    assert robot.p is p and C.cuerpo(p)["id"] != ident and C.edad(p) == 18
    doble = p.sis.doble_jugador.actor
    assert doble is not None and registro(p)["dueno"] == C.cuerpo(p)["id"]
    assert sum(getattr(q, "_doble_id", None) == doble._doble_id for q in p.personas) == 1
    assert not H.muerte_natural(p)
    assert p.sis.doble_jugador.actor is doble

def test_guardado_conserva_los_preparadores_nativos_en_orden(robot, monkeypatch):
    p, doble = cambiar(robot, preparar(robot))
    llamados = []
    modulos = (G.trucos_ferrocarril, G.trucos_policia, G.trucos_conflictos, G.trucos_armas,
               G.riesgos_persistentes, G.sucesion_laboral, G.familia_cuidados, G.guerras_persistentes)
    for modulo in modulos:
        original = modulo.guardar
        def observar(*args, _f=original, _nombre=modulo.__name__, **kwargs):
            llamados.append(_nombre)
            return _f(*args, **kwargs)
        monkeypatch.setattr(modulo, "guardar", observar)
    p.j.dinero, p.j.banco = 1321, 4567
    doble.salud -= 3
    guardado = copy.deepcopy(p.a_dict())
    assert llamados[:8] == [m.__name__ for m in modulos]
    assert guardado["jugador"]["dinero"] == 1321 and guardado["jugador"]["banco"] == 4567
    assert guardado["jugador"]["doble_jugador"]["actual"]["fisico"]["salud"] == doble.salud
    p.app.empezar_partida(guardado)
    robot.frames(2)
    assert (robot.p.j.dinero, robot.p.j.banco) == (1321, 4567)
    assert robot.p.sis.doble_jugador.actor.salud == doble.salud


def test_cambio_rechazado_no_reemplaza_un_doble_vivo(robot):
    p, doble = cambiar(robot, preparar(robot))
    antes = copy.deepcopy(registro(p))
    p.j.estrellas = 2
    assert not p.vp_cambiar_a(p.vp_otros[0])[0]
    assert p.sis.doble_jugador.actor is doble and registro(p) == antes

def test_solo_el_interruptor_del_doble_sigue_al_mundo_y_apagado_prevalece(robot):
    p = preparar(robot)
    _poner(p, "invencible")
    p, doble = cambiar(robot, p)
    assert p.truco(D.TRUCO) and not p.truco("invencible")
    p.truco_alternar(D.TRUCO)
    assert not doble.muerto and p.sis.doble_jugador.actor is None
    assert p.vp_cambiar_a(p.vp_otros[0])[0]
    p = robot.p
    assert not p.truco(D.TRUCO) and p.truco("invencible")
    assert p.sis.doble_jugador.actor is None and p.j.comunidad.doble == {}


def test_vehiculo_guardado_relevo_y_doble_comparten_posicion_nativa(robot):
    p, primero = cambiar(robot, preparar(robot))
    v = p.crear_vehiculo("sedan", *p.pos(), 0, "aparcado")
    p._subir(v, False, callar=True)
    v.vel = 0
    assert p.vp_cambiar_a(p.vp_otros[0])[0]
    p = robot.p
    assert p.vp_cambiar_a(p.vp_otros[0])[0]
    p = robot.p
    assert p.j.veh is not None and p.j.veh.modelo["id"] == "sedan"
    doble = p.sis.doble_jugador.actor
    assert doble is not None and D.A.posicion(p, doble) == D.A.posicion(p)
    assert all(doble not in getattr(v, "pasajeros", []) for v in p.vehiculos)
    assert not primero.muerto


def test_cambio_desde_menu_interior_usa_destino_final_y_no_reabre_escena(robot):
    from juego import combate_interiores as CI
    p = preparar(robot)
    l = p.lug("bar_gaviota")
    assert CI.abrir(p, l)
    escena = p._combate_interior
    assert escena is not None
    nuevo, doble = cambiar(robot, p)
    assert getattr(nuevo, "_combate_interior", None) is None
    assert registro(nuevo)["mapa"] == nuevo.mundo.id
    assert (doble.x, doble.y, doble.alt) == D.A.posicion(nuevo)
    assert escena not in nuevo.app.pila


def test_mapa_historico_no_cambia_identidad_del_doble_al_guardar_o_viajar(robot):
    p, doble = cambiar(robot, preparar(robot))
    # Un relevo usa el mapa propio del protagonista, incluida su época guardada.
    historicos = [m for m in p.mapas.values() if getattr(m, "epoca", None) == 1929]
    assert historicos
    m = historicos[0]
    x, y = m.punto_libre(50, 50)
    p.cambiar_mapa(m.id, x, y)
    assert p.mundo.id == m.id
    assert p.vp_cambiar_a(p.vp_otros[0])[0]
    p = robot.p
    assert p.vp_cambiar_a(p.vp_otros[0])[0]
    p = robot.p
    actual = p.sis.doble_jugador.actor
    assert p.mundo.id == m.id and actual is not None
    assert registro(p)["mapa"] == m.id and D.A.posicion(p, actual) == D.A.posicion(p)
    ident = actual._doble_id
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    robot.frames(2)
    assert robot.p.mundo.id == m.id
    assert robot.p.sis.doble_jugador.actor._doble_id == ident

def test_q_nativa_selecciona_al_doble_y_el_ataque_normal_lo_hiere(robot):
    p, doble = cambiar(robot, preparar(robot))
    p.cfg["caos_peatones"] = True
    p.j.arma = "punos"
    p.j.t_ataque = 0
    doble.salud = 500
    assert p.fijar(any_=True, callar=True) is doble
    p.atacar()
    assert 0 < doble.salud < 500 and not doble.muerto
    assert registro(p)["estado"] == "vivo" and "recibo" not in registro(p)


def test_un_npc_ajeno_muerto_no_paga_el_premio_del_doble(robot):
    p, doble = cambiar(robot, preparar(robot))
    civil = Persona("civil", *p.pos(), "Vecino")
    p.personas.append(civil)
    antes = R.capturar(p)
    matar(p, civil)
    assert R.capturar(p) == antes
    assert registro(p)["estado"] == "vivo" and p.sis.doble_jugador.actor is doble


def test_cuerpo_viejo_y_mismo_nombre_no_autorizan_un_evento_ajeno(robot):
    p, doble = cambiar(robot, preparar(robot))
    datos = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(datos)
    robot.frames(2)
    actual = robot.p
    antes = R.capturar(actual)
    doble.muerto = True
    p.sis.doble_jugador.baja(doble)
    actual.sis.doble_jugador.baja(doble)
    assert R.capturar(actual) == antes and registro(actual)["estado"] == "vivo"
    assert actual.sis.doble_jugador.actor is not doble

@pytest.mark.parametrize("propio", [False, True])
def test_j_conversacion_nativa_con_ficha_completa_y_memoria_guardada(robot, propio):
    p = preparar(robot)
    personaje = vida.personaje_propio("Luz", "Futura", "m",
        {"conduccion": 2, "punteria": 3, "resistencia": 2, "pesca": 1}, "fortaleza", "sam") if propio else "alex"
    p, doble = cambiar(robot, p, personaje, None if propio else "m")
    identidad = (p.j.nombre, p.j.apellido, p.j.genero, int(C.edad(p)))
    premio = copy.deepcopy(registro(p)["premio"])
    p.j.arma = "punos"
    p.objetivo = doble
    robot.tecla(pygame.K_j)
    menu = p.app.pila[-1]
    assert isinstance(menu, Menu) and menu.titulo == "Hablas con " + p.j.nombre
    assert all(k in doble.ficha for k in ("confianza", "oficio", "caracter", "disponible", "frases", "presentado"))
    assert (doble.ficha["nombre"], doble.ficha["apellido"], doble.ficha["genero"], doble.ficha["edad"]) == identidad
    menu.i = next(i for i, op in enumerate(menu.opciones) if op.texto == "Saludar")
    robot.tecla(pygame.K_RETURN)
    assert doble.ficha["frases"] > 0
    memoria = copy.deepcopy(doble.ficha)
    p.app.cerrar(menu)
    datos = copy.deepcopy(p.a_dict())
    assert registro(p)["ficha"] == memoria
    p.app.empezar_partida(datos)
    robot.frames(2)
    nuevo, doble = robot.p, robot.p.sis.doble_jugador.actor
    assert doble.ficha == memoria and registro(nuevo)["premio"] == premio
    assert (doble.ficha["nombre"], doble.ficha["apellido"], doble.ficha["genero"], doble.ficha["edad"]) == identidad
    nuevo.objetivo = doble
    robot.tecla(pygame.K_j)
    assert isinstance(nuevo.app.pila[-1], Menu)
    assert nuevo.app.pila[-1].titulo == "Hablas con " + nuevo.j.nombre

def amigo_doble(p, doble):
    doble.ficha["confianza"] = 40
    p.responder(doble, "amistad")
    c = next(c for c in p.j.conocidos if c.get("doble_id") == doble._doble_id)
    return c


def test_amistad_del_doble_usa_uuid_sin_confundir_contacto_homonimo(robot, monkeypatch):
    p, doble = cambiar(robot, preparar(robot))
    normal = {"nombre": doble.ficha["nombre"], "oficio": doble.ficha["oficio"], "genero": doble.genero,
              "edad": doble.ficha["edad"], "caracter": doble.ficha["caracter"], "mapa": p.mundo.id, "dia": p.dia, "ultimo": p.dia - 1}
    p.j.conocidos.append(normal)
    c = amigo_doble(p, doble)
    assert c is not normal and "doble_id" not in normal
    p.responder(doble, "amistad")
    assert sum(x.get("doble_id") == doble._doble_id for x in p.j.conocidos) == 1
    llamadas = []
    original = p.vs_descubrir
    def observar(clave, *args, **kw):
        llamadas.append(clave)
        return original(clave, *args, **kw)
    monkeypatch.setattr(p, "vs_descubrir", observar)
    c["ultimo"] = p.dia - 1
    actores = list(p.personas)
    assert "no responde" not in p.llamar_conocido(c)
    assert llamadas[-1] == "doble:" + doble._doble_id and p.personas == actores
    matar(p, doble)
    assert "no responde" in p.llamar_conocido(c)
    assert "no responde" not in p.llamar_conocido(normal)
    assert llamadas[-1] == "c:" + normal["nombre"] + "|" + normal["oficio"]


@pytest.mark.parametrize("fin", ["muerte", "desactivar", "relevo"])
def test_contacto_y_cita_del_doble_no_recompensan_despues_de_su_final(robot, fin):
    p, doble = cambiar(robot, preparar(robot))
    c = amigo_doble(p, doble)
    c["ultimo"] = p.dia - 1
    E.menu_quedar_conocido(p, c)
    menu = p.app.pila[-1]
    assert isinstance(menu, Menu)
    antigua = menu.opciones[0].accion
    l = next(l for l in p.lugares.values() if l.mapa == p.mundo.id and l.tipo == "bar")
    E.quedar(p, "c:doble:" + c["doble_id"], c["nombre"], l, E.ahora(p) + 10, doble_id=c["doble_id"])
    pendiente = copy.deepcopy(E.quedadas(p)[-1])
    assert pendiente["doble_id"] == c["doble_id"]
    if fin == "muerte":
        matar(p, doble)
    elif fin == "desactivar":
        p.truco_alternar(D.TRUCO)
    else:
        h = _hijo_adulto(p, "Continuación", "h")
        p.vs_relevar("h:" + str(h["id"]), {}, p.j.nombre)
    antes = p.dia, p.reloj, p.j.dinero, p.j.animo, copy.deepcopy(p.mv()), c["ultimo"]
    cita_antes = copy.deepcopy(E.quedadas(p))
    antigua()
    assert E.quedadas(p) == cita_antes
    assert "no responde" in p.llamar_conocido(c)
    E._con_conocido(p, pendiente, l)
    E.quedar(p, pendiente["con"], c["nombre"], l, E.ahora(p) + 10, doble_id=c["doble_id"])
    assert (p.dia, p.reloj, p.j.dinero, p.j.animo, p.mv(), c["ultimo"]) == antes
    p._t_quedadas = 0
    E.actualizar(p, 1)
    assert all(q.get("doble_id") != c["doble_id"] for q in E.quedadas(p))
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    robot.frames(2)
    nuevo = robot.p
    antes = nuevo.dia, nuevo.reloj, nuevo.j.animo, copy.deepcopy(nuevo.mv())
    assert "no responde" in nuevo.llamar_conocido(c)
    E._con_conocido(nuevo, pendiente, l)
    assert (nuevo.dia, nuevo.reloj, nuevo.j.animo, nuevo.mv()) == antes


def test_cita_viva_del_doble_conserva_beneficios_nativos_sin_otro_actor(robot):
    p, doble = cambiar(robot, preparar(robot))
    c = amigo_doble(p, doble)
    E.menu_quedar_conocido(p, c)
    menu = p.app.pila[-1]
    assert isinstance(menu, Menu)
    robot.tecla(pygame.K_RETURN)
    q = E.quedadas(p)[-1]
    assert q["doble_id"] == c["doble_id"]
    p.j.dinero = 10000
    p.j.animo = 20
    antes = p.dia * 1440 + p.reloj
    identificador = doble._doble_id
    E._con_conocido(p, q, p.lug(q["lugar"]))
    assert p.dia * 1440 + p.reloj == pytest.approx(antes + 60)
    assert c["amistad"] == E.AJ.entero("conocido_amistad") and c["ultimo"] == p.dia
    assert p.j.animo > 20 and p.j.dinero == 10000 - E.AJ.entero("conocido_precio")
    assert sum(getattr(x, "_doble_id", None) == identificador for x in p.personas) == 1
