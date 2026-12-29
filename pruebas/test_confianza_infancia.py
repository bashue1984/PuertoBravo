"""La confianza del prólogo con prisión se gana con actividades ya realizadas."""
import copy

from juego import ciclo_vida as C, familia_cuidados, infancia_familia as F, infancia_rutina as R
from juego import nucleo_estado as NE, plan_prision
from pruebas.test_afecto_cotidiano import afectos, familia as miembros
from pruebas.test_cesta_familiar import _confianza
from pruebas.test_infancia_compras import abrir, familia, producto
from pruebas.test_infancia_integracion import elegir, nueva
from pruebas.test_plan_infancia import clase


def inicio(p):
    s = p.sis.infancia
    s.datos["inicio_prision"] = True
    R.activar(s)
    R.estado(s)["acciones"] = ["alimentacion"]
    p.app.pila[-1].refrescar(False)
    return s


def test_cien_comidas_desde_el_nacimiento_sin_terminar_turno(robot):
    robot.app.empezar_partida(None, infancia="prision")
    p = robot.app.partida
    s = p.sis.infancia
    assert s.datos["inicio_prision"]
    p.j.dinero = 0
    assert s.edad == 0 and not p.j.despensa.get(s.datos["hogar"])
    menu = p.app.pila[-1]
    for n in range(1, 102):
        elegir(p.app, "Comer y beber con tu familia")
        assert _confianza(p) == afectos(p) == [min(n, 100)] * 3
        assert len(NE.miembros(p)) == (3 if n >= 100 else 0)
    assert 0 <= s.edad < 1 and s.datos["dias_cuidados"] == 0 and not s.avanzando
    assert p.j.dinero == 0 and p.app.pila[-1] is menu
    menu.familia()
    assert p.app.pila[-1].opciones[0].texto.count("Confianza: 100 de 100.") == 3
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = p.app.partida
    assert _confianza(q) == afectos(q) == [100] * 3 and q.sis.infancia.datos["inicio_prision"]
    assert len(NE.miembros(q)) == 3
    for f in miembros(q):
        assert NE.ficha(q, f)["familia"] == f["id"] and NE.ficha(q, f)["desde"] <= p.dia


def test_solo_asistencia_o_deberes_registrados_dan_confianza(robot):
    p = clase(robot, 8)
    s = inicio(p)
    assert s.realizar("deberes", acierto=False)["practica"]
    assert not s.realizar("colegio", confirmar=lambda: False)["ok"]
    assert _confianza(p) == [0] * 3
    assert s.realizar("colegio")["ok"] and _confianza(p) == [1] * 3
    assert s.realizar("primaria_casa")["ok"] and s.datos["asistencias"] == 1
    assert s.realizar("deberes")["ok"] and s.realizar("deberes")["practica"]
    assert _confianza(p) == [2] * 3 and s.datos["tareas"] == 1
    assert s.avanzar(1440 - p.reloj)
    assert s.realizar("colegio")["practica"] and s.datos["asistencias"] == 2
    assert _confianza(p) == [3] * 3


def test_cuidados_automaticos_y_asistencia_sin_repetir_al_cargar(robot):
    p = clase(robot, 7)
    s = inicio(p)
    R.estado(s)["acciones"] = ["colegio", "deberes"]
    assert plan_prision.programar(s)
    a = s.datos["avance"]
    plan_prision._actividades(s, a, set(R.seleccion(s)))
    assert _confianza(p) == [2] * 3 and s.datos["asistencias"] == s.datos["tareas"] == 1
    minutos = 1440 - p.reloj
    assert s._avanzar_reloj(minutos, cuidado=True, avance=a) == minutos
    assert _confianza(p) == [4] * 3 and s.datos["asistencias"] == 2
    assert s.cancelar_avance()
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = p.app.partida
    q.sis.infancia._rutina()
    assert _confianza(q) == [4] * 3
    R.estado(q.sis.infancia)["acciones"] = []
    assert q.sis.infancia._avanzar_reloj(1440, cuidado=True) == 1440
    assert _confianza(q) == [5] * 3


def test_una_sola_vez_por_familiar_presente_y_vivo(robot):
    p = nueva(robot)
    s = inicio(p)
    madre, padre, tutora = miembros(p)
    madre["cuerpo"]["muerto"] = True
    padre["traslado"] = {"destino": "hospital"}
    s.datos["familia_ids"].append(tutora["id"])
    assert not s.realizar("alimentacion", confirmar=lambda: False)["ok"]
    assert s.realizar("alimentacion", acierto=False)["practica"]
    assert s.realizar("descanso")["ok"] and _confianza(p) == [0] * 4
    assert s.realizar("alimentacion")["ok"] and _confianza(p) == [0, 0, 1, 1]


def test_aportaciones_de_compra_y_comida_se_suman_por_separado(familia):
    p = familia
    s = inicio(p)
    producto(p, abrir(p), "pan").accion()
    assert _confianza(p) == [1] * 3
    compra = producto(p, abrir(p), "pan")
    compra.varios(4)
    compra.varios(4)
    assert _confianza(p) == [5] * 3 and p._total(p.despensa(F._hogar(s))) == 5
    assert s.realizar("alimentacion")["raciones_casa"] == 4
    assert _confianza(p) == [6] * 3


def test_quien_llega_mas_tarde_comparte_cada_dia_y_entra_en_el_nucleo(robot):
    p = clase(robot, 16)
    s = inicio(p)
    assert s._avanzar_reloj(100 * 1440, cuidado=True) == 100 * 1440
    assert len(NE.miembros(p)) == 3 and _confianza(p) == [100] * 3
    reciente = familia_cuidados._crear(p, "Luz", 35, F._hogar(s), [], "infancia")
    assert not NE.miembro(p, reciente)
    assert s.realizar("amistad")["ok"]
    amistad = p.sis.amistad_infancia.registro_actual()
    assert amistad and not NE.miembro(p, amistad)
    assert s._avanzar_reloj(99 * 1440, cuidado=True) == 99 * 1440
    assert reciente["afecto"] == reciente["confianza"] == 99
    assert not NE.miembro(p, reciente)
    assert s._avanzar_reloj(1440, cuidado=True) == 1440
    assert reciente["afecto"] == 100 and NE.ficha(p, reciente)["familia"] == reciente["id"]
    pid = s.datos["amistad_persona"]["id"]
    assert amistad["afecto"] == 100 and NE.ficha(p, amistad)["social"] == pid
    assert pid not in p.j.relaciones and len(NE.miembros(p)) == 5
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = p.app.partida
    visita = q.sis.amistad_infancia.registro_actual()
    assert NE.ficha(q, visita)["social"] == pid and pid not in q.j.relaciones
    assert NE.miembro(q, C.estado(q)["familia"][reciente["id"]]) and len(NE.miembros(q)) == 5


def test_ultima_comida_antes_de_los_dieciocho_y_sin_altas_indebidas(robot):
    p = clase(robot, 17)
    s = inicio(p)
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO - 1
    madre, padre, tutora = miembros(p)
    madre["afecto"] = 99
    padre.update(muerto=True, afecto=100)
    tutora.update(confianza=99)
    assert s._avanzar_reloj(1440, cuidado=True) == 1440
    assert s.datos["fase"] == "transicion"
    assert madre["afecto"] == tutora["confianza"] == 100
    assert NE.miembro(p, madre) and NE.miembro(p, tutora) and not NE.miembro(p, padre)


def test_partida_sin_inicio_de_prision_conserva_sus_reglas(robot):
    p = nueva(robot)
    for f in miembros(p):
        f["afecto"] = 99
    assert p.sis.infancia.realizar("alimentacion")["ok"]
    assert _confianza(p) == [0] * 3 and afectos(p) == [100] * 3 and not NE.miembros(p)
