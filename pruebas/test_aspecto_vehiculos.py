"""Cómo son los vehículos por fuera: el campo de los datos en todos los modelos, dónde se oye con cada grado de la opción, y tu
propia descripción (escribirla, cambiarla, borrarla, guardar y cargar, y en la calle de un servidor)."""
import glob
import json
import os
from types import SimpleNamespace

import pygame
import pytest

from editor.esquema import ESQUEMAS
from juego import aspecto_vehiculos as AV, cifrado, config, i18n, menus_lugares, misvehiculos, rutas
from juego.entidades import Jugador
from juego.menus import EntradaTexto
from pruebas.ayudas import al_juego, elegir, partida, texto
from pruebas.ayudas.menus import cambiar_opcion

MIO = "Verde lima, con una abolladura en forma de corazón"


def _coche(p, modelo="sedan", x=1.0):
    """Un coche aparcado a tu lado, sin nada a la vista."""
    jx, jy = p.pos()
    v = p.crear_vehiculo(modelo, jx + x, jy, 0, "aparcado")
    v.a_la_vista = None
    return v


def _mio(p, modelo="sedan"):
    v = _coche(p, modelo)
    p.hacer_mio(v, callar=True)
    return v


def _menu_de(robot, p, nombre):
    misvehiculos.menu_mis_vehiculos(p)
    elegir(robot, nombre)
    return robot.app.pila[-1]


def _escribe(robot, t):
    e = robot.app.pila[-1]
    assert isinstance(e, EntradaTexto)
    e.texto = t
    robot.tecla(pygame.K_RETURN)


def _modelos():
    for f in ["vehiculos.json"]:
        yield f, cifrado.leer_json(os.path.join(rutas.DATOS, f))["vehiculos"]
    for f in sorted(glob.glob(os.path.join(rutas.carpeta_data("mods"), "*.json"))):
        with open(f, encoding="utf-8") as a:
            yield os.path.basename(f), json.load(a).get("vehiculos") or []


# ---------------------------------------------------------------------- los datos
def test_todos_los_modelos_dicen_como_son(robot):
    vistos = {}
    for archivo, modelos in _modelos():
        for mo in modelos:
            t = mo.get("aspecto", "")
            assert 60 <= len(t) <= AV.MAXIMO and t[0].isupper() and t.endswith("."), (archivo, mo["id"], len(t))
            assert t not in vistos, (archivo, mo["id"], vistos[t])      # ninguno ha heredado la de otro
            vistos[t] = mo["id"]
    assert len(vistos) >= 86


def test_descripciones_ferroviarias_en_cada_idioma(monkeypatch):
    ids = {"ferro_regional", "ferro_tranvia", "ferro_mercancias"}
    trenes = {mo["id"]: mo for mo in next(_modelos())[1] if mo["id"] in ids}
    assert trenes.keys() == ids
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        for idioma in ("de", "en", "pl", "pt", "ru", "vi", "zh"):
            assert i18n.cargar(idioma) == idioma
            aspectos = set()
            for clave, modelo in trenes.items():
                traducido = i18n.traducir_datos(dict(modelo))
                for campo in ("nombre", "desc", "aspecto"):
                    assert traducido.get(campo) and traducido[campo] != modelo[campo], (idioma, clave, campo)
                assert AV.de_modelo(traducido) == traducido["aspecto"]
                aspectos.add(traducido["aspecto"])
            assert len(aspectos) == len(trenes)
    finally:
        i18n.cargar(anterior)


def test_el_editor_lo_tiene():
    campo = next(c for c in ESQUEMAS["vehiculo"]["campos"] if c["k"] == "aspecto")
    assert campo["t"] == "largo" and len(campo["ayuda"]) > 60


def test_los_generadores_escriben_lo_mismo_que_hay_en_los_mods():
    fuente = "".join(open(os.path.join("herramientas", f), encoding="utf-8").read() for f in ("crear_mods_ejemplo.py", "mod_bahia_ocaso.py"))
    generados = 0
    for archivo, modelos in _modelos():
        for mo in modelos:
            if archivo != "vehiculos.json" and f'id="{mo["id"]}"' in fuente:
                generados += 1
                assert "aspecto=" + json.dumps(mo["aspecto"], ensure_ascii=False) in fuente, mo["id"]
    assert generados == 24


# ---------------------------------------------------------------------- dónde se oye
def test_la_opcion(robot):
    assert config.POR_DEFECTO["vehiculos_aspecto"] == "aparte" and config.OPCIONES["vehiculos_aspecto"] == list(AV.GRADOS)
    partida(robot)
    c = cambiar_opcion(robot, "vehiculos_aspecto")
    assert c.antes != c.despues and "Mis vehículos" in c.ayuda


@pytest.mark.parametrize("modo", AV.GRADOS)
def test_en_el_concesionario(robot, modo):
    p = partida(robot, vehiculos_aspecto=modo)
    menus_lugares.concesionario(p, next(l for l in p.mundo.lugares.values() if l.tipo == "concesionario" and "sedan" in (l.get("modelos") or ["sedan"])))
    m = robot.app.pila[-1]
    sedan = next(o for o in m.opciones if texto(o).startswith("Atlas sedán"))
    asp = p.modelos["sedan"]["aspecto"]
    assert (asp in sedan.ayuda) == (modo == "siempre")
    aparte = [o for o in m.opciones if texto(o) == "Cómo es cada uno por fuera"]
    assert len(aparte) == (1 if modo == "aparte" else 0)
    if aparte:
        elegir(robot, "Cómo es cada uno")
        elegir(robot, "Atlas sedán")
        assert asp in robot.dicho()


def test_en_la_nautica_salen_los_barcos(robot):
    p = partida(robot)
    mapa = next(m for m in p.mapas.values() if any(l.tipo == "nautica" for l in m.lugares.values()))
    menus_lugares.nautica(p, next(l for l in mapa.lugares.values() if l.tipo == "nautica"))
    elegir(robot, "Cómo es cada uno")
    nombres = [texto(o) for o in robot.app.pila[-1].opciones]
    assert p.modelos["velero"]["nombre"] in nombres and p.modelos["sedan"]["nombre"] not in nombres


def test_mirar_un_coche_dos_veces(robot):
    p = partida(robot)
    v = _coche(p)
    asp = p.modelos["sedan"]["aspecto"]
    p.mirar_ventanilla()
    assert asp not in robot.dicho()                              # lo que ya se decía no se alarga
    p.mirar_ventanilla()
    assert asp in robot.dicho()
    n = robot.dicho().count(asp)
    p.mirar_ventanilla()                                         # la tercera vuelve a empezar
    assert robot.dicho().count(asp) == n
    p.t += AV.OTRA_VEZ + 1
    p.mirar_ventanilla()
    assert robot.dicho().count(asp) == n and v in p.vehiculos


def test_mirar_siempre_y_no(robot):
    p = partida(robot, vehiculos_aspecto="siempre")
    _coche(p)
    asp = p.modelos["sedan"]["aspecto"]
    p.mirar_ventanilla()
    assert robot.dicho().count(asp) == 1
    p.cfg["vehiculos_aspecto"] = "no"
    p.mirar_ventanilla()
    p.mirar_ventanilla()
    assert robot.dicho().count(asp) == 1


def test_con_algo_a_la_vista_la_segunda_sigue_rompiendo(robot):
    from juego import tactica
    p = partida(robot)
    v = _coche(p)
    v.a_la_vista = tactica.A_LA_VISTA[0]["id"]
    p.mirar_ventanilla()
    p.mirar_ventanilla()
    assert v.a_la_vista is None and p.modelos["sedan"]["aspecto"] not in robot.dicho()


def test_una_moto_se_mira_a_la_primera(robot):
    p = partida(robot)
    _coche(p, "chopper")
    p.mirar_ventanilla()
    assert p.modelos["chopper"]["aspecto"] in robot.dicho() and "No hay ningún coche" not in robot.dicho()
    p.cfg["vehiculos_aspecto"] = "no"
    p.mirar_ventanilla()
    assert "No hay ningún coche" in robot.dicho()


# ---------------------------------------------------------------------- la tuya
def test_escribir_cambiar_y_borrar_la_tuya(robot):
    p = partida(robot)
    v = _mio(p)
    asp = p.modelos["sedan"]["aspecto"]
    m = _menu_de(robot, p, "Atlas sedán")
    assert any(texto(o) == "Cómo es por fuera: " + asp for o in m.opciones) and not any(texto(o).startswith("Borrar tu desc") for o in m.opciones)
    elegir(robot, "Escribir tu propia")
    _escribe(robot, "  " + MIO + "  ")
    assert v.aspecto_propio == MIO and "Apuntado" in robot.dicho()
    al_juego(robot)
    m = _menu_de(robot, p, "Atlas sedán")
    assert any(texto(o) == "Cómo es por fuera: " + MIO for o in m.opciones)
    elegir(robot, "Cambiar tu descripción")
    _escribe(robot, "x" * 999)
    assert len(v.aspecto_propio) == AV.MAXIMO
    al_juego(robot)
    _menu_de(robot, p, "Atlas sedán")
    elegir(robot, "Borrar tu descripción")
    assert not v.aspecto_propio and p.sis.aspecto_vehiculos.texto(v) == asp


def test_la_tuya_se_oye_tambien_con_la_opcion_en_no(robot):
    p = partida(robot, vehiculos_aspecto="no")
    v = _mio(p)
    assert not any(texto(o).startswith("Cómo es por fuera") for o in p.sis.aspecto_vehiculos.opciones_de(v, v.nombre))
    p.sis.aspecto_vehiculos.poner(v, MIO)
    p.mirar_ventanilla()
    p.mirar_ventanilla()
    assert MIO in robot.dicho()


def test_uno_del_trabajo_no_se_describe(robot):
    p = partida(robot)
    v = _coche(p)
    ops = [texto(o) for o in p.sis.aspecto_vehiculos.opciones_de(v, v.nombre, tuyo=False)]
    assert len(ops) == 1 and ops[0].startswith("Cómo es por fuera")


def test_se_guarda_en_la_calle_y_en_el_garaje(robot):
    p = partida(robot)
    v = _mio(p)
    p.sis.aspecto_vehiculos.poner(v, MIO)
    d = {}
    p.mis_a_dict(d)
    d = json.loads(json.dumps(d))
    assert d["mis_vehiculos"][0]["aspecto"] == MIO
    p.quitar_vehiculo(v)
    p.mis_cargar(d)
    nuevo = p._reponer_mis_vehiculos()[0]
    assert p.sis.aspecto_vehiculos.propio(nuevo) == MIO
    ficha = p._ficha_garaje(nuevo)
    assert ficha["aspecto"] == MIO and "aspecto" in misvehiculos.FICHA
    p.sis.aspecto_vehiculos.poner(ficha, "")
    assert "aspecto" not in ficha


def test_una_partida_de_antes_y_un_modelo_sin_el_dato(robot):
    p = partida(robot)
    v = p._veh_de_dict({"modelo": "sedan", "x": p.j.x, "y": p.j.y, "aspecto": 5})
    assert v.aspecto_propio == "" and p.sis.aspecto_vehiculos.texto(v)
    v.modelo = {k: x for k, x in v.modelo.items() if k != "aspecto"}
    assert not p.sis.aspecto_vehiculos.texto(v) and len(p.sis.aspecto_vehiculos.opciones_de(v, "x")) == 1
    j = Jugador()
    j.de_dict({k: x for k, x in p.j.a_dict().items() if k != "av_red"})
    assert j.aspecto_vehiculos.red == {}


def test_un_barco_tuyo(robot):
    p = partida(robot)
    b = {"modelo": "velero", "nombre": "Brisa", "salud": 100, "en": ""}
    p.j.barcos.append(b)
    p.sis.aspecto_vehiculos.menu_barco(b)
    assert any(p.modelos["velero"]["aspecto"] in texto(o) for o in robot.app.pila[-1].opciones)
    elegir(robot, "Escribir tu propia")
    _escribe(robot, MIO)
    assert b["aspecto"] == MIO and any(MIO in texto(o) for o in robot.app.pila[-1].opciones)


def test_en_la_calle_de_un_servidor(robot, monkeypatch):
    p = partida(robot)
    av = p.sis.aspecto_vehiculos
    v = _coche(p)
    v.aspecto_propio, v.id_red = MIO, 77
    monkeypatch.setattr(p, "en_servidor", True, raising=False)
    av._al_tiempo()
    copia = SimpleNamespace(modelo=p.modelos["sedan"], id_red=77)      # vuelve a crearse con lo que sabe el servidor
    assert av.propio(copia) == MIO and av.propio({"id": 77, "modelo": "sedan"}) == MIO
    assert not av.propio({"id": 77, "modelo": "moto"}) and not av.propio({"id": 78, "modelo": "sedan"})
    assert av.a_la_ficha({"id": 77, "modelo": "sedan"}) == {"aspecto": MIO} and not p.j.aspecto_vehiculos.red
    monkeypatch.setattr(p, "en_servidor", False, raising=False)
