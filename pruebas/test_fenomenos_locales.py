"""Efectos locales de la geología, el clima, la protección civil y las reservas."""
import json

import pytest

from ayudas import elegir
from juego import ecologia_local as E, fenomenos_locales as F, alerta_entorno as AE, redes_urbanas as R
from juego.entidades import Jugador
from pruebas.test_182_trucos import _partida, _poner


def _mapa(robot):
    p = _partida(robot, fenomenos_locales=True, fauna_poblados=False)
    return p, E.Paraje(p)


def test_placas_terremoto_tsunami_y_cierre_del_puerto(robot):
    p, e = _mapa(robot)
    F.dia(e)
    p.dia += 34
    assert "Terremoto" in F.dia(e)
    assert F._estado(e)["placas"] == 100
    assert not AE.activo(p)
    assert F.refugio(e)
    p.dia += 1
    assert "Tsunami" in F.dia(e)
    assert AE.activo(p) == "terremoto" and not R.red_publica(p, "luz")
    assert e.d["bosque"] == 96
    p.dia += 2
    assert F.dia(e)
    assert AE.activo(p) == "tsunami" and p.cl_ferry_cerrado()
    assert "Tsunami" in p.cl_cielo_txt()
    assert F._estado(e)["placas"] == 6
    antes = json.dumps(e.d)
    assert not F.dia(e) and not F.evento(e, "tsunami")
    assert json.dumps(e.d) == antes
    j = Jugador()
    j.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert j.redes.datos == p.j.redes.datos
    p.dia += 3
    F.dia(e)
    assert not AE.activo(p) and not p.cl_ferry_cerrado()


def test_tornado_con_servicios_personales_y_reparacion(robot):
    p, e = _mapa(robot)
    viento = p.cl_viento()
    assert F.evento(e, "tornado") and p.cl_viento() > viento
    assert not R.suministro(p, "luz")
    _poner(p, "electricidad_infinita")
    assert R.suministro(p, "luz") and not R.suministro(p, "luz", publico=True)
    F.opcion(e).accion()
    elegir(robot, "Abrir un refugio")
    assert F._estado(e)["evacuado"] and not F.refugio(e)
    elegir(robot, "Restablecer servicios")
    assert R.red_publica(p, "luz")
    R.averias(p).append("linea")
    assert not R.red_publica(p, "luz")


def test_sequia_hambruna_precio_local_y_donativos(robot):
    p, e = _mapa(robot)
    lid = next(l.id for l in p.mundo.lugares.values() if l.tipo == "tienda")
    fuera = next(l.id for l in p.lugares.values() if l.mapa != p.mundo.id and l.tipo == "tienda")
    sed = p.cl_sed()
    assert F.evento(e, "calor") and p.cl_sed() > sed
    p.dia += 3
    assert "Sequía" in F.dia(e)
    assert not R.suministro(p, "agua") and p.cl_sed() > sed
    p.dia += 5
    antes = p.mercado("comida", lid)
    armas = p.mercado("armas", lid)
    otro = p.mercado("comida", fuera)
    assert "Hambruna" in F.dia(e)
    assert p.mercado("comida", lid) == pytest.approx(antes * 1.6)
    assert p.mercado("comida", fuera) == otro
    assert p.mercado("armas", lid) == armas
    e.bienes["pescado"] = 3
    F.opcion(e).accion()
    for _ in range(3):
        elegir(robot, "Donar una unidad")
    assert not e.bienes["pescado"] and not F._ayuda(e, "pescado")
    assert p.mercado("comida", lid) == antes


def test_temporal_y_reserva_sin_falsas_acusaciones(robot):
    p, e = _mapa(robot)
    fuego = p.j.estrellas
    e.d["reservas"] = {"selva": True, "costa": True}
    ballenas = e.actual("ballena")
    assert F.evento(e, "huracan")
    assert e.actual("ballena") == ballenas
    assert e.d["bosque"] == 96
    assert not R.red_publica(p, "agua") and not R.red_publica(p, "luz")
    p.dia += 3
    assert "Inundación" in F.dia(e)
    assert not R.red_publica(p, "agua") and R.red_publica(p, "luz")
    assert p.j.estrellas == fuego
    p.cfg["fenomenos_locales"] = False
    assert not F.evento(e, "tsunami") and not AE.activo(p)
    assert R.red_publica(p, "agua")
    p.cfg["fenomenos_locales"] = True
    assert not R.red_publica(p, "agua")


def test_jurasico_y_glaciacion_no_danan_el_presente(robot):
    p, e = _mapa(robot)
    assert not F.evento(e, "supererupcion") and not F.evento(e, "glaciacion")
    origen = p.dia, p.reloj, p.pos()
    volcan, hielo = E.Paraje(p, -183000000), E.Paraje(p, -21000)
    assert F.evento(volcan, "supererupcion")
    assert F.evento(hielo, "glaciacion")
    assert volcan.d["bosque"] == 72 and hielo.d["bosque"] == 86
    for _ in range(3):
        F.paso(volcan)
    assert "13" in F.aviso(volcan) and "18" in F.aviso(hielo)
    assert not AE.activo(p) and R.red_publica(p, "luz") and R.red_publica(p, "agua")
    assert (p.dia, p.reloj, p.pos()) == origen and e.d["bosque"] == 100
    assert F.refugio(volcan) and not F.refugio(volcan)


def test_sin_conexion_y_una_accion_por_alarma(robot):
    p, e = _mapa(robot)
    p.en_servidor = True
    assert not F.evento(e, "terremoto") and not F._activo(e)
    p.en_servidor = False
    assert F.evento(e, "tormenta")
    assert not F.evento(e, "calor")
    p.cfg["servicios_urbanos"] = False
    assert not AE.activo(p) and not F.aviso(e)
    assert not F.evento(e, "ventisca")


def test_alarma_y_erupcion_en_el_cambio_real_de_dia(robot):
    p, e = _mapa(robot)
    r = F._estado(e)
    r["magma"] = 98
    p.dia_nuevo(p.dia + 1)
    assert r.get("previsto") == "erupcion" and "Erupción" in F.aviso(e)
    assert not AE.activo(p) and "Erupción" in p.cl_cielo_txt()
    p.dia_nuevo(p.dia + 1)
    assert AE.activo(p) == "erupcion" and not R.red_publica(p, "agua")
    assert r["magma"] == 0 and e.d["bosque"] == 85


def test_lago_y_prevencion_de_inundaciones(robot):
    p, e = _mapa(robot)
    assert F.evento(e, "tormenta")
    assert "70 %" in F._medir(e, "lago")
    opciones = list(F.terreno(e, "lago", lambda nombre, accion, ayuda: accion))
    assert "Evitas" in opciones[1]()
    assert not opciones[1]()
    assert "50 %" in F._medir(e, "lago") and "Inundación" not in F.aviso(e)
    p.dia += 2
    assert F.dia(e) and not AE.activo(p)
    assert "6 %" in F._medir(e, "montana") and "4 %" in F._medir(e, "volcan")
    assert F.evento(e, "ventisca")
    assert "62 %" in F._medir(e, "polar")


def test_una_ayuda_a_tiempo_evita_la_hambruna(robot):
    p, e = _mapa(robot)
    assert F.evento(e, "calor")
    p.dia += 3
    assert "Hambruna" in F.dia(e)
    e.bienes["carne_caza"] = 1
    assert F._ayuda(e, "carne_caza") and "Hambruna" not in F.aviso(e)
    p.dia += 5
    assert F.dia(e) and not AE.activo(p)


def test_avisos_en_ingles(robot, monkeypatch):
    from juego import i18n
    p, e = _mapa(robot)
    monkeypatch.setattr(i18n, "_estado", i18n._estado.copy())
    monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
    assert i18n.cargar("en") == "en"
    assert "Earthquake" in F.evento(e, "terremoto")
    assert "Earthquake" in AE.cielo(p)
    assert "Power outage" in F.aviso(e) and "Tsunami" in F.aviso(e)
    assert "Plate stress" in F._medir(e, "montana")


def test_ciclo_de_alertas_sin_activar_sucesos_a_mano(robot):
    p, e = _mapa(robot)
    F.dia(e)
    vistos = set()
    for _ in range(200):
        p.dia += 1
        E.dia(p)
        vistos.add(AE.activo(p))
        assert 0 <= F._estado(e)["alimento"] <= 100
        assert 0 <= e.d["bosque"] <= 100
    assert set(F._datos(e)) - set(F.GLOBALES) <= vistos
    assert vistos.isdisjoint(F.GLOBALES)
