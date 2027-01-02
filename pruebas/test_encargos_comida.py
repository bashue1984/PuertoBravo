"""Los encargos de comida (encargos_comida.py): llegan, se contestan, se cocinan en casa o en tu negocio y pagan según salen."""
import json
import os
import random

import pytest

from ayudas import partida, texto
from juego import agenda, config, encargos_comida as EC, encuentros, menus_lugar, rutas
from juego.entidades import Jugador
from juego.menus import Menu, Opcion


_DESDE = {}


def _callar(robot):
    """Desde aquí se cuenta lo que se oye."""
    _DESDE["n"] = len(robot.app.voz.registro)


def _oido(robot):
    return " | ".join(robot.app.voz.registro[_DESDE.get("n", 0):])


def elegir(m, trozo):
    """Intro en la opción de este menú que empieza así."""
    return next(o for o in m.opciones if texto(o).startswith(trozo)).accion()


def _p(robot, **op):
    op.setdefault("llamadas_plantilla", "no")
    _DESDE.clear()
    p = partida(robot, dinero=50000, **op)
    p.dia, p.reloj = 15, 10 * 60.0
    return p, p.sis.encargos_comida


def _encargo(p, ec, receta="tortilla", n=6, aceptado=True, **kw):
    l = next(x for x in p.lugares.values() if x.tipo == "hospital" and x.mapa == p.mundo.id)
    e = dict({"uid": "7", "cliente": "hospital", "lugar": l.id, "receta": receta, "n": n, "pago": 100, "hasta": EC._ahora(p) + 600, "contestar": EC._ahora(p) + 300,
              "aceptado": aceptado, "listo": []}, **kw)
    p.j.encargos_comida.lista.append(e)
    return e, l


def test_los_datos_son_los_de_serie_y_piden_recetas_que_existen(robot):
    with open(os.path.join(rutas.DATOS, "cocina_negocios.json"), encoding="utf-8") as f:
        d = json.load(f)
    assert set(d["ajuste_encargos_comida"][0]) == set(EC.AJ._n) | set(EC.AJ._l) | {"id"}
    p, _ = _p(robot)
    recetas = {r["id"] for r in p.datos["recetas"]}
    tipos = {l.tipo for l in p.lugares.values()}
    for c in d["clientes_encargo"]:
        assert set(c["recetas"]) <= recetas and set(c["tipos"]) & tipos, c["id"]
    assert config.POR_DEFECTO["encargos_comida"] == "normal" and "no" in config.OPCIONES["encargos_comida"]


@pytest.mark.parametrize("semilla", range(6))
def test_llega_un_encargo_que_se_puede_contestar(robot, semilla):
    p, ec = _p(robot)
    e = ec.nuevo(random.Random(semilla))
    assert e and e["n"] >= 5 and e["pago"] > e["n"] and p.lug(e["lugar"]).mapa == p.mundo.id
    assert "raciones de" in _oido(robot) and "{" not in _oido(robot)
    pet = [x for x in p.sis.por_contestar.pendientes() if x.clave == "encargo_comida:" + e["uid"]]
    assert len(pet) == 1
    pet[0].aceptar[1]()
    assert ec.lista(True) == [e] and not ec.por_contestar()
    assert any("raciones" in x[2] for x in ec.agenda())
    out = []
    agenda._encargos_comida(p, out)
    assert out and out[0]["lugar"] == e["lugar"]


def test_lo_esperan_con_el_sitio_abierto_y_solo_llaman_los_que_te_dejan_entrar(robot):
    p, ec = _p(robot, horarios="todo")
    for k in range(40):
        p.reloj = (k * 37 % 24) * 60.0
        p.j.encargos_comida.lista = []
        e = ec.nuevo(random.Random(k))
        if e is None:
            continue
        l = p.lug(e["lugar"])
        assert p.lugar_abierto(l)
        dia, reloj = p.dia, p.reloj
        p.dia, p.reloj = divmod(e["hasta"] - 30, 1440)
        p.dia, p.reloj = int(p.dia), float(p.reloj)
        assert encuentros.local_abierto(p, l)[0], (l.id, e)
        p.dia, p.reloj = dia, reloj


@pytest.mark.parametrize("tipo", ["hospital", "hotel", "club", "bar", "comida", "cine", "feria", "bolera", "club_deportivo", "ong"])
def test_el_menu_de_cada_sitio_deja_entregar(robot, tipo):
    p, ec = _p(robot, horarios="apagado")
    l = next(x for x in p.lugares.values() if x.tipo == tipo and p.lugar_abierto(x))
    _encargo(p, ec, lugar=l.id, listo=[{"n": 6, "nota": 70, "cad": p.dia + 2}])
    menus_lugar.lugar(p, l)
    m = p.app.pila[-1]
    assert isinstance(m, Menu) and any(texto(o).startswith("Entregar el encargo") for o in m.opciones), [texto(o) for o in getattr(m, "opciones", [])]


def test_llegan_solos_segun_la_opcion(robot, monkeypatch):
    p, ec = _p(robot)
    monkeypatch.setattr(EC.random, "random", lambda: 0.0)
    p.cfg["encargos_comida"] = "no"
    ec.st().ultima = -1
    ec._al_tiempo(1)
    assert not ec.lista()
    p.cfg["encargos_comida"] = "normal"
    ec.st().ultima = -1
    ec._al_tiempo(1)
    assert len(ec.lista()) == 1
    ec._al_tiempo(1)
    assert len(ec.lista()) == 1                                # una vez por hora


def test_desde_notificaciones_se_rechaza_sin_consecuencias(robot):
    p, ec = _p(robot)
    e, _ = _encargo(p, ec, aceptado=False)
    assert ec.abrir_peticion("7")
    elegir(p.app.pila[-1], "Rechazarlo")
    assert not ec.lista() and not p.j.encargos_comida.fama and not ec.abrir_peticion("7")


def test_se_aparta_lo_cocinado_en_casa_y_pagan_segun_la_nota(robot):
    p, ec = _p(robot)
    pagos = {}
    casa = next(l for l in p.lugares.values() if l.tipo == "casa" and l.id in p.j.propiedades)
    for cal in (1, 0, -1):
        e, l = _encargo(p, ec, n=6)
        p.j.encima[:] = [{"plato": "tortilla", "nombre": "Tortilla", "n": 8, "cad": p.dia + 2, "hambre": 30, "sed": 0, "salud": 5, "animo": 0, **({"calidad": cal} if cal else {})}]
        ops = ec.opciones_cocina(casa, lambda: None)
        assert len(ops) == 1
        ops[0].accion()
        assert ec.hechas(e) == 6 and p.j.encima[0]["n"] == 2 and ec.opciones_cocina(casa, lambda: None) == []
        dinero = p.j.dinero
        next(o for o in ec.opciones_lugar(l) if "Entregar" in texto(o)).accion()
        pagos[cal] = p.j.dinero - dinero
        assert not ec.lista()
    assert pagos[1] > pagos[0] > pagos[-1] > 0


def test_tarde_o_a_medias_pagan_menos_y_si_no_llegas_lo_pierdes(robot):
    p, ec = _p(robot)
    listo = [{"n": 6, "nota": 70, "cad": p.dia + 2}]
    a, _ = _encargo(p, ec, listo=[dict(listo[0])])
    bien = ec.entregar(a)
    assert p.j.encargos_comida.fama["hospital"] > 0
    b, _ = _encargo(p, ec, listo=[dict(listo[0])], hasta=EC._ahora(p) - 30)
    c, _ = _encargo(p, ec, listo=[dict(listo[0], n=3)])
    assert ec.entregar(b) < bien and ec.entregar(c) < bien / 2.0
    d, _ = _encargo(p, ec, hasta=EC._ahora(p) - 60 * 24)
    fama = p.j.encargos_comida.fama["hospital"]
    ec._vencen(EC._ahora(p))
    assert not ec.lista() and p.j.encargos_comida.fama["hospital"] < fama and p.j.encargos_comida.stats["fallados"] == 1


def test_lo_echado_a_perder_no_se_entrega(robot):
    p, ec = _p(robot)
    e, _ = _encargo(p, ec, listo=[{"n": 6, "nota": 70, "cad": p.dia - 1}])
    assert ec.entregar(e) == 0 and ec.lista() == [e] and ec.hechas(e) == 0


@pytest.mark.parametrize("pasos", ["no", "sencillo"])
def test_se_cocina_entero_en_tu_negocio_con_su_genero(robot, pasos):
    p, ec = _p(robot, cocina_pasos=pasos, reparto_negocios="al_momento")
    p.j.propiedades.append("bar_puerto")
    bar, cn = p.lugares["bar_puerto"], p.sis.cocina_negocios
    e, _ = _encargo(p, ec, "merluza_plancha", n=8)
    ops = ec.opciones_lugar(bar)
    assert len(ops) == 1 and "merluza" in texto(ops[0]) and "Pedir lo que falta" in texto(ops[0])
    dinero = p.j.dinero
    ops[0].accion()
    assert p.j.dinero < dinero and cn.raciones(bar, "merluza") == 8
    antes = EC._ahora(p)
    ec.opciones_lugar(bar)[0].accion()
    if pasos != "no":
        pant = p.app.pila[-1]
        assert isinstance(pant, EC.PasosEncargo)
        pant._servir()
    assert ec.hechas(e) == 8 and cn.raciones(bar, "merluza") == 0 and EC._ahora(p) > antes
    assert "8 raciones" in _oido(robot) and ec.opciones_negocio(bar) == []


def test_los_menus_se_leen(robot):
    p, ec = _p(robot)
    e, _ = _encargo(p, ec)
    ops = ec.opciones_movil(Opcion)
    ops[0].accion()
    m = p.app.pila[-1]
    assert isinstance(m, Menu) and "6 raciones de tortilla" in texto(m.opciones[0]).lower()
    m.opciones[0].accion()
    elegir(p.app.pila[-1], "Dejar el encargo")
    assert not ec.lista() and p.j.encargos_comida.fama["hospital"] < 0


def test_la_partida_guardada_los_lleva_y_una_de_antes_carga(robot):
    p, ec = _p(robot)
    _encargo(p, ec)
    j = Jugador()
    d = json.loads(json.dumps(p.j.a_dict()))
    j.de_dict(d)
    assert j.encargos_comida.lista == p.j.encargos_comida.lista
    for k in [k for k in d if k.startswith(("ecm_", "cne_"))]:
        d.pop(k)
    j = Jugador()
    j.de_dict(d)
    assert j.encargos_comida.lista == [] and j.cocina_negocios.locales == {}
