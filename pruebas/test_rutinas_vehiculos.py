"""Propietario, ruta física, compra, reloj y custodia sin duplicación."""
import copy
import json
import math
import traceback
from contextlib import contextmanager

import pytest

from juego import necesidades_npc as N, ciclo_vida as C, posesion_estado as PE
from juego import nucleo_estado as NE, nucleo_espiritu as NS
from juego import vehiculo_actor as VA, seleccion_robo as S
from juego import trucos_robo, trucos_contacto, vehicle_conversion as VC, target_conversion as TC
from juego import rutinas_vehiculos_archivo as RA, mundo as M
from juego import nucleo_banda as NB, nucleo_lealtad as NL, sistemas, equipo_especial as EE
from editor import modelo
from pruebas.test_interiores_fisicos import preparar as interior, abrir, caminar
from pruebas.test_182_trucos import _poner
from pruebas.test_posesion_controles import _recursos


def preparar(robot):
    p, l = interior(robot)
    p.cfg["vida_realista"] = p.cfg["combustible"] = p.cfg["averias"] = True
    p.cfg["permitir_trucos"] = False
    p.cfg["horarios"] = "nada"
    p.cfg["confirmar_robo"] = False
    p.t_poblar = p.t_evento = p.t_policia = 1e9
    s = p.sis.rutinas_vehiculos
    s.datos.clear()
    s.actores.clear()
    s.coches.clear()
    p.plazas_activas.clear()
    p._poblar()  # El enganche de población crea la pareja, no el reloj ni el menú.
    assert len(s.datos) == 1
    r = next(iter(s.datos.values()))
    q, v = s.actores[r["id"]], s.coches[r["id"]]
    for otro in list(p.vehiculos):
        if otro is not v:
            p.quitar_vehiculo(otro)
    p.personas[:] = [q]
    assert v in p.vehiculos and v.plaza is not None and v.ocupado is False
    assert r["cuerpo"] == C.cuerpo(p, q)["id"] and r["necesidades_id"] == q.necesidades_id
    assert s.propietario(v) is r and q not in getattr(v, "pasajeros", ())
    return p, l, s, r, q, v


@contextmanager
def trazar_movimientos(p, q, r):
    """Conserva llamadas reales para que un fallo identifique al controlador."""
    llamadas, original = [], p._andar_hacia

    def caminar(actual, tx, ty, velocidad, dt):
        antes = actual.x, actual.y
        pila = traceback.extract_stack(limit=7)[:-1] if actual is q else []
        resultado = original(actual, tx, ty, velocidad, dt)
        if actual is q:
            s = p.sis.rutinas_vehiculos
            llamadas.append({"antes": antes, "despues": (q.x, q.y), "destino": (tx, ty),
                             "fase": r["fase"], "ruta": copy.deepcopy(r.get("ruta")),
                             "valido": RA.valido(r), "ligado": s._registro_actor(q) is r,
                             "maneja": s.maneja(q), "disponible": s._disponible(q),
                             "necesidades": copy.deepcopy(q.necesidades_npc),
                             "pila": [(f.name, f.lineno) for f in pila]})
            del llamadas[:-8]
        return resultado

    p._andar_hacia = caminar
    try:
        yield llamadas
    finally:
        p._andar_hacia = original


def hasta(robot, condicion, pasos=12000, diagnostico=None):
    for _ in range(pasos):
        robot.frames(1, dt=.05)
        if condicion():
            return
    pytest.fail("La ruta física no terminó: no se sustituyen recorridos por saltos. " + repr(diagnostico))


def conducir(robot, r):
    p = robot.p
    q = p.sis.rutinas_vehiculos.actores[r["id"]]
    with trazar_movimientos(p, q, r) as llamadas:
        hasta(robot, lambda: r["fase"] == "conducir", 1800, llamadas)


def reales(p, cuerpo):
    return [q for q in RA.actores(p) if (getattr(q, "ciclo_vida", {}) or {}).get("id") == cuerpo]


def test_poblacion_real_compra_y_reclama_el_mismo_coche_sin_reponer_dinero(robot):
    p, l, s, r, q, v = preparar(robot)
    dinero, cuerpo, coche = q.dinero, r["cuerpo"], r["vehiculo"]
    original = (v.x, v.y)
    conducir(robot, r)
    assert q not in p.personas and v.conductor is q and v.pasajeros == [q]
    litros = p.litros(v)
    robot.frames(40, dt=.05)
    assert math.dist((v.x, v.y), original) > 1 and p.litros(v) < litros
    assert (q.x, q.y) == (v.x, v.y) and p.j.veh is None
    hasta(robot, lambda: r["vueltas"] == 1)
    assert r["fase"] == "reposo" and q in p.personas and q not in v.pasajeros
    assert q.dinero == q.tr_bolsillo["dinero"] < dinero
    assert q.necesidades_compras >= 1 and q.hambre < 60
    assert q.ciclo_vida["id"] == cuerpo and v._rv_id == coche
    assert s.propietario(v) is r and v.plaza in p.plazas_activas
    assert len(reales(p, cuerpo)) == 1


def test_jugador_dentro_puede_caminar_y_comprar_mientras_dueno_llega_y_vuelve(robot):
    p, l, s, r, q, v = preparar(robot)
    conducir(robot, r)
    escena = abrir(robot, p, l)
    fuente = p.j.x, p.j.y, p.j.rumbo, p.j.veh, p.j.dinero
    inicio = v.x, v.y
    destino = escena.plano.mostrador["x"], escena.plano.mostrador["y"]
    caminar(robot, escena, destino)
    assert p.app.pila[-1] is escena and math.dist((v.x, v.y), inicio) > 0
    hasta(robot, lambda: q in escena.gente and q.necesidades_npc.get("pagado"))
    assert q.necesidades_compras == 1 and p.sis.interiores_fisicos.caja.esperando(q) is False
    pose = escena.xy, escena.rumbo
    hasta(robot, lambda: r["vueltas"] == 1)
    assert p.app.pila[-1] is escena and (escena.xy, escena.rumbo) == pose
    assert (p.j.x, p.j.y, p.j.rumbo, p.j.veh, p.j.dinero) == fuente
    assert v.conductor is None and q in p.personas and q not in v.pasajeros


@pytest.mark.parametrize("dentro", [False, True])
def test_mundo_cero_y_cuarto_aplican_un_solo_dt_a_coche_y_reloj(robot, dentro):
    p, l, s, r, q, v = preparar(robot)
    conducir(robot, r)
    if dentro:
        abrir(robot, p, l)
    p.cfg["permitir_trucos"] = True
    _poner(p, "velocidad_mundo")
    p.tru()["velocidad"] = 0
    antes = copy.deepcopy((v.x, v.y, v.vel, q.hambre, p.litros(v), p.reloj, r))
    robot.frames(20, dt=.05)
    assert (v.x, v.y, v.vel, q.hambre, p.litros(v), p.reloj, r) == antes
    observado = []
    mover = p.actualizar_vehiculos
    def registrar(dt, **kw):
        observado.append(dt)
        return mover(dt, **kw)
    p.actualizar_vehiculos = registrar
    p.tru()["velocidad"] = 25
    robot.frames(4, dt=.05)
    assert observado == pytest.approx([.0125] * 4)
    assert p.reloj - antes[5] == pytest.approx(.05 * p.ritmo_reloj())


@pytest.mark.parametrize("fase", ["reposo", "conducir", "compra"])
def test_guardado_custodia_unica_conserva_persona_coche_y_recursos(robot, fase):
    p, _, s, r, q, v = preparar(robot)
    if fase != "reposo":
        hasta(robot, lambda: r["fase"] == fase)
    q.tr_bolsillo["objetos"] = [{"tipo": "recuerdo", "nombre": "Postal", "personal": True}]
    v.litros = 3.25
    v.km = 12.75
    identidad, vehiculo = r["cuerpo"], r["vehiculo"]
    dinero, salud = q.dinero, q.salud
    d = json.loads(json.dumps(p.a_dict()))
    fila = d["jugador"]["rutinas_vehiculos"]["parejas"][r["id"]]
    assert fila["persona"]["cuerpo"]["tr_bolsillo"]["objetos"][0]["nombre"] == "Postal"
    assert not any(f.get("cuerpo", {}).get("ciclo_vida", {}).get("id") == identidad
                   for grupo in d["necesidades_npc"]["mapas"].values() for f in grupo)
    assert not any(f.get("realismo_vehiculo", {}).get("_rv_id") == vehiculo
                   for grupo in d.get("realismo_vehiculos", {}).values() for f in grupo.get("vehiculos", []))
    p.app.empezar_partida(d)
    p = p.app.partida
    s = p.sis.rutinas_vehiculos
    s.restaurar()
    q, v = s.actores[r["id"]], s.coches[r["id"]]
    assert len(reales(p, identidad)) == 1 and len([a for a in p.vehiculos if getattr(a, "_rv_id", None) == vehiculo]) == 1
    assert q.dinero == dinero and q.salud == salud and q.tr_bolsillo["objetos"][0]["nombre"] == "Postal"
    assert v.litros == pytest.approx(3.25) and v.km == pytest.approx(12.75)
    if fase == "conducir":
        assert v.conductor is q and v.pasajeros == [q] and q not in p.personas
    for _ in range(3):
        s.restaurar()
    assert len(reales(p, identidad)) == 1


@pytest.mark.parametrize("fallo", ["recibo", "cuerpo", "necesidades", "coche", "muerto"])
def test_guardado_con_identidad_invalida_no_recrea_actor_o_coche(robot, fallo):
    p, _, s, r, q, v = preparar(robot)
    d = json.loads(json.dumps(p.a_dict()))
    f = d["jugador"]["rutinas_vehiculos"]["parejas"][r["id"]]
    if fallo == "recibo":
        f["persona"]["rutina_propietario"]["recibo"] = "otro"
    elif fallo == "cuerpo":
        f["persona"]["cuerpo"]["ciclo_vida"]["id"] = "otro"
    elif fallo == "necesidades":
        f["persona"]["cuerpo"]["necesidades_id"] = "999999"
    elif fallo == "coche":
        f["coche"]["realismo_vehiculo"]["_rv_id"] = "otro"
    else:
        f["persona"]["cuerpo"]["ciclo_vida"]["muerto"] = True
        f["persona"]["muerto"] = True
    p.app.empezar_partida(d)
    p = p.app.partida
    p.sis.rutinas_vehiculos.restaurar()
    if fallo == "coche":
        assert not any(getattr(a, "_rv_id", None) == r["vehiculo"] for a in p.vehiculos)
    else:
        assert not reales(p, r["cuerpo"])


def test_posesion_a_pie_interrumpe_sin_otra_persona_ni_compra_y_carga_el_mismo_cuerpo(robot):
    p, _, s, r, q, v = preparar(robot)
    p.cfg["permitir_trucos"] = True
    assert p.sis.espiritu.desbloquear_1929() and p.sis.espiritu.entrar()
    _poner(p, "espiritu_poderes")
    assert p.sis.posesion.entrar(q)
    antes = copy.deepcopy((q.dinero, q.tr_bolsillo))
    robot.frames(25, dt=.05)
    assert PE.dirigido(p, q) and (q.dinero, q.tr_bolsillo) == antes
    d = json.loads(json.dumps(p.a_dict()))
    assert d["jugador"]["rutinas_vehiculos"]["parejas"][r["id"]]["persona"].get("externo") is not True
    p.app.empezar_partida(d)
    p = p.app.partida
    s = p.sis.rutinas_vehiculos
    s.restaurar()
    q = s.actores[r["id"]]
    assert PE.controlado(p, q) and len(reales(p, r["cuerpo"])) == 1
    assert (q.dinero, q.tr_bolsillo) == antes


def test_propietario_no_nucleo_puede_perder_coche_sin_reaparicion(robot):
    p, _, s, r, q, v = preparar(robot)
    conducir(robot, r)
    v.vel = 0
    p.j.x, p.j.y = v.x, v.y
    v.cerrado = False
    assert not s.protegido(v)
    p._subir(v, True)
    assert p.j.veh is v and q in p.personas and q not in v.pasajeros
    assert q.ciclo_vida["id"] == r["cuerpo"]
    robot.frames(3, dt=.05)
    assert v.conductor is None and len(reales(p, r["cuerpo"])) == 1
    d = json.loads(json.dumps(p.a_dict()))
    assert d["jugador"]["rutinas_vehiculos"]["parejas"][r["id"]]["coche"]["externo"] is True
    p.app.empezar_partida(d)
    p = p.app.partida
    p.sis.rutinas_vehiculos.restaurar()
    assert p.j.veh._rv_id == r["vehiculo"]
    assert len([a for a in p.vehiculos if getattr(a, "_rv_id", None) == r["vehiculo"]]) == 1


def test_miembro_conserva_coche_aparcado_ante_robo_conversion_y_dano_amistoso(robot):
    p, _, s, r, q, v = preparar(robot)
    q.ficha = {"confianza": 100}
    assert p.sis.nucleo.agregar(q)
    assert s.protegido(v)
    p.j.x, p.j.y = v.x, v.y
    v.cerrado = True
    antes = copy.deepcopy((v.salud, v.cerrado, v.plaza, q.tr_bolsillo, p.j.dinero, p.j.stats))
    p._entrar_salir()
    assert p.forzando is None and p.j.veh is None
    assert not trucos_robo.vehiculo(p, v, True)
    assert not trucos_contacto._detonar(p, v)
    p.cfg["permitir_trucos"] = True
    _poner(p, "convertir_vehiculo")
    S.anotar(p, v, "q")
    assert TC.solicitado(p) is v and not TC.valido(p, v)
    assert not VC.convert_target(p, v)[0]
    p.danar_vehiculo(v, 10, arma_jugador=True)
    p.danar_vehiculo(v, 10, autor=q, responsable=False)
    assert (v.salud, v.cerrado, v.plaza, q.tr_bolsillo, p.j.dinero, p.j.stats) == antes
    # El vehículo aparcado no hereda invulnerabilidad frente al entorno.
    p.danar_vehiculo(v, 7, responsable=False)
    assert v.salud == antes[0] - 7
    assert NS.entrar(p, q) and NS.reencarnar(p, q)
    assert r["cuerpo"] == q.ciclo_vida["id"] != r["cuerpo_inicial"]
    assert s.protegido(v) and NE.miembro(p, q)


def test_propietario_nucleo_no_puede_ser_robado_por_cuerpo_poseido_ordinario(robot):
    from pruebas.test_posesion_controles import _persona
    p, _, s, r, q, v = preparar(robot)
    q.ficha = {"confianza": 100}
    assert p.sis.nucleo.agregar(q)
    otro = _persona(p, "civil", q.x, q.y, "Otro conductor")
    p.cfg["permitir_trucos"] = True
    assert p.sis.espiritu.desbloquear_1929() and p.sis.espiritu.entrar()
    _poner(p, "espiritu_poderes")
    assert p.sis.posesion.entrar(otro)
    otro.x, otro.y = v.x, v.y
    v.cerrado = False
    antes = copy.deepcopy((r, v.salud, q.tr_bolsillo, _recursos(p)))
    assert not VA.entrar(p, otro, v)
    assert VA.vehiculo(p, otro) is None and PE.controlado(p, otro)
    assert (r, v.salud, q.tr_bolsillo, _recursos(p)) == antes


def test_fuera_de_linea_sin_simular_servidor_y_datos_editor_nativos(robot):
    p, _, s, r, q, v = preparar(robot)
    antes = copy.deepcopy((r, q.dinero, v.x, v.y, p.litros(v)))
    p.en_servidor = True
    s.poblar()
    s.paso(60, 1)
    assert (r, q.dinero, v.x, v.y, p.litros(v)) == antes
    datos = M.cargar_datos(con_mods=False)
    assert datos["rutinas_vehiculos"]
    mod = modelo.Mod.desde_crudo({"rutinas_vehiculos": datos["rutinas_vehiculos"]})
    errores, avisos = modelo.comprobar(mod, modelo.Catalogo())
    assert not errores, (errores, avisos)


def test_propietario_poseido_conduce_y_guarda_en_custodia_nativa_sin_copia(robot):
    p, _, s, r, q, v = preparar(robot)
    p.cfg["permitir_trucos"] = True
    assert p.sis.espiritu.desbloquear_1929() and p.sis.espiritu.entrar()
    _poner(p, "espiritu_poderes")
    assert p.sis.posesion.entrar(q)
    q.x, q.y = v.x, v.y
    v.cerrado = False
    assert VA.entrar(p, q, v)
    assert VA.vehiculo(p, q) is v
    d = json.loads(json.dumps(p.a_dict()))
    pareja = d["jugador"]["rutinas_vehiculos"]["parejas"][r["id"]]
    assert pareja["persona"]["externo"] and "cuerpo" not in pareja["persona"]
    assert pareja["coche"]["externo"] and "realismo_vehiculo" not in pareja["coche"]
    p.app.empezar_partida(d)
    p = p.app.partida
    p.sis.rutinas_vehiculos.restaurar()
    q = p.sis.rutinas_vehiculos.actores[r["id"]]
    v = VA.vehiculo(p, q)
    assert v is not None and v._rv_id == r["vehiculo"] and PE.controlado(p, q)
    assert len(reales(p, r["cuerpo"])) == 1 and v.pasajeros == [q]
    antes = q.dinero, copy.deepcopy(q.tr_bolsillo), getattr(q, "necesidades_compras", 0)
    robot.frames(10, dt=.05)
    assert (q.dinero, q.tr_bolsillo, getattr(q, "necesidades_compras", 0)) == antes


def test_gasolina_agotada_hace_caminar_al_dueno_sin_rellenar_coche(robot):
    p, _, s, r, q, v = preparar(robot)
    conducir(robot, r)
    v.litros = 0.
    robot.frames(2, dt=.05)
    assert r["fase"] == "sin_coche" and q in p.personas and q not in v.pasajeros
    assert p.litros(v) == 0 and v.conductor is None and v.motor_apagado
    assert q.necesidades_npc.get("fase") == "camino"
    assert q.necesidades_npc["lugar"] == "tienda_paco"
    hasta(robot, lambda: getattr(q, "necesidades_compras", 0) > 0)
    assert p.litros(v) == 0 and len(reales(p, r["cuerpo"])) == 1


def test_muerte_real_no_resucita_dueno_ni_reinicia_su_patrimonio(robot):
    p, _, s, r, q, v = preparar(robot)
    p.danar_persona(q, 10000)
    assert q.muerto
    d = json.loads(json.dumps(p.a_dict()))
    assert d["jugador"]["rutinas_vehiculos"]["parejas"][r["id"]]["persona"]["muerto"]
    p.app.empezar_partida(d)
    p = p.app.partida
    p.sis.rutinas_vehiculos.restaurar()
    assert not reales(p, r["cuerpo"])
    assert len([v for v in p.vehiculos if getattr(v, "_rv_id", None) == r["vehiculo"]]) == 1


def test_vista_poseida_fuera_del_mapa_usa_la_fila_nativa_y_no_clona_al_volver(robot):
    p, _, s, r, q, v = preparar(robot)
    origen, fuente = p.mundo.id, (p.j.x, p.j.y, p.j.rumbo)
    p.cfg["permitir_trucos"] = True
    assert p.sis.espiritu.desbloquear_1929() and p.sis.espiritu.entrar()
    _poner(p, "espiritu_poderes")
    assert p.sis.posesion.entrar(q)
    destino = next(m for m in p.mapas.values() if m.id != origen and m.tipo not in ("recinto", "interior", "mar")
                   and getattr(m, "epoca", None) == getattr(p.mundo, "epoca", None)
                   and p.mapa_jugable(m.id) and not p.sis.mundo_abierto.cerrada(m.id))
    assert p.sis.viaje_poseido.cambiar(q, destino, *destino.punto_libre(30, 30))
    assert p.mundo is destino and p.j.mapa == origen and (p.j.x, p.j.y, p.j.rumbo) == fuente
    d = json.loads(json.dumps(p.a_dict()))
    f = d["jugador"]["rutinas_vehiculos"]["parejas"][r["id"]]
    assert f["persona"]["externo"] and "cuerpo" not in f["persona"]
    filas = [f for f in d["necesidades_npc"]["mapas"].get(destino.id, [])
             if f.get("cuerpo", {}).get("ciclo_vida", {}).get("id") == r["cuerpo"]]
    assert len(filas) == 1
    assert not any(f.get("cuerpo", {}).get("ciclo_vida", {}).get("id") == r["cuerpo"]
                   for f in d["necesidades_npc"]["mapas"].get(origen, []))
    p.app.empezar_partida(d)
    p = p.app.partida
    assert p.mundo.id == destino.id and PE.activa(p)
    assert len(reales(p, r["cuerpo"])) == 1
    assert p.j.mapa == origen and (p.j.x, p.j.y, p.j.rumbo) == fuente
    s = p.sis.rutinas_vehiculos
    r = s.datos[r["id"]]
    q = PE.actor(p)
    assert s.actores[r["id"]] is q and s._registro_actor(q) is r
    bolsillo = copy.deepcopy(q.tr_bolsillo)
    dinero = q.dinero
    casa = p.mapas[origen]
    assert p.sis.viaje_poseido.cambiar(q, casa, *casa.punto_libre(*r["casa"]))
    assert s.actores[r["id"]] is q and s._registro_actor(q) is r
    assert len(reales(p, r["cuerpo"])) == 1 and (q.dinero, q.tr_bolsillo) == (dinero, bolsillo)
    assert p.j.mapa == origen and (p.j.x, p.j.y, p.j.rumbo) == fuente
    v = s.coches[r["id"]]
    assert s.propietario(v) is r and v._rv_id == r["vehiculo"]
    saldo = p.j.dinero
    assert p.sis.posesion.liberar()
    assert not PE.activa(p) and s.maneja(q)
    assert p.j.dinero == saldo + dinero and q.dinero == q.tr_bolsillo["dinero"] == 0
    robot.frames(5, dt=.05)
    assert s._registro_actor(q) is r and len(reales(p, r["cuerpo"])) == 1
    assert q.dinero == q.tr_bolsillo["dinero"] == 0  # No se inventa dinero para forzar otra compra.
    assert not getattr(q, "necesidades_compras", 0) and s.propietario(v) is r


@pytest.mark.parametrize("cambio", ["inactiva", "quitada"])
@pytest.mark.parametrize("primero_ia", [False, True])
def test_guardado_de_regreso_sin_definicion_cede_el_mismo_dueno_y_coche(robot, monkeypatch, cambio, primero_ia):
    p, _, s, r, q, v = preparar(robot)
    hasta(robot, lambda: r["fase"] == "volver_coche")
    identidad, coche = r["cuerpo"], r["vehiculo"]
    guardado = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(guardado)
    p = p.app.partida
    s = p.sis.rutinas_vehiculos
    r = s.datos[r["id"]]
    q, v = s.actores[r["id"]], s.coches[r["id"]]
    assert v.conductor is q and v.pasajeros == [q]
    antes = q.dinero, copy.deepcopy(q.tr_bolsillo), q.salud, p.litros(v), v.km, (v.x, v.y), r["vueltas"]
    definiciones = copy.deepcopy(p.datos["rutinas_vehiculos"])
    if cambio == "inactiva":
        next(d for d in definiciones if d["id"] == r["id"])["activo"] = False
    else:
        definiciones = [d for d in definiciones if d["id"] != r["id"]]
    monkeypatch.setitem(p.datos, "rutinas_vehiculos", definiciones)
    if primero_ia:
        p.actualizar_vehiculos(.05, vehiculos=[v])
    else:
        s.paso(.05 * p.ritmo_reloj(), .05)
    assert r["fase"] == "sin_coche" and v.conductor is None and not v.pasajeros
    assert q in p.personas and getattr(q, "veh", None) is None and v.motor_apagado
    assert (q.dinero, q.tr_bolsillo, q.salud, p.litros(v), v.km, (v.x, v.y), r["vueltas"]) == antes
    assert len(reales(p, identidad)) == 1 and v._rv_id == coche and s.propietario(v) is r
    assert not s.maneja(q)
    s.poblar()
    assert len(s.datos) == 1 and len(reales(p, identidad)) == 1


@pytest.mark.parametrize("presente", [False, True])
def test_dueno_nucleo_externo_reencarna_y_recupera_titulo_sin_copiar_custodia(robot, monkeypatch, presente):
    p, _, s, r, q, v = preparar(robot)
    q.ficha = {"confianza": 100}
    assert p.sis.nucleo.agregar(q)
    miembro = NE.ficha(p, q)["id"]
    bolsillo, original = copy.deepcopy(q.tr_bolsillo), r["cuerpo"]
    p.j.banda += 1
    f = p.banda_alta(q.nombre)
    q.tipo, q.de_banda, q.bid = "aliado", True, f["id"]
    assert NL.vincular(p, q) and NB.guardar_actor(p, q)
    s.guardar()
    assert r["persona"]["externo"] and "cuerpo" not in r["persona"]
    sistemas.despedir(p)
    guardado = json.loads(json.dumps(p.a_dict()))
    assert guardado["jugador"]["rutinas_vehiculos"]["parejas"][r["id"]]["persona"]["externo"]
    assert guardado["necesidades_npc"]["miembros"][str(f["id"])]["tipo"] == "aliado"
    p.app.empezar_partida(guardado)
    p = p.app.partida
    s = p.sis.rutinas_vehiculos
    r = s.datos[r["id"]]
    n = NE.miembros(p)[miembro]
    if presente:
        assert sistemas.llamar(p)[0] == 1
    anterior = copy.deepcopy(r)
    assert NS.entrar(p, n["vida"]) and NS.reencarnar(p, n["vida"])
    assert r["cuerpo"] == n["cuerpo"] != original
    assert r["persona"]["externo"] and r["persona"]["cuerpo_id"] == n["cuerpo"]
    assert "cuerpo" not in r["persona"]  # El rol de banda sigue siendo el único serializador.
    enlace = n["vinculos"][-1]
    for campo in ("recibo", "necesidades", "miembro"):
        copia = copy.deepcopy(anterior)
        if campo == "necesidades":
            copia["necesidades_id"] = "otra-persona"
            copia["persona"]["rutina_propietario"] = RA.prueba(copia)
        antes = copy.deepcopy(copia)
        assert not RA.cambio_externo(s, copia, "otro-miembro" if campo == "miembro" else miembro,
                                      n["cuerpo"], "falso" if campo == "recibo" else enlace["recibo"], "fisica")
        assert copia == antes
    assert p.banda_echar(f["id"])
    N.restaurar(p)
    s.restaurar()
    q, v = s.actores[r["id"]], s.coches[r["id"]]
    assert q.ciclo_vida is n["vida"] and q.necesidades_id == r["necesidades_id"]
    assert not getattr(q, "de_banda", False) and q.tr_bolsillo == bolsillo and s._registro_actor(q) is r
    assert s.protegido(v) and s.propietario(v) is r and len(reales(p, n["cuerpo"])) == 1
    assert not reales(p, original)
    final = json.loads(json.dumps(p.a_dict()))
    fila = final["jugador"]["rutinas_vehiculos"]["parejas"][r["id"]]["persona"]
    assert fila.get("externo") and fila["cuerpo_id"] == n["cuerpo"] and "cuerpo" not in fila
    assert sum(f.get("cuerpo", {}).get("ciclo_vida", {}).get("id") == n["cuerpo"]
               for grupo in final["necesidades_npc"]["mapas"].values() for f in grupo) == 1
    p.app.empezar_partida(final)
    p = p.app.partida
    s = p.sis.rutinas_vehiculos
    s.restaurar()
    r = s.datos[r["id"]]
    q, v = s.actores[r["id"]], s.coches[r["id"]]
    assert q.tipo == "aliado" and q.tr_bolsillo == bolsillo and len(reales(p, r["cuerpo"])) == 1
    assert s.protegido(v) and not s.maneja(q) and not s.guarda_actor(q)
    xy = q.x, q.y
    s.paso(1., .05)
    assert (q.x, q.y) == xy  # La ruta no mueve al antiguo compañero por segunda vez.
    llamadas, aliado = [], p.actualizar_aliado
    def seguir(actual, dt):
        if actual is q:
            llamadas.append(actual)
        return aliado(actual, dt)
    monkeypatch.setattr(p, "actualizar_aliado", seguir)
    robot.frames(1, dt=.05)
    assert llamadas == [q] and len(reales(p, r["cuerpo"])) == 1


@pytest.mark.parametrize("fase", ["al_coche", "conducir"])
@pytest.mark.parametrize("efecto", ["somnifero", "aturdidora", "ko", "reducido", "rehen"])
def test_dueno_incapacitado_no_caminar_ni_conducir_antes_del_turno_nativo(robot, fase, efecto):
    p, _, s, r, q, v = preparar(robot)
    hasta(robot, lambda: r["fase"] == fase)
    v.vel = v.vel_obj = 0.  # Sin inercia previa: se prueba la aceleración, no un frenazo ficticio.
    if efecto in ("somnifero", "aturdidora"):
        arma = next(k for k in p.armas_d if EE.especial(p, k) == efecto)
        assert EE.estallar(p, {"arma": arma, "x": q.x, "y": q.y, "jugador": False})
        assert EE.incapacitado(p, q)
    elif efecto == "ko":
        q.ko = 10.
    else:
        setattr(q, efecto, True)
    antes = (q.x, q.y), (v.x, v.y), q.dinero, copy.deepcopy(q.tr_bolsillo)
    assert not s._disponible(q)
    with trazar_movimientos(p, q, r) as llamadas:
        robot.frames(6, dt=.05)
    assert ((q.x, q.y), (v.x, v.y), q.dinero, q.tr_bolsillo) == antes, llamadas
    assert r["fase"] == fase and v.vel == 0 and not getattr(q, "necesidades_compras", 0)
    if fase == "conducir":
        assert v.conductor is q and v.pasajeros == [q] and q not in p.personas
    else:
        assert q in p.personas and not getattr(v, "pasajeros", ())
