"""Núcleo real: consentimiento, daño, patrimonio y carga, sin actores de sustitución."""
import copy
import json

import pytest

from juego import ciclo_vida as C, nucleo_estado as NE, necesidades_npc as N
from juego import trucos_robo, target_conversion, equipo_especial as EE, inventario_npc as IN, seleccion_robo
from juego import estres_personas as EP, mundo_compartido as MC
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner, _elegir, _cerrar


def partida(robot, **cfg):
    p = _partida(robot, vida_realista=True, horarios="apagado", fuego_amigo=True, **cfg)
    p.app.pila[:] = [p]
    p.mision = p.trabajo = None
    C.cuerpo(p)
    return p


def persona(p, tipo="civil", confianza=100, nombre="Persona del núcleo"):
    q = Persona(tipo, *p.pos(), nombre)
    q.ficha = {"confianza": confianza}
    q.dinero = 73
    q.arma = "pistola"
    q.tr_bolsillo = {"dinero": 73, "objetos": [], "municion": 4, "control_finito": True}
    p.personas.append(q)
    return q


def miembro(p, **cfg):
    q = persona(p, **cfg)
    assert p.sis.nucleo.agregar(q)
    return q


def test_consentimiento_identidad_no_nombre_y_no_jugador(robot):
    p = partida(robot)
    a = persona(p, confianza=99)
    b = persona(p, nombre=a.nombre)
    assert not p.sis.nucleo.agregar(a)
    assert p.sis.nucleo.agregar(b)
    assert not NE.miembro(p, a) and NE.miembro(p, b)
    assert not p.sis.nucleo._registrar(C.cuerpo(p), p.j.nombre)
    a.ficha["confianza"] = 100
    assert p.sis.nucleo.agregar(a)
    assert len(NE.miembros(p)) == 2
    p.cfg["permitir_trucos"] = False
    assert NE.miembro(p, a) and NE.miembro(p, b)
    p.en_servidor = True
    assert not NE.miembro(p, a) and not p.sis.nucleo.agregar(a)


def test_menu_nativo_invita_y_rechaza_callback_de_actor_retirado(robot):
    p = partida(robot)
    q = persona(p)
    p.objetivo = q
    p.sis.nucleo.menu()
    _elegir(robot, "Invitar al núcleo a la persona seleccionada")
    assert NE.miembro(p, q)
    _cerrar(robot)
    otro = persona(p)
    p.objetivo = otro
    p.sis.nucleo.menu()
    m = p.app.pila[-1]
    accion = m.opciones[0].accion
    p.personas.remove(otro)
    accion()
    assert not NE.miembro(p, otro)
    assert len(NE.miembros(p)) == 1


@pytest.mark.parametrize("ruta", ["jugador", "npc", "aliado"])
def test_dano_mutuo_no_causa_heridas_robo_delitos_ni_baja(robot, ruta):
    p = partida(robot)
    a = miembro(p, tipo="aliado" if ruta == "aliado" else "civil")
    b = miembro(p, nombre="Otro miembro")
    _poner(p, "robar_agresores", "eliminar_al_contacto", "espiritu_letal")
    a.agresor = True
    antes = (a.salud, a.arma, copy.deepcopy(a.tr_bolsillo), p.j.dinero,
             copy.deepcopy(p.j.stats), p.j.estrellas, len(p.objetos), getattr(a, "agravios", 0))
    if ruta == "jugador":
        p.danar_persona(a, 10000)
    elif ruta == "npc":
        p.herir_por_otro(a, 10000, b)
    else:
        p.herir_amigo(a, 10000)
    despues = (a.salud, a.arma, a.tr_bolsillo, p.j.dinero, p.j.stats,
               p.j.estrellas, len(p.objetos), getattr(a, "agravios", 0))
    assert despues == antes and not a.muerto
    salud = p.j.salud
    p.danar_jugador(10000, (a.x, a.y), atacante=a)
    assert p.j.salud == salud


def test_proteccion_no_protege_homonimo_y_apagar_truco_restaura_dano_ajeno(robot):
    p = partida(robot)
    core = miembro(p)
    ordinary = persona(p, nombre=core.nombre, confianza=0)
    enemy = persona(p, tipo="enemigo", confianza=0, nombre="Agresor")
    _poner(p, "invencible")
    p.herir_por_otro(core, 7, enemy)
    p.herir_por_otro(ordinary, 7, enemy)
    assert core.salud == 50 and ordinary.salud == 43
    p.truco_alternar("invencible")
    p.herir_por_otro(core, 7, enemy)
    assert core.salud == 43
    p.danar_persona(core, 7)
    assert core.salud == 43


def test_patrimonio_no_se_roba_convierte_desarma_o_suelta_al_morir(robot, monkeypatch):
    p = partida(robot)
    q = miembro(p, tipo="enemigo")
    _poner(p, "convertir_vehiculo")
    p.objetivo = q
    seleccion_robo.anotar(p, q, "q")
    assert target_conversion.solicitado(p) is q
    assert not target_conversion.valido(p, q)
    antes = (q.dinero, q.arma, copy.deepcopy(q.tr_bolsillo), p.j.dinero, len(p.objetos))
    assert not trucos_robo._tomar(p, q, manual=True)
    assert not target_conversion.convertir(p)[0]
    assert not IN.transferir(p, q)
    monkeypatch.setattr(p.sis.desarme, "objetivo", lambda: q)
    assert p.sis.desarme.intentar()
    q.muerto = True
    C._botin(p, q, C.cuerpo(p, q))
    assert p.soltar_botin(q) is None
    assert (q.dinero, q.arma, q.tr_bolsillo, p.j.dinero, len(p.objetos)) == antes
    assert not getattr(q, "tr_robo_tomado", False)
    assert NE.ficha(p, q)["patrimonio"]["tr_bolsillo"]["municion"] == 4


def test_atraco_nativo_tampoco_toma_bienes_del_nucleo(robot):
    p = partida(robot)
    q = miembro(p)
    p.dar_arma("pistola", 12)
    p.j.arma = "pistola"
    dinero = p.j.dinero
    p.atracar_peaton()
    assert p.j.dinero == dinero and q.dinero == 73 and not getattr(q, "atracado", False)
    assert q.tr_bolsillo["municion"] == 4


def test_granada_mutua_no_duerme_ni_crea_prueba_de_delito(robot):
    p = partida(robot)
    a = miembro(p)
    b = miembro(p, nombre="Otro miembro")
    token = EE.fuente_id(a)
    antes = (copy.deepcopy(EE.estado(b)), p.j.estrellas, p.j.salud)
    EE._afectar(p, {"tipo": "somnifero", "x": a.x, "y": a.y, "z": 0,
                   "radio": 8, "autor_id": token, "jugador": False}, 1)
    assert EE.estado(b) == antes[0] and p.j.estrellas == antes[1] and p.j.salud == antes[2]
    assert not EE.incapacitado(p, b) and not EE.incapacitado(p, p.j)


def test_compartir_necesidades_inmunidad_y_municion_usa_reglas_reales(robot):
    p = partida(robot)
    a = miembro(p)
    b = persona(p, confianza=0)
    _poner(p, "sin_necesidades", "sin_suciedad", "inmunidad_enfermedades", "municion_infinita")
    for q in (a, b):
        q.tag = "prueba_necesidades"
        q.hambre = q.sed = q.sueno = q.suciedad = 70
    N.avanzar(p, 20, catchup=True)
    assert a.hambre == a.sed == a.sueno == a.suciedad == 0
    assert b.hambre >= 70 and b.sed >= 70 and b.suciedad > 70
    assert not C.infectar(p, a, grave=True) and C.infectar(p, b, grave=True)
    a.tr_bolsillo["municion"] = b.tr_bolsillo["municion"] = 0
    assert IN.gastar(p, a, p.armas_d["pistola"])
    assert not IN.gastar(p, b, p.armas_d["pistola"])
    p.truco_alternar("municion_infinita")
    assert not IN.gastar(p, a, p.armas_d["pistola"])


def test_religar_valida_antes_de_mutar_no_concede_poderes_al_cuerpo_archivado(robot):
    p = partida(robot)
    q = miembro(p)
    r = NE.ficha(p, q)
    vida, anterior = q.ciclo_vida, r["cuerpo"]
    nuevo = C.nuevo_cuerpo(p, 18)
    copia = copy.deepcopy(r)
    assert not p.sis.nucleo.religar(r["id"], "otra persona", nuevo, "recibo")
    assert r == copia and q.ciclo_vida is vida
    assert p.sis.nucleo.religar(r["id"], anterior, nuevo, "recibo")
    assert q.ciclo_vida is vida and vida["id"] == nuevo["id"] and NE.miembro(p, q)
    assert not NE.miembro(p, {"id": anterior}) and NE.estate(p, {"id": anterior})
    assert p.sis.nucleo.religar(r["id"], anterior, nuevo, "recibo")
    assert len(r["vinculos"]) == 1
    retirado = persona(p, nombre=q.nombre)
    retirado.ciclo_vida = dict(copia["vida"])
    assert not p.sis.nucleo.agregar(retirado)
    assert r["cuerpo"] == nuevo["id"] and len(r["vinculos"]) == 1
    assert not p.sis.nucleo.religar(r["id"], anterior, C.nuevo_cuerpo(p), "recibo")


def test_guardado_real_restaura_un_actor_y_lealtad_con_mismo_patrimonio(robot):
    p = partida(robot)
    q = miembro(p, tipo="enemigo")
    ident, needs = C.cuerpo(p, q)["id"], q.necesidades_id
    datos = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(datos)
    nuevo = p.app.partida
    actores = [a for a in N.actores(nuevo) if getattr(a, "necesidades_id", None) == needs]
    assert len(actores) == 1
    actor = actores[0]
    assert NE.miembro(nuevo, actor) and C.cuerpo(nuevo, actor)["id"] == ident
    assert actor.tr_bolsillo == q.tr_bolsillo and actor.dinero == 73
    assert MC.capturar(nuevo.j)["nucleo_leal"]["miembros"][ident]["lealtad"] == 100


@pytest.mark.parametrize("genero,pareja", [("m", "h"), ("h", "m")])
def test_ancestro_historico_invita_pareja_exacta_no_al_jugador(robot, genero, pareja):
    from pruebas.test_historica import partida as crear, pasado, ir
    from juego import familia_historica as F
    p = crear(robot)
    p.j.genero = genero
    s = pasado(p)
    pid = F.datos(s)["pareja"]
    assert p.persona_social(pid)["genero"] == pareja
    p.j.relaciones[pid]["afinidad"] = 100
    jugador_id = C.cuerpo(p)["id"]
    assert p.sis.nucleo.agregar_social(pid)
    assert NE.contacto(p, pid) is not None and NE.ficha(p, p.j) is None
    assert not p.sis.nucleo._registrar(C.cuerpo(p), p.j.nombre)
    ident = NE.contacto(p, pid)["id"]
    assert ident != jugador_id
    ir(p, "casa_abuela")
    assert ident in NE.miembros(p)
    pasado(p)
    assert NE.contacto(p, pid)["id"] == ident


def test_bendicion_primera_visita_mejora_capacidades_reales_y_segunda_es_ilimitada(robot):
    p = partida(robot)
    q = miembro(p)
    _poner(p, "espiritu_poderes")
    q.salud = 20
    q.punteria = .25
    q.hambre = q.sed = q.sueno = q.suciedad = 90
    q.control_actor = {"aliento": 7}
    EP.estado(p, q)["estres"] = 60
    bienes = q.dinero, q.arma, copy.deepcopy(q.tr_bolsillo)
    assert p.sis.nucleo.bendecir(q)
    r = NE.ficha(p, q)
    assert r["bendicion"] and r["visitas_espiritu"] == 1 and not r["ilimitado"]
    assert q.salud >= N.salud_referencia(p, q) and q.punteria == 1
    assert q.hambre == q.sed == q.sueno == q.suciedad == 0
    assert q.control_actor["aliento"] == 100 and EP.estado(p, q)["estres"] == 0
    assert (q.dinero, q.arma, q.tr_bolsillo) == bienes
    assert p.sis.nucleo.bendecir(q)
    assert r["ilimitado"] is True and NE.ilimitado(p, q)
    assert N.paso_total(p, q) == N.punteria_total(p, q) == 1
    json.dumps(p.a_dict(), allow_nan=False)


def test_disparos_y_botin_ordinarios_siguen_consumo_finito(robot, monkeypatch):
    from juego import trucos_conflictos as TC, botin_caidos
    p = partida(robot)
    a = persona(p, tipo="enemigo", confianza=0, nombre="Atacante ordinario")
    b = persona(p, tipo="enemigo", confianza=0, nombre="Víctima ordinaria")
    a.tr_bolsillo["municion"] = 0
    salud = b.salud
    TC.combatir(p, a, b, 1)
    assert b.salud == salud and a.tr_bolsillo["municion"] == 0
    a.muerto = True
    antes = len(p.objetos)
    assert botin_caidos.ajeno(p, a, None)
    assert a.tr_bolsillo["dinero"] == 0 and a.arma is None
    dinero = [o for o in p.objetos[antes:] if o.tipo == "dinero"]
    assert len(dinero) == 1 and dinero[0].valor == 73
    cantidad = len(p.objetos)
    assert not botin_caidos.ajeno(p, a, None)
    assert len(p.objetos) == cantidad
