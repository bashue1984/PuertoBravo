"""El testamento nativo cambia de persona sin adjudicarle la infancia anterior."""
import copy
import json

import pytest

from juego import ciclo_vida as C, infancia_diario as D, menus_infancia_diario as MD
from juego import progreso_protegido as P, vida_sigue as VS
from juego.entidades import Persona
from juego import necesidades_npc as N
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_183_mente_vida import _hijo_adulto
from pruebas.test_infancia_diario import preparar as infancia


def preparar(robot, recordar=True):
    p = infancia(robot) if recordar else _partida(robot)
    if recordar:
        assert p.sis.infancia.realizar("primaria_casa")["ok"]
        assert len(D.entradas(p.j.infancia.datos, C.cuerpo(p)["id"])) == 1
        p.j.infancia.datos["fase"] = "adulta"
        C.cuerpo(p)["edad_dias"] = 35 * C.ANIO
    p.cfg["permitir_trucos"] = True
    p.cfg["muerte_permanente"], p.cfg["muerte_permanente_relevo"] = True, "heredero"
    p.cfg["invulnerable"] = False
    p.mision = p.trabajo = None
    p.app.pila[:] = [p]
    return p


def picos(p):
    _poner(p, P.TRUCO)
    p.j.salud = p.j.salud_max = 150
    p.j.animo = 155
    p.j.hab["punteria"] = 9000
    p.truco_alternar(P.TRUCO)
    return C.cuerpo(p)["id"], copy.deepcopy(p.j.infancia.datos), p.j.hab


def comprobar(p, ident, infancia_anterior):
    c = C.cuerpo(p)
    assert c["id"] != ident and not c["muerto"]
    assert p.j.infancia.datos == {}
    assert D.entradas(p.j.infancia.datos, c["id"]) == []
    assert P.CLAVE not in c
    a = p.mv()["antepasados"][-1]["vida_anterior"]
    assert a["cuerpo"]["id"] == ident and a["cuerpo"]["muerto"]
    assert a["infancia_datos"] == dict(infancia_anterior, expediente_persona=ident)
    assert p.j.comunidad.alma["vidas"][ident]["cuerpo"]["muerto"]
    assert p.j.comunidad.alma["vidas"][ident]["expediente"]["persona"] == ident
    assert a["cuerpo"][P.CLAVE]["minimos"]["atributos"]["animo"] == 155
    assert len(D.entradas(a["infancia_datos"], ident)) == 1
    MD._abrir(p, p.j, c)
    menu = p.app.pila[-1]
    assert "0 días de asistencia" in menu.opciones[0].texto
    p.app.cerrar(menu)
    return a


@pytest.mark.parametrize("sexo", ["h", "m"])
def test_testamento_hijo_separa_cuerpo_expediente_y_picos_sin_cambiar_patrimonio(robot, sexo):
    p = preparar(robot)
    h = _hijo_adulto(p, "Sucesor", sexo)
    edad = p.fam_anios(h)
    ident, infancia_anterior, mapa_viejo = picos(p)
    clave = "h:" + str(h["id"])
    p.j.dinero = 5000
    assert p.vs_firmar_testamento({"relevo": clave})[0]
    p.j.dinero, p.j.banco = 2777, 4888
    patrimonio = copy.deepcopy((p.j.propiedades, p.j.objetos, p.j.conocidos))
    tiempo = p.dia, p.reloj
    p.j.salud = 0
    p.morir()
    assert robot.p is p and p.j.nombre == "Sucesor" and p.j.genero == sexo
    assert C.edad(p) == edad and (p.dia, p.reloj) == tiempo
    assert p.j.dinero == 2777 and p.j.banco == 4888
    assert (p.j.propiedades, p.j.objetos, p.j.conocidos) == patrimonio
    assert h not in p.fam_hijos() and p.j.stats["generacion"] == 1
    assert p.j.hab["punteria"] == 9000 * VS.AJV("herencia_habilidad")
    robot.saltar_dialogos()
    archivo = copy.deepcopy(comprobar(p, ident, infancia_anterior))
    animo, habilidad = p.j.animo, p.j.hab["punteria"]
    _poner(p, P.TRUCO)
    assert p.j.animo == animo < 155 and p.j.hab["punteria"] == habilidad < 6000
    mapa_viejo["punteria"] = 30000
    assert p.j.hab["punteria"] == habilidad
    assert p.mv()["antepasados"][-1]["vida_anterior"] == archivo
    nuevo_id = C.cuerpo(p)["id"]
    datos = copy.deepcopy(p.a_dict())
    json.dumps(datos)
    p.app.empezar_partida(datos)
    q = robot.p
    assert C.cuerpo(q)["id"] == nuevo_id and q.j.infancia.datos == {}
    assert q.mv()["antepasados"][-1]["vida_anterior"] == archivo
    assert q.j.animo == animo and q.j.hab["punteria"] == habilidad


def test_relevo_directo_con_progreso_activo_suspendido_aplica_escalado_nativo(robot):
    p = preparar(robot, False)
    h = _hijo_adulto(p)
    _poner(p, P.TRUCO)
    p.j.animo, p.j.hab["punteria"] = 155, 9000
    viejo = C.cuerpo(p)["id"]
    mapa = p.j.hab
    mapas = {nombre: getattr(p.j, nombre) for nombre in P.MAPAS}
    p.vs_relevar("h:" + str(h["id"]), {}, p.j.nombre)
    assert C.cuerpo(p)["id"] != viejo
    assert p.j.animo < 100 and p.j.hab["punteria"] == 9000 * VS.AJV("herencia_habilidad")
    assert p.sis.progreso_protegido.suspendido == 0
    assert "punteria" not in C.cuerpo(p).get(P.CLAVE, {}).get("minimos", {}).get("hab", {})
    mapa["punteria"] = 40000
    assert p.j.hab["punteria"] < 6000
    for nombre, anterior in mapas.items():
        anterior["__otra_vida__"] = True
        assert "__otra_vida__" not in getattr(p.j, nombre)
    mapas["trucos"]["activos"].append("__otra_vida__")
    assert "__otra_vida__" not in p.tru()["activos"]


@pytest.mark.parametrize("ubicacion", ["calle", "pasajero"])
def test_pareja_nativa_reutiliza_cuerpo_canonico_y_retira_su_contraparte(robot, ubicacion):
    p = preparar(robot)
    persona = p.dato_adulto("personas")[0]
    pid = persona["id"]
    p.j.pareja = pid
    p.relacion(pid)["estado"] = "pareja"
    registro = C.social(p, pid)
    cuerpo_pareja = registro["cuerpo"]
    cuerpo_pareja["edad_dias"] = 37.5 * C.ANIO
    cuerpo_pareja["estres_social"] = {"estres": 23., "actitud_delito": "indiferente"}
    p.mv()["estres"] = 99
    contraparte = Persona("civil", *p.pos(), persona["nombre"])
    contraparte._vida_social_id = pid
    contraparte.ciclo_vida = cuerpo_pareja
    if ubicacion == "calle":
        p.personas.append(contraparte)
    else:
        vehiculo = p.crear_vehiculo("sedan", *p.pos(), 0, "aparcado")
        vehiculo.pasajeros = [contraparte]
    p.objetivo = contraparte
    ident, infancia_anterior, _ = picos(p)
    p.j.dinero = 5000
    assert p.vs_firmar_testamento({"relevo": "p:" + pid})[0]
    p.j.salud = 0
    p.morir()
    assert robot.p is p and p.j.nombre == persona["nombre"]
    assert C.cuerpo(p) is cuerpo_pareja and C.edad(p) == 37.5
    assert p.mv()["estres"] == 23 and p.mv()["actitud_delito"] == "indiferente"
    assert registro["jugador"] and pid in p.mv()["relevados"]
    assert p.persona_social(pid) is None
    assert contraparte not in p.personas
    assert all(contraparte not in getattr(v, "pasajeros", []) for v in p.vehiculos)
    assert p.objetivo is None and not contraparte.muerto and not cuerpo_pareja["muerto"]
    robot.saltar_dialogos()
    comprobar(p, ident, infancia_anterior)
    # El registro social y el jugador representan una misma identidad, incluso al cargar.
    ident_pareja = cuerpo_pareja["id"]
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = robot.p
    assert C.cuerpo(q)["id"] == ident_pareja
    assert C.estado(q)["sociales"]["social:" + pid]["cuerpo"]["id"] == ident_pareja
    assert q.persona_social(pid) is None
    siguiente = _hijo_adulto(q, "Otra generación")
    q.j.salud = 0
    q.morir()
    anterior_social = C.estado(q)["sociales"]["social:" + pid]
    assert anterior_social["muerto"] and not anterior_social["jugador"]
    assert anterior_social["cuerpo"]["muerto"]
    assert C.cuerpo(q)["id"] != ident_pareja and q.j.nombre == siguiente["nombre"]
    assert len(q.mv()["antepasados"]) == 2
    assert q.mv()["antepasados"][-1]["vida_anterior"]["cuerpo"]["id"] == ident_pareja


@pytest.mark.parametrize("marca", ["muerto", "desaparecido", "mismo_cuerpo"])
def test_pareja_no_elegible_no_resucita_ni_se_clona(robot, marca):
    p = preparar(robot, False)
    persona = p.dato_adulto("personas")[0]
    pid = persona["id"]
    p.j.pareja = pid
    registro = C.social(p, pid)
    if marca == "mismo_cuerpo":
        registro["cuerpo"] = C.cuerpo(p)
    else:
        registro["cuerpo"][marca] = True
    assert "p:" + pid not in dict(p.vs_relevos())
    antes = copy.deepcopy(p.j.a_dict())
    texto, lineas = p.vs_relevar("p:" + pid, {}, p.j.nombre)
    assert texto and lineas == []
    assert p.j.a_dict() == antes


def test_save_antiguo_sin_ciclo_ni_diario_no_inventa_una_infancia(robot):
    p = preparar(robot, False)
    assert not p.j.ciclo_vida and not p.j.infancia.datos
    h = _hijo_adulto(p)
    edad = p.fam_anios(h)
    p.j.dinero = 777
    p.morir()
    assert p.j.nombre == h["nombre"] and C.edad(p) == edad
    assert p.j.dinero == 777 and p.j.infancia.datos == {}
    anterior = p.mv()["antepasados"][-1]["vida_anterior"]
    assert anterior["infancia_datos"] == {}
    assert anterior["cuerpo"]["id"] != C.cuerpo(p)["id"]


def test_pareja_guardada_en_otra_ciudad_no_reaparece_y_conserva_a_su_vecino(robot):
    p = preparar(robot, False)
    persona = p.dato_adulto("personas")[0]
    pid = persona["id"]
    p.j.pareja = pid
    registro = C.social(p, pid)
    ident = registro["cuerpo"]["id"]
    pareja = Persona("civil", *p.pos(), persona["nombre"])
    pareja._vida_social_id, pareja.ciclo_vida = pid, registro["cuerpo"]
    vecino = Persona("civil", p.j.x + 1, p.j.y, persona["nombre"])
    vecino.salud = 83
    C.cuerpo(p, vecino)
    p.personas[:] = [pareja, vecino]
    N.guardar(p)
    origen, xy = p.mundo.id, p.pos()
    filas = p._necesidades_npc["mapas"][origen]
    assert len(filas) == 2
    vecino_id = vecino.necesidades_id
    destino = next(m for m in p.mapas.values() if m.id != origen and m.tipo == "ciudad"
                   and any(l.tipo == "hospital" for l in m.lugares.values()))
    p.cambiar_mapa(destino.id, *destino.punto_libre(30, 30))
    assert pareja not in p.personas
    p.j.propiedades = []
    p.j.salud = 0
    p.morir()
    assert C.cuerpo(p)["id"] == ident and not C.cuerpo(p)["muerto"]
    robot.saltar_dialogos()
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = robot.p
    q.cambiar_mapa(origen, *xy)
    assert not any(getattr(o, "ciclo_vida", {}).get("id") == ident for o in q.personas)
    assert not any(getattr(o, "_vida_social_id", None) == pid for o in q.personas)
    vecinos = [o for o in q.personas if getattr(o, "necesidades_id", None) == vecino_id]
    assert len(vecinos) == 1 and vecinos[0].salud == 83
    N.restaurar(q)
    assert sum(getattr(o, "necesidades_id", None) == vecino_id for o in q.personas) == 1


@pytest.mark.parametrize("presente", [False, True])
def test_heredero_familiar_conserva_animo_y_necesidades_propios(robot, presente):
    from juego import familia_cuidados as F, herencia_personaje as H
    from pruebas.test_herencia_personaje import preparar as iniciar, hijo, elegir
    p = iniciar(robot)
    f = hijo(p)
    f["bienestar"] = 37
    propios = dict(hambre=41., sed=42., sueno=43., suciedad=44.)
    q = next(q for q, r in p._familia_actores.items() if r is f)
    if presente:
        f["fisico"].update({k: 2. for k in N.CAMPOS})
        f["salud"], q.salud = 2., 73.
        for k, v in propios.items():
            setattr(q, k, v)
    else:
        p.personas.remove(q)
        p._familia_actores.pop(q)
        f["fisico"].update(propios)
        f["salud"] = 73.
    cuerpo = f["cuerpo"]
    cuerpo["enfermedad"] = {"id": "condicion-propia", "genetica": True}
    cuerpo["estres_social"] = {"estres": 31., "actitud_delito": "disfruta"}
    p.mv()["estres"] = 99
    p.mv()["actitud_delito"] = "rechaza"
    p.j.animo = 155
    for k in N.CAMPOS:
        setattr(p.j, k, 90.)
    p.j.dinero = 4321
    p.j.salud = 0
    assert H.muerte_natural(p)
    elegir(robot, "Continuar como Elena")
    assert robot.p is p and C.cuerpo(p) is cuerpo
    assert p.j.animo == 37 and p.j.dinero == 4321 and p.j.salud == 73
    assert cuerpo["enfermedad"] == {"id": "condicion-propia", "genetica": True}
    assert p.mv()["estres"] == 31 and p.mv()["actitud_delito"] == "disfruta"
    assert {k: getattr(p.j, k) for k in N.CAMPOS} == pytest.approx(propios, abs=.1)
    assert not any(getattr(q, "ciclo_vida", {}).get("id") == cuerpo["id"] for q in p.personas)
    assert not any(r is f for r in p._familia_actores.values())
    F.guardar(p)
    assert {k: f["fisico"][k] for k in N.CAMPOS} == propios
    robot.saltar_dialogos()
    guardado = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(guardado)
    r = robot.p
    assert C.cuerpo(r)["id"] == cuerpo["id"] and r.j.animo == 37
    assert r.mv()["estres"] == 31 and r.mv()["actitud_delito"] == "disfruta"
    assert {k: getattr(r.j, k) for k in N.CAMPOS} == pytest.approx(propios, abs=.1)


@pytest.mark.parametrize("muerto", [False, True])
def test_heredero_familiar_sin_salud_no_se_adopta_desde_menu_guardado(robot, muerto):
    from juego import herencia_personaje as H
    from pruebas.test_herencia_personaje import preparar as iniciar, hijo, elegir
    p = iniciar(robot)
    f = hijo(p)
    q = next(q for q, r in p._familia_actores.items() if r is f)
    nombre = p.j.nombre
    p.j.salud = 0
    assert H.muerte_natural(p)
    q.salud, q.muerto = 0., muerto
    elegir(robot, "Continuar como Elena")
    robot.saltar_dialogos()
    assert robot.p is p and C.cuerpo(p)["id"] != f["cuerpo"]["id"]
    assert p.j.nombre == nombre and C.edad(p) == 18 and p.j.salud > 0
    assert not f.get("jugador") and f["salud"] == 0
