"""El expediente consulta hechos escolares y conserva infancia, dinero e identidad."""
import copy

import pygame
import pytest

from juego import ciclo_vida as C, infancia_diario as D, menus_infancia as MI
from juego import menus_infancia_diario as MD, menus_movil as MM, prision_prologo as PP, justicia as J, i18n
from juego.menus import Menu, Opcion
from test_infancia_diario import preparar, entradas
from test_infancia_integracion import elegir


def telefono_infancia(p):
    p.app.pila[-1].refrescar(False)
    elegir(p.app, i18n.tr("Teléfono (M)"))
    return p.app.pila[-1]


def opcion_record(menu):
    return next(o for o in menu.opciones if o.texto == MD.titulo())


def test_clases_registran_asistencia_real_sin_inventar_notas(robot):
    p = preparar(robot)
    assert p.sis.infancia.realizar("colegio")["ok"]
    assert p.sis.infancia.realizar("colegio")["practica"]
    filas = entradas(p)
    assert all(f["evaluacion"] == "sin_calificacion" for f in filas)
    assert [f["asistencias"] for f in filas] == [1, 0]
    assert p.sis.infancia.avanzar(1440 - p.reloj)
    assert p.sis.infancia.realizar("colegio")["practica"]
    assert entradas(p)[-1]["asistencias"] == 1
    assert p.j.infancia.datos["asistencias"] == 2


def test_preguntas_nativas_guardan_correcta_incorrecta_y_practica(robot, monkeypatch):
    p = preparar(robot)
    monkeypatch.setattr(MI, "pregunta", lambda *a: ("Elige la respuesta", ["Incorrecta", "Correcta"], 1))
    p.app.pila[-1].refrescar(False)
    for respuesta in ("Incorrecta", "Correcta", "Correcta"):
        elegir(p.app, "Jugar al láser tag supervisado")
        elegir(p.app, respuesta)
    filas = entradas(p)
    assert [(f["evaluacion"], f["resultado"]) for f in filas] == [
        ("incorrecta", "practica_fallo"), ("correcta", "completada"), ("correcta", "practica_repetida")]
    assert p.j.infancia.datos["vales"] == 4
    telefono_infancia(p)
    elegir(p.app, MD.titulo())
    elegir(p.app, "Cuenta de tu infancia")
    textos = [o.texto for o in p.app.pila[-1].opciones]
    assert any("ninguna respuesta correcta de 1" in t for t in textos)
    assert sum("respuestas correctas, 1 de 1" in t for t in textos) == 2


def test_consulta_narrada_f1_y_entrada_no_cambian_el_juego(robot):
    p = preparar(robot)
    assert p.sis.infancia.realizar("primaria_casa")["ok"]
    telefono = telefono_infancia(p)
    op = opcion_record(telefono)
    assert op.ayuda and "separado de los logros" in op.ayuda
    antes = p.dia, p.reloj, p.j.dinero, copy.deepcopy(p.j.hab), copy.deepcopy(p.j.infancia.datos)
    elegir(p.app, MD.titulo())
    assert p.app.pila[-1].titulo == MD.titulo()
    elegir(p.app, "Escolaridad y resultados")
    menu = p.app.pila[-1]
    assert len(menu.opciones) == 2 and menu.opciones[-1].texto == "Volver"
    assert "No se registró una calificación." in menu.opciones[0].texto
    assert "Asistencias registradas: 1" in menu.opciones[0].ayuda
    robot.dicho()
    robot.tecla(pygame.K_F1)
    assert "Asistencias registradas: 1" in robot.dicho()
    robot.tecla(pygame.K_RETURN)
    assert (p.dia, p.reloj, p.j.dinero, p.j.hab, p.j.infancia.datos) == antes


@pytest.mark.parametrize("entrada", ["telefono", "apartado"])
@pytest.mark.parametrize("cambio", ["cerrado", "cubierto", "cuerpo", "partida"])
def test_callbacks_antiguos_no_abren_otro_expediente(robot, entrada, cambio):
    p = preparar(robot)
    assert p.sis.infancia.realizar("parque")["ok"]
    menu = telefono_infancia(p)
    if entrada == "apartado":
        elegir(p.app, MD.titulo())
        menu = p.app.pila[-1]
        accion = next(o.accion for o in menu.opciones if o.texto == "Cuenta de tu infancia")
    else:
        accion = opcion_record(menu).accion
    if cambio == "cerrado":
        p.app.cerrar(menu)
    elif cambio == "cubierto":
        p.app.abrir(Menu(p.app, "Otra pantalla", [Opcion("Sin cambios")]))
    elif cambio == "cuerpo":
        C.estado(p)["jugador"] = C.nuevo_cuerpo(p, edad=10)
    else:
        p.app.empezar_partida(None, infancia=True)
    antes = list(p.app.pila)
    accion()
    assert p.app.pila == antes


def test_lectura_antigua_muestra_totales_sin_notas_inventadas(robot):
    p = preparar(robot)
    p.j.infancia.datos.update(asistencias=123, tareas=30)
    telefono_infancia(p)
    elegir(p.app, MD.titulo())
    assert "123 días de asistencia" in p.app.pila[-1].opciones[0].texto
    elegir(p.app, "Escolaridad y resultados")
    fila = p.app.pila[-1].opciones[0]
    assert "No hay entradas" in fila.texto and "No se reconstruyen" in fila.ayuda
    assert D.CLAVE not in p.j.infancia.datos


def test_expediente_se_lee_en_ingles_y_sigue_separado_de_logros(robot, monkeypatch):
    p = preparar(robot)
    assert p.sis.infancia.realizar("primaria_casa")["ok"]
    anterior = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        telefono = telefono_infancia(p)
        # El teléfono se abrió con una etiqueta localizada.
        assert opcion_record(telefono).texto == "Record of achievement: your childhood"
        elegir(p.app, MD.titulo())
        elegir(p.app, "Schooling and results")
        fila = p.app.pila[-1].opciones[0]
        assert "No grade was recorded." in fila.texto
        assert "Recorded attendance: 1" in fila.ayuda
        assert "Estudiar" not in fila.texto
    finally:
        i18n.cargar(anterior)


def test_dinero_y_expediente_persisten_al_ser_adulto_entrar_y_salir_de_prision(robot):
    p = preparar(robot)
    p.j.dinero, p.j.banco = 1234, 5678
    assert p.sis.infancia.realizar("laser_tag")["premios"] == 4
    p.app.pila[-1].premios()
    assert p.j.dinero == 1238 and p.j.infancia.datos["vales"] == 0
    fondos = p.j.dinero, p.j.banco
    ident, diario = C.cuerpo(p)["id"], copy.deepcopy(p.j.infancia.datos[D.CLAVE])
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
    p.sis.infancia._actualizar_etapa()
    assert p.j.infancia.datos["fase"] == "transicion"
    assert (p.j.dinero, p.j.banco) == fondos
    assert PP.ingresar(p.sis.infancia)
    robot.tecla(pygame.K_ESCAPE)
    p.sis.infancia.bloquear()
    escena = p.app.pila[-1]
    assert isinstance(escena, PP.Escena)
    assert (p.j.dinero, p.j.banco) == fondos
    escena.menu_estado(p)
    elegir(p.app, MD.titulo())
    assert p.app.pila[-1].titulo == MD.titulo()
    guardado = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(guardado)
    p = p.app.partida
    assert C.cuerpo(p)["id"] == ident
    assert p.j.infancia.datos[D.CLAVE] == diario and (p.j.dinero, p.j.banco) == fondos
    p.dia = p.jus_salida_dia()
    p.reloj = J.AJ("salida_hora") * 60 - 1
    C.estado(p)["dia"] = p.dia
    p.jus_preso()["peculio"] = 0
    PP.datos(p)["prision_rapida"] = True
    assert PP.paso_rapido(p)
    robot.tecla(pygame.K_ESCAPE)
    p.sis.infancia.bloquear()
    assert not p.jus_preso() and p.j.infancia.datos["fase"] == "adulta"
    assert C.cuerpo(p)["id"] == ident
    assert (p.j.dinero, p.j.banco) == fondos and p.j.infancia.datos[D.CLAVE] == diario
    p.intro_pendiente = False
    p.app.pila[:] = [p]
    telefono = MM.movil(p)
    assert opcion_record(telefono).ayuda
    elegir(p.app, MD.titulo())
    elegir(p.app, "Cuenta de tu infancia")
    assert len(p.app.pila[-1].opciones) == 2 and p.app.pila[-1].opciones[-1].texto == "Volver"
    assert (p.j.dinero, p.j.banco) == fondos
