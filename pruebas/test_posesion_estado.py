"""Equipo canónico, callbacks y datos nativos de la posesión."""
import copy

from editor import modelo
from juego import ciclo_vida as C, inventario_npc as I, posesion_estado as PE
from juego.menus import Menu, Opcion
from pruebas.test_182_trucos import _enemigo
from pruebas.test_espiritu_acciones import preparar


def host(p):
    q = _enemigo(p, p.j.x + 2, p.j.y)
    C.cuerpo(p, q)["edad_dias"] = 30 * C.ANIO
    q.dinero = 37
    q.tr_bolsillo = {"dinero": 37, "objetos": [], "municion": 3}
    return q


def test_callback_previo_no_revive_despues_de_liberar(robot):
    p = preparar(robot, True)
    q = host(p)
    llamadas = []
    menu = Menu(p.app, "Acción previa", [Opcion("Actuar", lambda: llamadas.append(1))])
    accion = menu.opciones[0].accion
    antes = PE.firma(p)
    assert p.sis.posesion.entrar(q)
    assert PE.firma(p) != antes
    accion()
    assert llamadas == []
    assert p.sis.posesion.liberar()
    accion()
    assert llamadas == []


def test_bolsillo_no_se_rellena_al_poseer_otra_vez(robot):
    p = preparar(robot, True)
    q = host(p)
    dinero = p.j.dinero
    assert p.sis.posesion.entrar(q)
    bolsillo = q.tr_bolsillo
    assert I.pagar(p, q, 12)
    assert I.gastar(p, q, p.armas_d["pistola"])
    assert p.sis.posesion.liberar()
    assert q.dinero == bolsillo["dinero"] == 0
    assert bolsillo["municion"] == 0 and p.j.dinero == dinero + 25
    assert bolsillo["transferencias_espiritu"] == 1
    assert p.sis.posesion.entrar(q)
    assert q.tr_bolsillo is bolsillo and bolsillo["municion"] == 0
    assert q.dinero == 0 and p.j.dinero == dinero + 25
    assert p.sis.posesion.liberar()
    assert bolsillo["transferencias_espiritu"] == 1


def test_dano_y_muerte_no_aplican_premios_de_reencarnacion(robot):
    p = preparar(robot, True)
    q = host(p)
    alma = copy.deepcopy(p.j.comunidad.alma)
    efectivo = p.j.dinero
    assert p.sis.posesion.entrar(q)
    assert not p.sis.espiritu.reencarnar()
    p.danar_jugador(1000, "prueba")
    assert q.muerto
    assert p.sis.posesion.activa()
    p.sis.posesion.vigilar()
    assert not p.sis.posesion.activa()
    assert p.j.comunidad.alma == alma
    dinero = [o for o in p.objetos if o.tipo == "dinero" and o.valor == 37]
    assert dinero == [] and p.j.dinero == efectivo + 37
    p.herir_por_otro(q, 1000, None)
    p.sis.posesion.vigilar()
    assert not [o for o in p.objetos if o.tipo == "dinero" and o.valor == 37]
    assert p.j.dinero == efectivo + 37
    assert q.tr_bolsillo["transferencias_espiritu"] == 1


def test_cambio_de_identidad_del_mismo_objeto_invalida_control(robot):
    p = preparar(robot, True)
    q = host(p)
    assert p.sis.posesion.entrar(q)
    q.ciclo_vida = C.nuevo_cuerpo(p, 35)
    p.sis.posesion.vigilar()
    assert not p.sis.posesion.activa()


def test_posesion_es_estado_serializable_sin_copia_del_npc(robot):
    p = preparar(robot, True)
    q = host(p)
    assert p.sis.posesion.entrar(q)
    guardado = p.j.posesion.a_dict()["posesion_datos"]
    assert guardado["cuerpo"] == C.cuerpo(p, q)["id"]
    assert guardado["alma_cuerpo"] == C.cuerpo(p)["id"]
    assert not {"salud", "dinero", "armas", "objetos", "persona"} & set(guardado)


def test_datos_posesion_pasan_editor(robot):
    p = preparar(robot, True)
    assert p.datos["posesion"]
    mod = modelo.Mod.desde_crudo({"posesion": p.datos["posesion"]})
    errores, avisos = modelo.comprobar(mod, modelo.Catalogo())
    assert not errores, (errores, avisos)


def test_robo_previo_no_materializa_municion(robot):
    p = preparar(robot, True)
    q = host(p)
    q.tr_robo_tomado = True
    q.arma = None
    q.dinero = 0
    del q.tr_bolsillo
    b = I.preparar(p, q)
    assert b["dinero"] == b["municion"] == 0 and b["objetos"] == []
    assert not I.transferir(p, q)


def test_nueva_partida_restaura_solo_despues_de_activar_app(robot):
    from juego.partida import Partida
    p = preparar(robot, True)
    q = host(p)
    assert p.sis.posesion.entrar(q)
    cuerpo, necesidad = C.cuerpo(p, q)["id"], q.necesidades_id
    guardado = copy.deepcopy(p.a_dict())
    nueva = Partida(p.app, guardado=guardado)
    assert p.app.partida is p
    assert nueva.j.posesion.datos.get("fase") == "activa"
    assert not nueva.sis.posesion.restaurar()
    assert nueva.j.posesion.datos.get("fase") == "activa"
    p.app.partida = nueva
    p.app.pila[:] = [nueva]
    nueva.intro_pendiente = False
    nueva.al_entrar()
    nueva.sis.posesion.vigilar()
    actor = nueva.sis.posesion.actor()
    assert actor is not None and actor is not q
    assert actor in nueva.personas
    assert C.cuerpo(nueva, actor)["id"] == cuerpo and actor.necesidades_id == necesidad
    assert actor.tr_bolsillo["municion"] == 3 and actor.dinero == 37
    assert len([x for x in nueva.personas if C.cuerpo(nueva, x)["id"] == cuerpo]) == 1


def test_relojes_y_conflictos_globales_no_prestan_trucos_personales(robot):
    from juego import trucos as T
    p = preparar(robot, True)
    q = host(p)
    elegidos = ["velocidad_mundo", "dia_marmota", "enemigos_priorizan_policia",
                "municion_infinita", "alcance_mapa", "invencible", "pasos_manuales_libres"]
    p.j.trucos["activos"].extend(elegidos)
    p.j.trucos["velocidad"] = 0
    assert p.sis.posesion.entrar(q)
    for ident in elegidos:
        assert p.truco(ident) is (ident in T.TRUCOS_MUNDO)
    objetivo = host(p)
    objetivo.x, objetivo.y = q.x + 1, q.y
    p.objetivo = objetivo
    salud, municion = objetivo.salud, q.tr_bolsillo["municion"]
    p.atacar()
    assert objetivo.salud == salud and q.tr_bolsillo["municion"] == municion
    assert p.sis.posesion.liberar()
    assert all(p.truco(ident) for ident in elegidos)
