"""Elecciones infantiles reales: identidad, calendario, resultados y guardado."""
import copy

import pytest

from juego import ciclo_vida as C, herencia_personaje as H, infancia_diario as D, i18n
from test_infancia_integracion import nueva
from pruebas.test_herencia_personaje import archivos, hijo, perfil, elegir


def preparar(robot, edad=10):
    p = nueva(robot)
    C.cuerpo(p)["edad_dias"] = edad * C.ANIO
    p.cfg["horarios"] = "apagado"
    p.reloj = 8 * 60
    return p


def entradas(p):
    return D.entradas(p.j.infancia.datos, C.cuerpo(p)["id"])


@pytest.mark.parametrize("actividad,tipo", [
    ("colegio", "escuela"), ("primaria_casa", "escuela"), ("deberes", "tarea"),
    ("parque", "juego"), ("parque_infantil", "juego"), ("juego_familia", "juego"),
    ("faltar_clase", "ausencia"), ("nota_clase", "nota"), ("amistad", "amistad"),
])
def test_eleccion_real_conserva_identidad_edad_fecha_y_duracion(robot, actividad, tipo):
    p = preparar(robot, edad=14 if actividad == "nota_clase" else 10)
    cuerpo = C.cuerpo(p)
    comienzo = {"dia": p.dia, "minuto": p.reloj, "edad_dias": cuerpo["edad_dias"]}
    resultado = p.sis.infancia.realizar(actividad)
    assert resultado["ok"] and not resultado["practica"]
    filas = entradas(p)
    assert len(filas) == 1
    fila = filas[0]
    assert (fila["persona"], fila["actividad"], fila["tipo"], fila["resultado"]) == (
        cuerpo["id"], actividad, tipo, "completada")
    assert fila["primera"] == fila["ultima"] == comienzo
    assert fila["fin"] == {"dia": p.dia, "minuto": p.reloj, "edad_dias": cuerpo["edad_dias"]}
    assert fila["veces"] == 1 and fila["minutos"] == resultado["minutos"]
    assert p.reloj == comienzo["minuto"] + resultado["minutos"]


def test_fallo_repeticion_y_acierto_se_distinguen_sin_duplicar_premios(robot):
    p = preparar(robot)
    p.j.hab["punteria"] = 0
    assert p.sis.infancia.realizar("laser_tag", acierto=False)["practica"]
    assert p.sis.infancia.realizar("laser_tag")["premios"] == 4
    assert p.sis.infancia.realizar("laser_tag")["practica"]
    assert p.sis.infancia.realizar("laser_tag")["practica"]
    filas = {f["resultado"]: f for f in entradas(p)}
    assert set(filas) == {"practica_fallo", "completada", "practica_repetida"}
    assert filas["practica_fallo"]["veces"] == filas["completada"]["veces"] == 1
    repetida = filas["practica_repetida"]
    assert repetida["veces"] == 2 and repetida["minutos"] == 180
    assert repetida["primera"]["minuto"] == 660 and repetida["ultima"]["minuto"] == 750
    assert repetida["fin"]["minuto"] == 840
    assert p.j.infancia.datos["vales"] == 4 and p.j.hab["punteria"] == 3
    assert p.reloj == 840


def test_cuidados_espera_y_carga_no_inventan_elecciones(robot):
    p = preparar(robot)
    assert p.sis.infancia.realizar("alimentacion")["ok"]
    assert p.sis.infancia.realizar("descanso")["ok"]
    assert p.sis.infancia.avanzar(1440 - p.reloj)
    assert D.CLAVE not in p.j.infancia.datos
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    assert D.CLAVE not in p.app.partida.j.infancia.datos


def test_cruce_de_medianoche_registra_inicio_y_final_reales(robot):
    p = preparar(robot)
    p.reloj = 1430
    edad, dia = C.cuerpo(p)["edad_dias"], p.dia
    assert p.sis.infancia.realizar("parque")["ok"]
    fila, = entradas(p)
    assert fila["primera"] == {"dia": dia, "minuto": 1430., "edad_dias": edad}
    assert fila["fin"] == {"dia": dia + 1, "minuto": 110., "edad_dias": edad + 1}
    assert fila["minutos"] == 120 and fila["veces"] == 1


def test_guardar_cargar_dos_veces_no_reproduce_ni_modifica_el_diario(robot, monkeypatch):
    p = preparar(robot)
    assert p.sis.infancia.realizar("primaria_casa")["ok"]
    diario = copy.deepcopy(p.j.infancia.datos[D.CLAVE])
    antes = p.dia, p.reloj, copy.deepcopy(p.j.hab), p.j.infancia.datos["asistencias"]
    idioma = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        for _ in range(2):
            p.app.empezar_partida(copy.deepcopy(p.a_dict()))
            p = p.app.partida
            assert p.j.infancia.datos[D.CLAVE] == diario
            assert (p.dia, p.reloj, p.j.hab, p.j.infancia.datos["asistencias"]) == antes
        vista = entradas(p)
        vista[0]["primera"]["dia"] = 999
        assert p.j.infancia.datos[D.CLAVE] == diario
    finally:
        i18n.cargar(idioma)


def test_guardado_antiguo_con_contadores_solo_registra_la_siguiente_eleccion(robot):
    p = preparar(robot)
    p.j.infancia.datos.update(asistencias=200, tareas=300, ultima_actividad="laser_tag",
                              actividad_dia=1, actividades_anuales={"laser_tag": 1})
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = p.app.partida
    assert entradas(q) == [] and D.CLAVE not in q.j.infancia.datos
    assert q.sis.infancia.realizar("deberes")["ok"]
    fila, = entradas(q)
    assert fila["actividad"] == "deberes" and fila["veces"] == 1
    assert q.j.infancia.datos["asistencias"] == 200


def test_identidad_no_depende_del_nombre_y_un_cuerpo_nuevo_no_se_apropia_del_diario(robot):
    p = preparar(robot)
    assert p.sis.infancia.realizar("parque")["ok"]
    antiguo = C.cuerpo(p)["id"]
    nombre, voz = p.j.nombre, p.j.voz
    # Un registro importado de otra vida sigue perteneciendo a su identidad.
    C.estado(p)["jugador"] = C.nuevo_cuerpo(p, edad=10)
    nuevo = C.cuerpo(p)["id"]
    assert antiguo != nuevo and (p.j.nombre, p.j.voz) == (nombre, voz)
    assert entradas(p) == []
    assert p.sis.infancia.realizar("deberes")["ok"]
    assert [f["actividad"] for f in entradas(p)] == ["deberes"]
    assert [f["actividad"] for f in D.entradas(p.j.infancia.datos, antiguo)] == ["parque"]


@pytest.mark.parametrize("cambio", ["muerte", "cuerpo", "jugador"])
def test_interrupcion_por_cambio_de_identidad_o_muerte_no_fabrica_evento(robot, monkeypatch, cambio):
    p = preparar(robot)
    estado = p.j.infancia.datos
    pasar = p.sis.infancia._avanzar_reloj

    def interrumpir(minutos):
        transcurrido = pasar(minutos)
        if cambio == "muerte":
            C.cuerpo(p)["muerto"] = True
        elif cambio == "cuerpo":
            C.estado(p)["jugador"] = C.nuevo_cuerpo(p, edad=10)
        else:
            p.app.empezar_partida(None, infancia=True)
        return transcurrido

    monkeypatch.setattr(p.sis.infancia, "_avanzar_reloj", interrumpir)
    assert p.sis.infancia.realizar("parque")["motivo"] == "interrumpida"
    assert D.CLAVE not in estado
    assert D.CLAVE not in p.app.partida.j.infancia.datos


def test_actividad_cortada_al_cumplir_dieciocho_no_figura_completada(robot):
    p = preparar(robot)
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO - 1
    p.reloj = 1430
    assert p.sis.infancia.realizar("parque")["motivo"] == "interrumpida"
    assert D.CLAVE not in p.j.infancia.datos


@pytest.mark.parametrize("actividad", ["colegio", "parque", "laser_tag"])
def test_el_registro_no_cambia_tiempo_habilidades_premios_ni_asistencia(robot, monkeypatch, actividad):
    p = preparar(robot)
    guardado = copy.deepcopy(p.a_dict())

    def jugar(q):
        resultado = q.sis.infancia.realizar(actividad)
        datos = copy.deepcopy(q.j.infancia.datos)
        datos.pop(D.CLAVE, None)
        return resultado, q.dia, q.reloj, copy.deepcopy(q.j.hab), q.vp()["forma"], datos

    con_diario = jugar(p)
    assert len(entradas(p)) == 1
    p.app.empezar_partida(copy.deepcopy(guardado))
    q = p.app.partida
    monkeypatch.setattr(D, "registrar", lambda *a: False)
    assert jugar(q) == con_diario


@pytest.mark.parametrize("con_heredero", [False, True])
def test_sucesion_conserva_el_diario_en_la_vida_anterior_sin_reasignarlo(robot, con_heredero):
    p = preparar(robot)
    assert p.sis.infancia.realizar("parque")["ok"]
    ident = C.cuerpo(p)["id"]
    diario = copy.deepcopy(entradas(p))
    p.j.infancia.datos["fase"] = "adulta"
    C.cuerpo(p)["edad_dias"] = 40 * C.ANIO
    p.cfg[H.PREFERENCIAS] = perfil()
    heredero = hijo(p, "Descendiente", 20) if con_heredero else None
    anteriores = archivos()
    p.app.pila[:] = [p]
    p.j.salud = 0
    assert H.muerte_natural(p, automatico=True)
    if heredero is not None:
        elegir(robot, "Continuar como Descendiente")
    robot.saltar_dialogos()
    assert robot.p is p and C.cuerpo(p)["id"] != ident
    if heredero is not None:
        assert C.cuerpo(p)["id"] == heredero["id"] and C.edad(p) == 20
    else:
        assert C.edad(p) == 18
    assert entradas(p) == [] and archivos() == anteriores
    archivo = next(v for v in p.sis.espiritu.expedientes() if v["id"] == ident)
    assert archivo["cuerpo"]["muerto"] and archivo["expediente"]["persona"] == ident
    assert archivo["expediente"]["filas"] == diario
    for _ in range(2):
        p.app.empezar_partida(copy.deepcopy(p.a_dict()))
        p = robot.p
        assert entradas(p) == []
        copia = next(v for v in p.sis.espiritu.expedientes() if v["id"] == ident)
        assert copia == archivo
    copia["expediente"]["filas"].clear()
    assert next(v for v in p.sis.espiritu.expedientes() if v["id"] == ident) == archivo


def test_version_desconocida_se_conserva_sin_inventar_ni_sobrescribir(robot):
    p = preparar(robot)
    guardado = {"v": 90, "dato_futuro": [1, 2, 3]}
    p.j.infancia.datos[D.CLAVE] = copy.deepcopy(guardado)
    assert p.sis.infancia.realizar("parque")["ok"]
    assert p.j.infancia.datos[D.CLAVE] == guardado
    assert entradas(p) == []


def test_actividad_fuera_de_edad_no_inventa_un_hecho(robot):
    p = preparar(robot, edad=10)
    antes = p.dia, p.reloj
    assert p.sis.infancia.realizar("nota_clase")["motivo"] == "edad"
    assert (p.dia, p.reloj) == antes and D.CLAVE not in p.j.infancia.datos
