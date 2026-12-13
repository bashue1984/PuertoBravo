"""Raciones finitas, impactos físicos y consecuencias ficticias con la vida nativa."""
import copy
import json

import pygame
import pytest

from juego import comida_peligrosa as CP, comida_lotes as CL, menus_cocina as MC
from juego import necesidades_npc as N, equipo_especial as E, ciclo_vida as C
from juego import carga_epocas as CE, seleccion_robo as SR
from juego.entidades import Persona, Vehiculo
from pruebas.test_182_trucos import _partida, _poner, _elegir
from pruebas.test_historica import pasado, ir
from pruebas.test_171_calle import _al_descubierto


def base(robot, monkeypatch, **opciones):
    p = _partida(robot, vida_realista=True, horarios="nada", comida_peligrosa=True, **opciones)
    p.app.pila[:] = [p]
    p.j.dinero = 1000
    p.j.t_ataque = 0
    p.dia = 20
    C.cuerpo(p)
    _al_descubierto(p)
    monkeypatch.setattr(CP.random, "random", lambda: 0.)
    return p


def persona(p, x=None, tipo="enemigo"):
    q = Persona(tipo, p.j.x + 3 if x is None else x, p.j.y, "Objetivo de la ración")
    q.salud, q.salud_entera, q.arma = 100., 100., None
    q.hostil, q.agresor, q.estado = True, True, "quieto"
    p.personas.append(q)
    p.objetivo = q
    SR.anotar(p, q, "Q")
    return q


def lote(p, n=2, cad=None):
    l = {"id": "sandwich", "n": n, "cad": p.dia + 2 if cad is None else cad}
    p.j.encima.append(l)
    return l


def impactar(p, q, l):
    p.objetivo, p.j.t_ataque = q, 0
    SR.anotar(p, q, "Q")
    assert p.sis.comida_peligrosa.lanzar(l)
    salud = q.salud
    assert not CP._estado(q).get("comida") and not CP._estado(q).get("efectos")
    p.eventos.emitir("jugador", dt=2.)
    assert q.salud == salud


@pytest.mark.parametrize("cad", [19, 22])
def test_alteracion_separa_una_racion_y_no_refresca_caducidad(robot, monkeypatch, cad):
    p = base(robot, monkeypatch)
    l = lote(p, 3, cad)
    assert p.sis.comida_peligrosa.alterar(l)
    marcado = next(x for x in p.j.encima if CL.envenenado(x))
    assert l["n"] == 2 and marcado["n"] == 1 and marcado["cad"] == cad
    assert p.j.dinero == 1000 - CP.AJ.entero("precio_alterar")
    p._meter(p.j.encima, dict(l, n=1))
    assert l["n"] == 3 and marcado["n"] == 1 and len(p.j.encima) == 2
    copia = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(copia)
    q = p.app.partida
    assert q.j.encima == [l, marcado] and q.j.dinero == p.j.dinero
    assert ", envenenada" in q.lote_txt(q.j.encima[1])
    assert not q.sis.comida_peligrosa.alterar(q.j.encima[1])


@pytest.mark.parametrize("motivo", ["sin_dinero", "ajena", "agotada", "infancia", "red", "observador"])
def test_accion_rechazada_no_consume_ni_cobra(robot, monkeypatch, motivo):
    p = base(robot, monkeypatch)
    l = lote(p)
    persona(p)
    if motivo == "sin_dinero":
        p.j.dinero = 0
    elif motivo == "ajena":
        l = copy.deepcopy(l)
    elif motivo == "agotada":
        l["n"] = 0
    elif motivo == "infancia":
        C.cuerpo(p)["edad_dias"] = 10 * C.ANIO
    elif motivo == "red":
        p.en_servidor = True
    else:
        p.sis.espiritu.desbloquear_1929()
        assert p.sis.espiritu.entrar(motivo="voluntario")
    antes = copy.deepcopy((p.j.encima, p.j.dinero))
    assert not p.sis.comida_peligrosa.alterar(l)
    if motivo != "sin_dinero":
        assert not p.sis.comida_peligrosa.lanzar(l)
    assert (p.j.encima, p.j.dinero) == antes


def test_conserva_comida_caducada_pero_no_la_come_ni_cocina(robot, monkeypatch):
    p = base(robot, monkeypatch)
    l = lote(p, 2, 19)
    assert p.tirar_caducado(p.j.encima) == [] and p.j.encima == [l]
    assert p.comer_lote(p.j.encima, l) is None and l["n"] == 2
    assert p.sis.comida_peligrosa.tirar(l) and l["n"] == 1
    p.cfg["comida_peligrosa"] = False
    assert p.tirar_caducado(p.j.encima) and p.j.encima == []


def test_vuelo_al_reloj_del_jugador_y_consumo_real_diferido(robot, monkeypatch):
    p = base(robot, monkeypatch)
    q = persona(p)
    q.hambre = 75
    l = lote(p, 2, 19)
    impactar(p, q, l)
    assert l["n"] == 1 and CP._estado(q)["comida"]["porcion"]["n"] == 1
    assert q.hambre == 75 and not CP._estado(q).get("cautela")
    p.sis.comida_peligrosa.tiempo(.5)
    assert CP._estado(q).get("comida") and q.hambre == 75
    p.sis.comida_peligrosa.tiempo(.5)
    assert "comida" not in CP._estado(q) and q.hambre < 75
    assert CP._estado(q)["efectos"][0]["tipo"] == "podrida" and q.salud == 100
    p.sis.comida_peligrosa.tiempo(CP.AJ("minutos_efecto") + 1)
    assert q.salud < 100 and CP._estado(q)["cautela"]


@pytest.mark.parametrize("cambio", ["movido", "muerto", "retirado", "otro_mapa"])
def test_porcion_lanzada_no_causa_efecto_si_no_impacta(robot, monkeypatch, cambio):
    p = base(robot, monkeypatch)
    q = persona(p)
    l = lote(p, 2, 19)
    assert p.sis.comida_peligrosa.lanzar(l) and l["n"] == 1
    if cambio == "movido":
        q.x += 30
    elif cambio == "muerto":
        q.muerto = True
    elif cambio == "retirado":
        p.personas.remove(q)
    else:
        p.mundo = next(m for m in p.mapas.values() if m is not p.mundo and m.id != "puerto_bravo_1929")
    p.eventos.emitir("jugador", dt=20)
    assert not CP._estado(q).get("comida") and not CP._estado(q).get("efectos") and q.salud == 100


def test_altura_y_distancia_solo_ceden_al_truco_de_alcance(robot, monkeypatch):
    p = base(robot, monkeypatch)
    q = persona(p, p.j.x+100)
    l = lote(p, 2, 19)
    assert not p.sis.comida_peligrosa.lanzar(l) and l["n"] == 2
    q.x = p.j.x+3
    v = Vehiculo(p.modelos["helicoptero"], *p.pos())
    p.vehiculos.append(v)
    p.j.veh = v
    v.alt, v.fase = 100., "vuelo"
    assert not p.sis.comida_peligrosa.lanzar(l) and l["n"] == 2
    _poner(p, "alcance_mapa")
    assert p.sis.comida_peligrosa.lanzar(l) and l["n"] == 1
    p.eventos.emitir("jugador", dt=20)
    assert CP._estado(q).get("comida")


def test_rechazo_enjambre_no_crea_botin_y_mata_por_ruta_nativa(robot, monkeypatch):
    p = base(robot, monkeypatch)
    q = persona(p)
    CP._propio(p, q)["cautela"] = True
    l = lote(p, 1)
    impactar(p, q, l)
    e = CP._estado(q)
    assert not e.get("comida") and e["efectos"][0]["tipo"] == "enjambre"
    assert CP.observar_comida(p, q) is None and p.j.encima == []
    p.sis.comida_peligrosa.tiempo(CP.AJ("minutos_enjambre") + 12)
    assert q.muerto and q._causa_baja_jugador and p.j.stats["enemigos"] == 1
    objetos = len(p.objetos)
    p.sis.comida_peligrosa.tiempo(30)
    assert p.j.stats["enemigos"] == 1 and len(p.objetos) == objetos and p.j.encima == []

def test_robar_custodia_cancela_consumo_y_conserva_marca_exacta(robot, monkeypatch):
    p = base(robot, monkeypatch)
    q = persona(p)
    l = lote(p, 1, 19)
    assert p.sis.comida_peligrosa.alterar(l)
    l = p.j.encima[0]
    marca = copy.deepcopy(l["comida_alterada"])
    impactar(p, q, l)
    recibo = CP.observar_comida(p, q)
    assert CP.robar_comida(p, recibo) and not CP.robar_comida(p, recibo)
    assert len(p.j.encima) == 1 and p.j.encima[0]["n"] == 1 and p.j.encima[0]["cad"] == 19
    assert p.j.encima[0]["comida_alterada"] == marca
    p.sis.comida_peligrosa.tiempo(60)
    assert q.salud == 100 and not CP._estado(q).get("efectos") and not CP._estado(q).get("comida")


def test_custodia_no_se_roba_tras_consumo_o_cambio_de_cuerpo(robot, monkeypatch):
    p = base(robot, monkeypatch)
    q = persona(p)
    impactar(p, q, lote(p, 1, 19))
    recibo = CP.observar_comida(p, q)
    p.sis.comida_peligrosa.tiempo(1)
    assert not CP.robar_comida(p, recibo) and p.j.encima == []
    assert CP.observar_comida(p, q) is None
    q2 = persona(p)
    impactar(p, q2, lote(p, 1, 19))
    recibo2 = CP.observar_comida(p, q2)
    C.cuerpo(p)["id"] = "cuerpo_distinto"
    assert not CP.robar_comida(p, recibo2) and CP._estado(q2).get("comida")


def test_identidad_no_se_reasigna_a_otro_actor_de_igual_nombre(robot, monkeypatch):
    p = base(robot, monkeypatch)
    q = persona(p)
    assert p.sis.comida_peligrosa.lanzar(lote(p, 1, 19))
    p.personas.remove(q)
    reemplazo = persona(p)
    assert reemplazo.nombre == q.nombre
    p.eventos.emitir("jugador", dt=10)
    assert not CP._estado(reemplazo) and reemplazo.salud == 100

def test_testigos_aprenden_al_ver_el_dano_no_al_ver_la_racion(robot, monkeypatch):
    p = base(robot, monkeypatch)
    q = persona(p)
    cerca = persona(p, p.j.x+4, "civil")
    lejos = persona(p, p.j.x+200, "civil")
    impactar(p, q, lote(p, 1, 19))
    assert not CP._estado(cerca).get("cautela") and not CP._estado(lejos).get("cautela")
    p.sis.comida_peligrosa.tiempo(1)
    p.sis.comida_peligrosa.tiempo(3)
    assert CP._estado(q).get("cautela") and CP._estado(cerca).get("cautela")
    assert not CP._estado(lejos).get("cautela")
    guardada = json.loads(json.dumps(N.guardar_persona(cerca)))
    nuevo = Persona("civil", cerca.x, cerca.y, cerca.nombre)
    N.cargar_persona(nuevo, guardada)
    assert CP._estado(nuevo)["cautela"] is True


def test_autor_diferente_no_adjudica_muerte_al_cuerpo_actual(robot, monkeypatch):
    p = base(robot, monkeypatch)
    q = persona(p)
    impactar(p, q, lote(p, 1, 19))
    p.sis.comida_peligrosa.tiempo(1)
    fuente = copy.deepcopy(CP._estado(q)["efectos"][0]["fuente"])
    C.cuerpo(p)["id"] = "cuerpo_distinto"
    p.sis.comida_peligrosa.tiempo(20)
    assert q.muerto and not q._causa_baja_jugador
    assert fuente["cuerpo"] != C.cuerpo(p)["id"] and p.j.stats["enemigos"] == 0


@pytest.mark.parametrize("cad", [19, 22])
def test_racion_envenenada_viaja_entre_epocas_con_fecha_y_identidad(robot, monkeypatch, cad):
    p = base(robot, monkeypatch, epoca_presente="pausa")
    l = lote(p, 2, cad)
    assert p.sis.comida_peligrosa.alterar(l)
    marcado = next(x for x in p.j.encima if CL.envenenado(x))
    marca = copy.deepcopy(marcado["comida_alterada"])
    assert CE.guardar(p, "producto", "sandwich", pieza=marcado)
    pasado(p)
    recibido = next(x for x in p.j.encima if CL.envenenado(x))
    assert recibido["n"] == 1 and recibido["cad"] - p.dia == cad - 20
    assert recibido["comida_alterada"] == marca
    assert CE.guardar(p, "producto", "sandwich", pieza=recibido)
    ir(p, "casa_abuela")
    todos = [x for x in p.j.encima if CL.envenenado(x)]
    assert len(todos) == 1 and todos[0]["n"] == 1 and todos[0]["cad"] == cad
    assert todos[0]["comida_alterada"] == marca

def test_menu_nativo_cerrado_no_gasta_y_opcion_visible(robot, monkeypatch):
    p = base(robot, monkeypatch)
    l = lote(p, 2, 19)
    fresco = lote(p, 2, 22)
    assert p.sis.comida_peligrosa.alterar(fresco)
    MC.menu_encima(p)
    textos = [o.texto() if callable(o.texto) else o.texto for o in p.app.pila[-1].opciones]
    filas = [t for t in textos if t.startswith("Lanzar o envenenar:")]
    assert len(filas) == len(set(filas)) == 3
    assert all(any(p.lote_txt(porcion) in texto for texto in filas) for porcion in p.j.encima)
    _elegir(robot, "Lanzar o envenenar:")
    m = p.app.pila[-1]
    accion = m.opciones[1].accion
    assert m.opciones[1].ayuda
    dinero = p.j.dinero
    p.app.cerrar(m)
    accion()
    assert l["n"] == 2 and p.j.dinero == dinero
    p.sis.comida_peligrosa.menu(l)
    _elegir(robot, "Envenenar una ración:")
    assert l["n"] == 1 and p.j.dinero == dinero - CP.AJ.entero("precio_alterar")


def test_asesinato_se_completa_solo_despues_de_la_muerte_real(robot, monkeypatch):
    p = base(robot, monkeypatch)
    l = next(x for x in p.mundo.lugares.values() if x.tipo == "bar")
    m = {"id": "prueba_comida", "titulo": "Encargo de prueba", "lugar": l.id,
         "recompensa": {"dinero": 123},
         "pasos": [{"tipo": "eliminar", "lugar": l.id, "ya": True,
                    "enemigos": [{"nombre": "Objetivo del encargo", "n": 1, "arma": "punos", "salud": 50}]}]}
    p.iniciar_mision(m)
    q = p.mision["enemigos"][0]
    q.x, q.y = p.j.x+3, p.j.y
    q.agresor = True
    impactar(p, q, lote(p, 1, 19))
    p.actualizar_mision(.1)
    assert "prueba_comida" not in p.completadas and not q.muerto
    p.sis.comida_peligrosa.tiempo(1)
    p.actualizar_mision(.1)
    assert "prueba_comida" not in p.completadas and not q.muerto
    dinero = p.j.dinero
    p.sis.comida_peligrosa.tiempo(20)
    assert q.muerto and q._causa_baja_jugador
    p.actualizar_mision(.1)
    assert "prueba_comida" in p.completadas and p.j.dinero >= dinero + 123
    total = p.j.dinero
    p.actualizar_mision(.1)
    assert p.j.dinero == total


@pytest.mark.parametrize("truco", ["inmortal", "inmunidad_enfermedades", "invencible"])
def test_comer_racion_envenenada_respeta_proteccion_personal(robot, monkeypatch, truco):
    p = base(robot, monkeypatch)
    l = lote(p, 1)
    assert p.sis.comida_peligrosa.alterar(l)
    _poner(p, truco)
    salud = p.j.salud
    assert p.comer_lote(p.j.encima, p.j.encima[0])
    p.sis.comida_peligrosa.tiempo(60)
    assert p.j.salud >= salud and not C.cuerpo(p).get("muerto")

def test_intervalo_compuesto_equivale_a_minutos_separados(robot, monkeypatch):
    p = base(robot, monkeypatch)
    a, b = persona(p), persona(p, p.j.x+4)
    a.salud = a.salud_entera = b.salud = b.salud_entera = 1000.
    impactar(p, a, lote(p, 1, 19))
    custodia = copy.deepcopy(CP._estado(a)["comida"])
    p.personas.remove(b)
    p.sis.comida_peligrosa.tiempo(15)
    p.personas.remove(a)
    p.personas.append(b)
    CP._estado(b)["comida"] = custodia
    CP._estado(b)["receptor"] = C.cuerpo(p, b)["id"]
    for _ in range(15):
        p.sis.comida_peligrosa.tiempo(1)
    assert a.salud == pytest.approx(b.salud) and a.salud < 1000
    assert CP._estado(a)["efectos"][0]["resta"] == CP._estado(b)["efectos"][0]["resta"]


def test_enjambre_persiste_hasta_baja_nativa_de_objetivo_resistente(robot, monkeypatch):
    p = base(robot, monkeypatch)
    q = persona(p)
    q.salud = q.salud_entera = 500
    CP._propio(p, q)["cautela"] = True
    impactar(p, q, lote(p, 1))
    p.sis.comida_peligrosa.tiempo(25)
    assert not q.muerto and CP._estado(q)["efectos"]
    p.sis.comida_peligrosa.tiempo(30)
    assert q.muerto and q._causa_baja_jugador and not CP._estado(q)["efectos"]

def test_custodia_nativa_no_admite_comer_copia_ni_repetir_porcion(robot, monkeypatch):
    p = base(robot, monkeypatch)
    q = persona(p)
    impactar(p, q, lote(p, 1, 19))
    comida = CP._estado(q)["comida"]
    assert not N.consumir_racion(p, q, copy.deepcopy(comida))
    assert not N.consumir_racion(p, q, comida)
    comida["queda"] = 0
    assert N.consumir_racion(p, q, comida)
    assert comida["porcion"]["n"] == 0
    assert not N.consumir_racion(p, q, comida)
    assert len(CP._estado(q)["efectos"]) == 1

@pytest.mark.parametrize("renovar", ["hospital", "reencarnar"])
def test_nuevo_cuerpo_no_hereda_veneno_del_cuerpo_anterior(robot, monkeypatch, renovar):
    p = base(robot, monkeypatch)
    assert p.sis.comida_peligrosa.alterar(lote(p, 1))
    assert p.comer_lote(p.j.encima, p.j.encima[0])
    anterior = C.cuerpo(p)["id"]
    assert CP._estado(p.j)["efectos"]
    if renovar == "hospital":
        assert p.sis.espiritu.renacer_hospital()
    else:
        p.sis.espiritu.desbloquear_1929()
        assert p.sis.espiritu.entrar(motivo="voluntario")
        assert p.sis.espiritu.reencarnar()
    assert C.cuerpo(p)["id"] != anterior
    salud = p.j.salud
    p.sis.comida_peligrosa.tiempo(60)
    assert p.j.salud == salud and not CP._estado(p.j).get("efectos")

@pytest.mark.parametrize("fase", ["vuelo", "comida", "efecto"])
def test_guardado_y_epoca_inactiva_no_consumen_otra_persona(robot, monkeypatch, fase):
    p = base(robot, monkeypatch, epoca_presente="pausa")
    q = persona(p, tipo="civil")
    q.hostil = q.agresor = False
    token = E.fuente_id(q)
    assert p.sis.comida_peligrosa.lanzar(lote(p, 1, 19))
    if fase != "vuelo":
        p.eventos.emitir("jugador", dt=2)
    if fase == "efecto":
        p.sis.comida_peligrosa.tiempo(1)
    original = copy.deepcopy(CP._estado(q))
    datos = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(datos)
    p = p.app.partida
    p.app.pila[:] = [p]
    q = E.resolver_fuente(p, token)
    assert q is not None and CP._estado(q) == original
    salud = q.salud
    pasado(p)
    p.sis.comida_peligrosa.tiempo(100)
    p.eventos.emitir("jugador", dt=20)
    ir(p, "casa_abuela")
    q = E.resolver_fuente(p, token)
    assert q is not None and q.salud == salud and CP._estado(q) == original
    p.eventos.emitir("jugador", dt=20)
    p.sis.comida_peligrosa.tiempo(20)
    assert q.muerto and q._causa_baja_jugador
    assert not p.j.encima

def test_nueva_comida_antes_del_primer_tick_no_reetiqueta_veneno_anterior(robot, monkeypatch):
    p = base(robot, monkeypatch)
    assert p.sis.comida_peligrosa.alterar(lote(p, 1))
    assert p.comer_lote(p.j.encima, p.j.encima[0])
    viejo = CP._estado(p.j)["efectos"][0]["id"]
    assert p.sis.espiritu.renacer_hospital()
    assert p.sis.comida_peligrosa.alterar(lote(p, 1))
    assert p.comer_lote(p.j.encima, p.j.encima[0])
    efectos = CP._estado(p.j)["efectos"]
    assert len(efectos) == 1 and efectos[0]["id"] != viejo
    assert CP._estado(p.j)["receptor"] == C.cuerpo(p)["id"]

def test_reloj_parado_mantiene_vuelo_pero_no_adelanta_la_comida(robot, monkeypatch):
    p = base(robot, monkeypatch)
    q = persona(p)
    _poner(p, "velocidad_mundo")
    p.tru()["velocidad"] = 0
    l = lote(p, 1, 19)
    assert p.sis.comida_peligrosa.lanzar(l)
    reloj, tiempo = p.reloj, p.t
    robot.frames(40, dt=.05)
    assert p.reloj == reloj and p.t == tiempo
    assert CP._estado(q).get("comida") and CP._estado(q)["comida"]["queda"] == CP.AJ("minutos_comer")
    assert q.salud == 100 and not p.j.encima

def test_denegaciones_se_oyen_y_menu_ingles_tiene_ayuda(robot, monkeypatch):
    from juego import i18n
    p = base(robot, monkeypatch)
    l = lote(p)
    anterior = i18n.actual()
    try:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
        assert i18n.cargar("en") == "en"
        p.j.dinero = 0
        assert not p.sis.comida_peligrosa.alterar(l)
        assert "euros" in p.app.voz.registro[-1] and "poison" in p.app.voz.registro[-1]
        assert not p.sis.comida_peligrosa.lanzar(l)
        assert "Select a living person" in p.app.voz.registro[-1]
        persona(p)
        p.j.t_ataque = 1
        assert not p.sis.comida_peligrosa.lanzar(l)
        assert "previous throw" in p.app.voz.registro[-1]
        p.sis.comida_peligrosa.menu(l)
        m = p.app.pila[-1]
        assert m.opciones[0].texto.startswith("Throw one portion")
        assert "Tab" in m.opciones[0].ayuda
        assert "poison" in m.opciones[1].texto.lower() and m.opciones[1].ayuda
        assert l["n"] == 2
        tirar = m.opciones[2].accion
        tirar()
        tirar()
        assert not p.j.encima and p.app.pila[-1] is m
        assert m.opciones[0].texto == "That portion is no longer in your inventory."
        robot.tecla(pygame.K_F1)
        assert p.app.voz.registro[-1] == (
            "This portion has been used or moved. You cannot act on it here; "
            "press Escape and choose another batch in your inventory.")
        antes = copy.deepcopy((p.j.encima, p.j.dinero))
        robot.tecla(pygame.K_RETURN)
        assert (p.j.encima, p.j.dinero) == antes
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", anterior)
        i18n.cargar(anterior)

def test_veneno_autorizado_sigue_en_espiritu_sin_permitir_nuevos_ataques(robot, monkeypatch):
    p = base(robot, monkeypatch)
    lugar = next(x for x in p.mundo.lugares.values() if x.tipo == "bar")
    m = {"id": "comida_espiritu", "titulo": "Encargo pendiente", "lugar": lugar.id,
         "recompensa": {"dinero": 91},
         "pasos": [{"tipo": "eliminar", "lugar": lugar.id, "ya": True,
                    "enemigos": [{"nombre": "Objetivo del encargo", "n": 1, "arma": "punos", "salud": 50}]}]}
    p.iniciar_mision(m)
    q = p.mision["enemigos"][0]
    q.x, q.y, q.tipo = p.j.x+3, p.j.y, "civil"
    q.agresor = q.hostil = False
    testigo = persona(p, x=p.j.x+1, tipo="policia")
    testigo.agresor = testigo.hostil = False
    testigo_id = E.fuente_id(testigo)
    impactar(p, q, lote(p, 1, 19))
    p.sis.comida_peligrosa.tiempo(1)
    fuente = copy.deepcopy(CP._estado(q)["efectos"][0]["fuente"])
    assert fuente["testigo"] and fuente["cuerpo"] == C.cuerpo(p)["id"]
    p.sis.espiritu.desbloquear_1929()
    assert p.sis.espiritu.entrar(motivo="voluntario")
    salud = q.salud
    p.danar_persona(q, 1000)
    assert q.salud == salud and not p.sis.comida_peligrosa.dano_pendiente(q)
    assert not p.sis.comida_peligrosa.lanzar(lote(p, 1))
    assert "comida_espiritu" not in p.completadas
    p.sis.comida_peligrosa.tiempo(20)
    assert q.muerto and q._causa_baja_jugador and p.j.puntos_busqueda > 0
    hechos = [h for h in p.j.honra["denuncias"]["hechos"] if h["evento"] == fuente["evento"]]
    assert len(hechos) == 1 and hechos[0]["autor"] == "jugador"
    assert hechos[0]["victima"] == E.fuente_id(q) and testigo_id in hechos[0]["testigos"]
    assert hechos[0]["aplicado"] and C.cuerpo(p)["id"] == fuente["cuerpo"]
    assert not p.sis.comida_peligrosa.dano_pendiente(q)
    assert p.sis.espiritu.reencarnar()
    p.actualizar_mision(.1)
    assert "comida_espiritu" in p.completadas


def test_renovar_conserva_cautela_pero_no_efectos_del_cuerpo_anterior(robot, monkeypatch):
    p = base(robot, monkeypatch)
    assert p.sis.comida_peligrosa.alterar(lote(p, 1))
    assert p.comer_lote(p.j.encima, p.j.encima[0])
    CP._estado(p.j)["cautela"] = True
    assert p.sis.espiritu.renacer_hospital()
    salud = p.j.salud
    p.sis.comida_peligrosa.tiempo(20)
    estado = CP._estado(p.j)
    assert estado["cautela"] is True and estado["receptor"] == C.cuerpo(p)["id"]
    assert not estado.get("efectos") and not estado.get("comida") and p.j.salud == salud


@pytest.mark.parametrize("impedimento", ["aturdido", "dormido", "transicion", "salud", "taser"])
def test_lanzamiento_respeta_impedimentos_nativos_incluso_desde_menu_abierto(robot, monkeypatch, impedimento):
    p = base(robot, monkeypatch)
    persona(p)
    l = lote(p)
    p.sis.comida_peligrosa.menu(l)
    m = p.app.pila[-1]
    accion = m.opciones[0].accion
    if impedimento in ("aturdido", "dormido"):
        E.estado(p.j)[impedimento] = 5
        assert E.incapacitado(p, p.j)
    elif impedimento == "transicion":
        p.transicion = True
    elif impedimento == "salud":
        assert p.sis.salud_social.enfermar("neumonia")
        p.sis.salud_social.estado()["afecciones"]["neumonia"]["severidad"] = 100
        assert not p.sis.salud_social.puede_combatir()
    else:
        p.cfg["policia_golpes"], p.cfg["sin_policia"] = "detener", False
        p.j.puntos_busqueda = 1
        p._pd_empezar(p.lugares["bar_puerto"])
        p.pd_t_aturdido = p.t + 10
        assert p.pd_en_golpe()
    antes = copy.deepcopy((p.j.encima, p.j.dinero, p.j.comunidad.comida))
    accion()
    assert (p.j.encima, p.j.dinero, p.j.comunidad.comida) == antes
    assert p.j.t_ataque == 0 and p.app.pila[-1] is m
    assert "no puedes lanzar comida" in p.app.voz.registro[-1]
    if impedimento in ("aturdido", "dormido"):
        E.estado(p.j)[impedimento] = 0
    elif impedimento == "transicion":
        p.transicion = False
    elif impedimento == "salud":
        p.sis.salud_social.estado()["afecciones"]["neumonia"]["medicada"] = p.dia
    else:
        p.pd_t_aturdido = p.t
    assert p.sis.comida_peligrosa.lanzar(l) and l["n"] == 1

def test_lanzar_rompe_rendicion_solo_al_soltar_una_racion_real(robot, monkeypatch):
    p = base(robot, monkeypatch)
    q = persona(p, tipo="policia")
    p.j.estrellas, p.j.puntos_busqueda = 1, 1
    p._pd_empezar(p.lugares["bar_puerto"])
    assert p.rendirse()
    l = lote(p)
    p.j.t_ataque = 1
    assert not p.sis.comida_peligrosa.lanzar(l)
    assert p.rendido and l["n"] == 2 and not p.pd_estado()["letal"]
    p.j.t_ataque = 0
    assert p.sis.comida_peligrosa.lanzar(l)
    assert not p.rendido and l["n"] == 1 and p.pd_estado()["letal"] == "rendicion"
    assert p.t_rendicion_rota > p.t and p._t_ultimo_ataque == p.t
    assert q.salud == 100
