"""Asistencia coherente y autonomía ganada mediante el expediente nativo."""
import copy
import json

import pytest

from editor import modelo
from juego import ciclo_vida as C, infancia_autonomia as A, infancia_diario as D, infancia_familia as F
from juego import infancia_pertenencias as IP, menus_infancia as MI, mundo
from pruebas.test_infancia_integracion import nueva, elegir
from pruebas.test_infancia_compras import abrir, producto, foto, inicio, COMPRAS
from pruebas.test_esquemas_de_datos import _claves_desconocidas
from pruebas.test_171_cocina import _sin_azar


def preparar(robot, edad=16):
    p = nueva(robot)
    p.datos = copy.deepcopy(p.datos)
    C.cuerpo(p)["edad_dias"] = edad * C.ANIO
    p.dia, p.reloj = 1, 60
    C.estado(p)["dia"] = 1
    p.cfg["horarios"] = "apagado"
    p.j.dinero, p.j.encima = 1000, []
    _sin_azar()
    p.app.pila[-1].refrescar(False)
    return p


def actividad(p, ident, monkeypatch, correcta=True):
    ficha = next(a for a in p.sis.infancia.opciones() if a["id"] == ident)
    menu = p.app.pila[-1]
    monkeypatch.setattr(MI, "pregunta", lambda *a: ("Tres más dos", ["Cinco", "Siete"], 0))
    MI.actividad(p.sis.infancia, ficha, menu)
    if ficha.get("prueba"):
        elegir(p.app, "Cinco" if correcta else "Siete")
    assert p.app.pila[-1] is menu


def demostrar(p, monkeypatch):
    actividad(p, "instituto" if C.edad(p) >= 12 else "colegio", monkeypatch)
    actividad(p, "deberes", monkeypatch, correcta=True)
    assert A.demostrada(p)
    p.reloj = inicio(p)
    p.app.pila[-1].refrescar(False)


@pytest.mark.parametrize("edad,centro,casa", [(10, "colegio", "primaria_casa"), (16, "instituto", "secundaria_casa")])
def test_secuencia_real_clase_casa_deberes_y_faltar_no_borra_asistencia(robot, monkeypatch, edad, centro, casa):
    p = preparar(robot, edad)
    for ident in (centro, casa, "deberes"):
        actividad(p, ident, monkeypatch)
    datos = p.j.infancia.datos
    assert datos["asistencias"] == 1 and datos["tareas"] == 1
    assert all(datos["actividades_anuales"][ident] == 1 for ident in (centro, casa, "deberes"))
    antes = copy.deepcopy((datos, p.j.hab, p.dia, p.reloj))
    actividad(p, "faltar_clase", monkeypatch)
    assert (datos, p.j.hab, p.dia, p.reloj) == antes
    assert p.sis.infancia.realizar("faltar_clase")["motivo"] == "asistencia_cubierta"
    assert "sin_salidas_dia" not in datos and datos["faltas"] == 0
    assert not any(f["tipo"] == "ausencia" for f in D.entradas(datos, C.cuerpo(p)["id"]))
    for ident in (centro, casa, "deberes"):
        actividad(p, ident, monkeypatch)
    assert datos["tareas"] == 1 and p.j.hab == antes[1]


def test_siguiente_anio_sin_asistencia_si_registra_falta_y_consecuencia(robot, monkeypatch):
    p = preparar(robot, 10)
    actividad(p, "colegio", monkeypatch)
    p.dia, p.reloj = 366, 60
    C.estado(p)["dia"] = 366
    assert not A.demostrada(p)
    actividad(p, "faltar_clase", monkeypatch)
    assert p.j.infancia.datos["faltas"] == 1
    assert p.j.infancia.datos["sin_salidas_dia"] == 366 and p.reloj == 420
    assert p.sis.infancia.realizar("parque")["motivo"] == "sin_salidas"
    fila = D.entradas(p.j.infancia.datos, C.cuerpo(p)["id"])[-1]
    assert fila["tipo"] == "ausencia" and fila["faltas"] == 1


@pytest.mark.parametrize("edad", [16, 17])
@pytest.mark.parametrize("ident,pid", [(COMPRAS[0], "pan"), (COMPRAS[1], "chocolatina"),
                                     (COMPRAS[2], "hist_pescado_patatas")])
def test_joven_con_expediente_compra_sin_tutor_cobra_stock_y_lote(robot, monkeypatch, edad, ident, pid):
    p = preparar(robot, edad)
    demostrar(p, monkeypatch)
    for r in F._registros(p.sis.infancia):
        r["cuerpo"]["muerto"] = True
    F.actualizar(p.sis.infancia)
    assert p.sis.infancia_compras._tutor() is None
    m = abrir(p, ident)
    assert "por tu cuenta" in m.titulo
    l = p.lug(p.sis.infancia_compras.ficha(ident)["lugar"])
    c = p.sis.comercio_local
    oferta = next(o for o in c.ofertas(l, l.id, "llevar") if o["id"] == pid)
    antes, hora = p.j.dinero, p.reloj
    accion = producto(p, m, pid).accion
    accion()
    assert p.j.dinero == antes - oferta["precio"] and p.j.encima == [p._lote_de(p.producto(pid))]
    assert c.caja(l)["saldo"] == oferta["precio"]
    assert next(o for o in c.ofertas(l, l.id, "llevar") if o["id"] == pid)["disponibles"] == oferta["disponibles"] - 1
    assert p.reloj == hora + 15
    despues = foto(p)
    accion()
    assert foto(p) == despues


@pytest.mark.parametrize("edad", [15, 16, 17])
def test_historial_desconocido_no_castiga_a_jovenes_y_menores_conservan_tutor(robot, edad):
    p = preparar(robot, edad)
    p.j.infancia.datos.update(asistencias=100, tareas=100, amistad=100)
    for r in F._registros(p.sis.infancia):
        r["cuerpo"]["muerto"] = True
    F.actualizar(p.sis.infancia)
    assert A.demostrada(p) is (edad >= 16)
    menu, antes = p.app.pila[-1], foto(p)
    abierto = p.sis.infancia_compras.abrir(COMPRAS[2], menu)
    assert abierto is (edad >= 16)
    assert foto(p) == antes
    if edad < 16:
        assert p.app.pila[-1] is menu


def test_practica_fallida_no_es_nota_suspensa_ni_revoca_autonomia(robot, monkeypatch):
    p = preparar(robot)
    actividad(p, "instituto", monkeypatch)
    actividad(p, "deberes", monkeypatch, correcta=False)
    assert A.demostrada(p) and A.expediente(p)["incorrectas"] == 0
    actividad(p, "deberes", monkeypatch, correcta=True)
    assert A.demostrada(p)
    filas = D.entradas(p.j.infancia.datos, C.cuerpo(p)["id"])
    assert any(f["evaluacion"] == "incorrecta" and f["resultado"] == "practica_fallo" for f in filas)
    assert any(f["evaluacion"] == "correcta" and f["tipo"] == "tarea" for f in filas)
    actividad(p, "deberes", monkeypatch, correcta=False)
    assert A.demostrada(p)  # Practicar no transforma el aprobado en un suspenso.


@pytest.mark.parametrize("cambio", ["notas_y_asistencia", "cuerpo", "edad", "regla"])
def test_compra_pendiente_revalida_la_autonomia_y_el_cuerpo(robot, monkeypatch, cambio):
    p = preparar(robot)
    demostrar(p, monkeypatch)
    m = abrir(p, COMPRAS[2])
    accion = producto(p, m, "hist_pescado_patatas").accion
    if cambio == "notas_y_asistencia":
        informe_desfavorable(p, evaluaciones=True, ausencias=True)
    elif cambio == "cuerpo":
        C.cuerpo(p)["id"] = "otra-persona"
    elif cambio == "edad":
        C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
    else:
        p.datos["infancia_autonomia"][0]["edad_min"] = 17
    antes, reloj = foto(p), p.reloj
    accion()
    assert foto(p) == antes and p.reloj == reloj


def test_regla_compartida_salidas_estudios_y_limites_adultos(robot, monkeypatch):
    p = preparar(robot)
    demostrar(p, monkeypatch)
    fichas = {a["id"]: a for a in p.sis.infancia.opciones()}
    for ident in ("parque", "cine", "salida_amistad", *COMPRAS):
        assert "familiar" not in fichas[ident]["nombre"]
        assert "sin acompañamiento familiar" in fichas[ident]["ayuda"]
    assert fichas["secundaria_casa"]["nombre"] == "Estudiar secundaria en casa por tu cuenta"
    assert fichas["paintball"]["nombre"] == "Jugar al paintball supervisado"
    assert IP.restringido(p, "armas", "pistola")
    assert not IP.permitido(p, "armas", "pistola")
    s = p.sis.infancia_compras
    assert not s.seguro(s.ficha(COMPRAS[0]), "cafe_lata")
    assert not s.seguro(s.ficha(COMPRAS[0]), "cerveza")
    assert p.sis.comercio_local.solicitud(p.lug("freiduria_historica"), "freiduria_historica", "llevar", lambda: True) is None
    mensajes = len(p.app.voz.registro)
    actividad(p, "parque", monkeypatch)
    assert any("por tu cuenta" in t for t in p.app.voz.registro[mensajes:])
    assert isinstance(p.app.pila[-1], MI.MenuInfancia)
    assert "Autonomía: actividades apropiadas" in next(o.texto for o in p.app.pila[-1].opciones if o.texto.startswith("Autonomía:"))


def test_guardado_conserva_evidencia_sin_pedido_ni_premios_duplicados(robot, monkeypatch):
    p = preparar(robot)
    demostrar(p, monkeypatch)
    antes = copy.deepcopy((p.j.infancia.datos, p.j.hab))
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    assert A.demostrada(p)
    assert (p.j.infancia.datos, p.j.hab) == antes
    assert not p.sis.infancia_compras._pedidos


def test_autonomia_y_textos_pasan_el_editor_sin_campos_perdidos():
    datos = mundo.cargar_datos(con_mods=False, traducir=False)
    mod = modelo.Mod.desde_crudo({k: datos[k] for k in ("infancia_autonomia", "infancia_actividades")})
    errores, _ = modelo.comprobar(mod, modelo.Catalogo(datos))
    assert errores == []
    for k in ("infancia_autonomia", "infancia_actividades"):
        assert _claves_desconocidas(mod.secciones[k], k, []) == []


def informe_desfavorable(p, *, evaluaciones, ausencias):
    """Entradas evaluadas del formato nativo, expresamente distintas de prácticas."""
    datos, cuerpo = p.j.infancia.datos, C.cuerpo(p)
    for _ in range(4):
        ident = "deberes" if evaluaciones else "instituto"
        fichas = p.sis.infancia.reglas.opciones(p.sis.infancia.edad)
        resultado = {"ok": True, "minutos": 1, "motivo": "", "practica": False}
        ficha = D.preparar(cuerpo, p.dia, p.reloj, ident, fichas, resultado, datos, acierto=False)
        assert ficha["resultado"] == "completada"
        assert D.registrar(datos, ficha, cuerpo, p.dia, p.reloj + 1)
        if ausencias:
            ausencia = D.preparar(cuerpo, p.dia, p.reloj, "faltar_clase", fichas, resultado, datos)
            datos["faltas"] += 1
            assert D.registrar(datos, ausencia, cuerpo, p.dia, p.reloj + 1)


@pytest.mark.parametrize("malas,ausencias,limita", [(True, False, False), (False, True, False), (True, True, True)])
def test_solo_notas_evaluadas_malas_y_baja_asistencia_juntas_limitan(robot, malas, ausencias, limita):
    p = preparar(robot)
    informe_desfavorable(p, evaluaciones=malas, ausencias=ausencias)
    assert A.limitada(p) is limita
    assert A.demostrada(p) is (not limita)


def test_nuevo_anio_y_nota_en_clase_no_revocan_autonomia(robot, monkeypatch):
    p = preparar(robot)
    demostrar(p, monkeypatch)
    actividad(p, "nota_clase", monkeypatch)
    assert A.demostrada(p)
    p.reloj = inicio(p)
    antes = p.j.dinero
    producto(p, abrir(p, COMPRAS[2]), "hist_pescado_patatas").accion()
    assert p.j.dinero < antes
    p.dia, p.reloj = 366, inicio(p)
    assert A.demostrada(p) and not A.limitada(p)
    assert p.sis.infancia_compras.abrir(COMPRAS[2], p.app.pila[-1])
