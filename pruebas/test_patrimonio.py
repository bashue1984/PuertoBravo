"""Visitas reales, cajas, horarios y compartimentos del patrimonio recreado."""
import copy

import pytest

from juego import ciclo_vida as C, menus_lugar, encuentros
from juego.entidades import Jugador
from juego.menus import Menu, Opcion
from juego.patrimonio import MenuPatrimonio
from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _partida
from pruebas.test_infancia_integracion import nueva as infancia


def nueva(robot, lugar="pat_dreamland"):
    p = _partida(robot, trucos=False, vida_realista=False, horarios="apagado",
                 tiempo_real=False, ciclo_vida=False)
    p.mision = p.trabajo = None
    p.j.infancia.datos["fase"] = "adulta"
    C.cuerpo(p)["edad_dias"] = 25 * C.ANIO
    p.j.estrellas = 0
    p.j.dinero, p.j.animo, p.reloj = 10000, 40, 600
    l = p.lugares[lugar]
    p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    p.app.pila[:] = [p]
    return p, l


def abrir(p, l):
    menus_lugar.lugar(p, l)
    exterior = p.app.pila[-1]
    menus_lugar._ampliar_edificio(p, l, exterior)
    ops = [o for o in exterior.opciones if o.texto == "Visitas y actividades históricas"]
    assert len(ops) == 1
    ops[0].accion()
    assert isinstance(p.app.pila[-1], MenuPatrimonio)
    return p.app.pila[-1]


def foto(p):
    return copy.deepcopy((p.j.dinero, p.j.comunidad.patrimonio,
                          p.j.comercio_local.datos, p.dia, p.reloj))


@pytest.mark.parametrize("ident", [
    "pat_vauxhall", "pat_automat", "pat_dreamland", "pat_fornos", "pat_montjuic"])
def test_cada_lugar_abre_historia_y_mostrador_sin_duplicar_opciones(robot, ident):
    p, l = nueva(robot, ident)
    m = abrir(p, l)
    assert m.opciones[0].texto == "Historia de esta recreación"
    assert all(o.ayuda for o in m.opciones)
    antes = foto(p)
    m.opciones[0].accion()
    assert foto(p) == antes
    assert p.sis.comercio_local.servicios(l)


def test_atraccion_cobra_en_caja_real_y_premia_una_vez_por_dia(robot, monkeypatch):
    p, l = nueva(robot)
    m = abrir(p, l)
    mejoras = []
    original = p.cambiar_animo

    def observar(n, *args, **kw):
        mejoras.append(n)
        return original(n, *args, **kw)

    monkeypatch.setattr(p, "cambiar_animo", observar)
    f = next(o.accion for o in m.opciones if o.texto.startswith("Subir a"))
    f()
    assert p.j.dinero == 9994
    assert p.reloj >= 612
    assert p.sis.comercio_local.caja(l)["saldo"] == 6
    assert mejoras.count(6) == 1
    antes = foto(p)
    f()
    assert foto(p) == antes
    next(o.accion for o in m.opciones if o.texto.startswith("Subir a"))()
    assert p.j.dinero == 9988 and p.sis.comercio_local.caja(l)["saldo"] == 12
    assert mejoras.count(6) == 1
    ident = C.cuerpo(p)["id"]
    assert p.j.comunidad.patrimonio["personas"][ident]["dreamland_atraccion"] == p.dia


@pytest.mark.parametrize("cambio", ["cubierto", "lejos", "apagado", "otro_cuerpo", "sin_dinero"])
def test_callback_desactualizado_no_cobra_ni_avanza(robot, cambio):
    p, l = nueva(robot)
    m = abrir(p, l)
    f = next(o.accion for o in m.opciones if o.texto.startswith("Subir a"))
    if cambio == "cubierto":
        p.app.abrir(Menu(p.app, "Otra pantalla", [Opcion("Volver")]))
    elif cambio == "lejos":
        p.j.x += 100
    elif cambio == "apagado":
        p.cfg["patrimonio_visitas"] = False
    elif cambio == "otro_cuerpo":
        p.j = Jugador()
        C.cuerpo(p)["edad_dias"] = 25 * C.ANIO
    else:
        p.j.dinero = 0
    antes = foto(p)
    f()
    assert foto(p) == antes


def test_reloj_detenido_y_fuera_de_horario_no_cobran(robot, monkeypatch):
    p, l = nueva(robot)
    m = abrir(p, l)
    p.reloj = 3 * 60
    antes = foto(p)
    assert not p.sis.patrimonio.participar(l, "dreamland_atraccion", lambda: m.vigente())
    assert foto(p) == antes
    p.reloj = 600
    monkeypatch.setattr(p, "ritmo_reloj", lambda: 0)
    antes = foto(p)
    assert not p.sis.patrimonio.participar(l, "dreamland_atraccion", lambda: m.vigente())
    assert foto(p) == antes


def test_interrupcion_durante_tiempo_no_entrega_recompensa(robot):
    p, l = nueva(robot)
    m = abrir(p, l)

    def alejar(minutos=0, dt=0):
        p.j.x = l.x + 100

    p.eventos.escuchar("tiempo", alejar)
    try:
        assert not p.sis.patrimonio.participar(l, "dreamland_atraccion", lambda: m.vigente())
    finally:
        p.eventos.dejar("tiempo", alejar)
    assert p.j.dinero == 10000 and not p.j.comunidad.patrimonio
    assert p.sis.comercio_local.caja(l)["saldo"] == 0


def test_observador_no_usa_atracciones_ni_callback_guardado(robot):
    p, l = nueva(robot)
    m = abrir(p, l)
    f = next(o.accion for o in m.opciones if o.texto.startswith("Subir a"))
    assert p.sis.espiritu.desbloquear_1929()
    assert p.sis.espiritu.entrar()
    antes = foto(p)
    f()
    assert not p.sis.patrimonio.participar(l, "dreamland_atraccion", lambda: True)
    assert foto(p) == antes


def test_guardado_conserva_identidad_y_recompensa_consumida(robot):
    p, l = nueva(robot)
    m = abrir(p, l)
    assert p.sis.patrimonio.participar(l, "dreamland_atraccion", lambda: m.vigente())
    anterior = copy.deepcopy(p.j.comunidad.patrimonio)
    datos = p.a_dict()
    p.app.empezar_partida(datos)
    q = p.app.partida
    assert q.j.comunidad.patrimonio == anterior
    assert C.cuerpo(q)["id"] in q.j.comunidad.patrimonio["personas"]


def test_automat_entrega_una_racion_y_conserva_recibo(robot):
    p, l = nueva(robot, "pat_automat")
    s = p.sis.comercio_local
    ident = "pat_automat_comida"
    oferta = next(o for o in s.ofertas(l, ident, "llevar") if o["id"] == "sandwich")
    assert oferta["maximo"] == 1
    permiso = lambda: p.app.pila[-1] is p
    t = s.solicitud(l, ident, "llevar", permiso)
    antes = foto(p)
    assert not s.comprar(l, ident, "sandwich", 2, modo="llevar", solicitud=t)["ok"]
    assert foto(p) == antes
    r = s.comprar(l, ident, "sandwich", 1, modo="llevar", solicitud=t)
    assert r["ok"] and r["texto"].startswith("Abres el compartimento")
    assert p.j.dinero == 10000 - oferta["precio"]
    assert any(x["id"] == "sandwich" and x["n"] == 1 for x in p.j.encima)
    antes = foto(p)
    assert s.comprar(l, ident, "sandwich", 1, modo="llevar", solicitud=t) == r
    assert foto(p) == antes


def test_salidas_infantiles_tienen_recibos_anuales_separados(robot):
    p = infancia(robot)
    C.cuerpo(p)["edad_dias"] = 10 * C.ANIO
    p.cfg["horarios"] = "apagado"
    p.reloj = 600
    s = p.sis.infancia
    ids = ["visita_pat_vauxhall", "visita_pat_automat"]
    dinero = p.j.dinero
    for ident in ids:
        r = s.realizar(ident)
        assert r["ok"] and not r.get("practica")
    assert all(s.reglas.completada(s.datos, ident, p.dia) for ident in ids)
    assert p.j.dinero == dinero
    assert s.realizar(ids[0]).get("practica") is True


@pytest.mark.parametrize("semilla", range(5))
def test_horario_real_deja_funcion_nocturna_disponible(robot, semilla):
    p, l = nueva(robot, "pat_vauxhall")
    p.cfg["horarios"] = "todo"
    p.j.semilla = semilla
    p.reloj = 21 * 60
    assert p.lugar_abierto(l)
    assert not p.entrada_vetada(l)
    assert not p.portero_no_deja(l)
    assert encuentros.local_abierto(p, l)[0], encuentros.local_abierto(p, l)
    assert not p.hon_negativa(l)
    assert p.sis.comercio_local.preparar(l)
    m = abrir(p, l)
    assert p.sis.patrimonio.participar(l, "vauxhall_funcion", lambda: m.vigente())
    assert p.j.dinero == 9996


@pytest.mark.parametrize("hora,abre,cierra,abierto", [
    (21 * 60, 0, 25, True), (0, 1, 25, True),
    (7 * 60, 8, 26, False), (21 * 60, 8, 26, True),
    (0, 23, 25, True), (2 * 60, 23, 25, False)])
def test_horario_que_supera_medianoche_conserva_duracion(hora, abre, cierra, abierto):
    assert encuentros._en_franja(hora, abre, cierra) is abierto
