"""1.8.4, foro: el baúl de la herencia que te llevas a casa, las misiones de cada época en la lista y en el diario, las
escenas con voces que siguen solas hasta el final (voces_seguidas) y la frase de la escena en la ventana del juego."""
import os

import pygame

from juego import config, epocas, menus_juego, opciones_dep, voces
from juego.menus import Dialogo, Menu


def _partida(robot, **opciones):
    p = robot.nueva_partida()
    for k, v in dict(dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada"), **opciones).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.personas = []
    p.t_poblar = 1e9
    p.mision = None
    return p


def _oir(robot):
    reg = robot.app.voz.registro
    out = " | ".join(reg)
    del reg[:]
    return out


def _cerrar(robot):
    while robot.app.pila[-1] is not robot.p:
        robot.app.cerrar(robot.app.pila[-1])


def _casas(p, n=1):
    casas = [l for l in p.lugares.values() if l.tipo == "casa" and l.mapa == "puerto_bravo"][:n]
    for c in casas:
        if c.id not in p.j.propiedades:
            p.j.propiedades.append(c.id)
    return casas


def _con_baul(p):
    if "nc00" not in p.completadas:
        p.completadas.append("nc00")
    l = epocas.lugar_baul(p)
    assert l is not None and l.id == "pb_baul_new_calder"
    return l


def _textos(menu):
    return [o.texto for o in menu.opciones]


def _elegir(robot, menu, empieza):
    o = next(o for o in menu.opciones if o.texto.startswith(empieza))
    o.accion()


# ====================================================================== opciones
def test_las_opciones_nuevas():
    assert config.POR_DEFECTO["epoca_baul_casa"] is True and "epoca_baul_casa" in opciones_dep.FOTO
    assert config.POR_DEFECTO["epoca_misiones"] == "epoca" and config.OPCIONES["epoca_misiones"] == ["epoca", "todas"]
    assert config.POR_DEFECTO["voces_seguidas"] is True
    vistas = {}

    def lista_p(clave, nombre, valores, ayuda, depende=None):
        vistas[clave] = ayuda
        return clave

    def si_no(clave, nombre, ayuda, depende=None):
        vistas[clave] = ayuda
        return clave
    epocas.opciones(lista_p, si_no, opciones_dep.Depende)
    assert len(vistas["epoca_baul_casa"]) > 100 and len(vistas["epoca_misiones"]) > 100


def test_voces_seguidas_esta_en_la_seccion_de_voz(robot):
    robot.nueva_partida()
    robot.app.cfg["voces_grabadas"] = True
    m = menus_juego.opciones(robot.app, abrir=False)
    voz = next(o for o in m.opciones if o.texto.startswith("Voz"))
    voz.accion()
    textos = _textos(robot.app.pila[-1])
    assert any(t.startswith("Reproducir los diálogos seguidos hasta el final") for t in textos)


# ====================================================================== el baúl de la herencia
def test_el_baul_a_casa_y_de_vuelta(robot):
    p = _partida(robot, epoca_equipo="armas")
    l = _con_baul(p)
    casa = _casas(p)[0]
    p.j.baul_epoca = {"armas": {"1929": {"nc_tambor": {"cargador": 50, "reserva": 100}}}, "objetos": {}, "arma": {}, "vistas": []}
    # en la notaría: el diario, mirar dentro y llevártelo
    __import__("juego.menus_lugares", fromlist=["x"]).salida(p, l)
    textos = _textos(robot.app.pila[-1])
    assert any("diario" in t for t in textos) and any(t.startswith("Abrir el baúl y mirar dentro") for t in textos)
    _oir(robot)
    _elegir(robot, robot.app.pila[-1], "Llevarte el baúl a casa")
    assert epocas.casa_baul(p) is casa and "furgoneta" in _oir(robot)
    assert robot.app.pila[-1] is p
    # en la notaría ya no se abre: dice dónde está
    __import__("juego.menus_lugares", fromlist=["x"]).salida(p, l)
    textos = _textos(robot.app.pila[-1])
    assert not any("diario de tu" in t for t in textos) and any("está en" in t for t in textos)
    _cerrar(robot)
    # en casa: abrirlo, mirar dentro (los recuerdos y lo guardado) y devolverlo
    ops = epocas.opciones_casa(p, casa, __import__("juego.menus", fromlist=["x"]).Opcion)
    assert len(ops) == 1
    ops[0].accion()
    mb = robot.app.pila[-1]
    assert any(t.startswith("Abrir el baúl y mirar dentro") for t in _textos(mb))
    _elegir(robot, mb, "Abrir el baúl y mirar dentro")
    dentro = _textos(robot.app.pila[-1])
    assert any(t.startswith("Los recuerdos de la herencia") and "diario" in t for t in dentro)
    assert any("se queda en el baúl" in t for t in dentro)            # el arma de 1929, con «armas», no sale en el presente
    robot.app.cerrar(robot.app.pila[-1])
    _elegir(robot, mb, "Devolver el baúl a la notaría")
    assert epocas.casa_baul(p) is None
    assert p.j.baul_epoca["armas"]["1929"]["nc_tambor"] == {"cargador": 50, "reserva": 100}      # no se pierde nada
    assert epocas.opciones_casa(p, casa, __import__("juego.menus", fromlist=["x"]).Opcion) == []


def test_sin_casa_se_queda_en_la_notaria(robot):
    p = _partida(robot)
    _con_baul(p)
    p.j.propiedades = [i for i in p.j.propiedades if not (p.lug(i) and p.lug(i).tipo == "casa")]
    _oir(robot)
    epocas._elegir_casa(p)
    assert epocas.casa_baul(p) is None and "notaría" in _oir(robot)


def test_con_varias_casas_eliges(robot):
    p = _partida(robot)
    _con_baul(p)
    casas = _casas(p, 2)
    assert len(casas) == 2
    epocas._elegir_casa(p)
    m = robot.app.pila[-1]
    assert isinstance(m, Menu) and len([o for o in m.opciones if o.accion and not o.texto.startswith("Volver")]) >= 2
    _elegir(robot, m, p.nombre_lugar(casas[1]))
    assert epocas.casa_baul(p) is casas[1]


def test_vender_la_casa_o_quitar_la_opcion_lo_devuelve_a_la_notaria(robot):
    p = _partida(robot)
    _con_baul(p)
    casa = _casas(p)[0]
    epocas.llevar_a_casa(p, casa)
    assert epocas.casa_baul(p) is casa
    p.cfg["epoca_baul_casa"] = False
    assert epocas.casa_baul(p) is None
    p.cfg["epoca_baul_casa"] = True
    p.j.propiedades.remove(casa.id)
    assert epocas.casa_baul(p) is None


def test_al_cerrar_el_diario_vuelves_a_tu_casa(robot):
    p = _partida(robot)
    _con_baul(p)
    casa = _casas(p)[0]
    epocas.llevar_a_casa(p, casa)
    # desde casa se abre el diario y se llega a 1929
    epocas.viajar_desde_casa(p, casa)
    assert p.mundo.id == "new_calder"
    # al cerrarlo, a casa
    _oir(robot)
    __import__("juego.menus_lugares", fromlist=["x"]).salida(p, p.lugares["nc_volver"])
    _elegir(robot, robot.app.pila[-1], "Cerrar el diario")
    assert p.mundo.id == "puerto_bravo" and abs(p.j.x - casa.x) < 1 and abs(p.j.y - casa.y) < 1
    assert "vuelves a estar en" in _oir(robot)


def test_sacar_lo_que_se_puede_tener_aqui(robot):
    p = _partida(robot, epoca_equipo="todo")
    _con_baul(p)
    p.j.baul_epoca = {"armas": {"1929": {"nc_tambor": {"cargador": 50, "reserva": 100}}}, "objetos": {"1929": [{"id": "nc_petaca"}]}, "arma": {}, "vistas": []}
    p.j.mochila = []
    hecho, _ = epocas.sacar(p, "1929", "objeto", {"id": "nc_petaca"})
    assert hecho and [x["id"] for x in p.j.mochila] == ["nc_petaca"]
    hecho, _ = epocas.sacar(p, "1929", "arma", "nc_tambor")             # con «todo», también el arma de 1929
    assert hecho and "nc_tambor" in p.j.armas and not epocas.cosas_baul(p)
    p.cfg["epoca_equipo"] = "armas"
    p.j.baul_epoca["armas"]["1929"] = {"nc_tambor": {"cargador": 1, "reserva": 1}}
    del p.j.armas["nc_tambor"]
    hecho, frase = epocas.sacar(p, "1929", "arma", "nc_tambor")
    assert not hecho and "1929" in frase and epocas.cosas_baul(p)


def test_en_casa_lo_pueden_robar_pero_no_los_recuerdos(robot):
    p = _partida(robot)
    _con_baul(p)
    casa = _casas(p)[0]
    p.j.baul_epoca = {"armas": {"1929": {"nc_tambor": {"cargador": 50, "reserva": 100}}}, "objetos": {}, "arma": {}, "vistas": []}
    assert epocas.al_robo_casa(p, casa.id) == ""                         # en la notaría, nadie lo toca
    epocas.llevar_a_casa(p, casa)
    epocas.AJ.n["robo_baul_pct"] = 100                                  # siempre (pruebas/conftest.py lo deja como estaba)
    frase = epocas.al_robo_casa(p, casa.id)
    assert "baúl" in frase and not epocas.cosas_baul(p)
    epocas.AJ.n["robo_baul_pct"] = 0                                    # y con el porcentaje a cero, nunca
    p.j.baul_epoca["armas"] = {"1929": {"nc_tambor": {"cargador": 50, "reserva": 100}}}
    assert epocas.al_robo_casa(p, casa.id) == "" and epocas.cosas_baul(p)
    assert epocas.recuerdos_txt(p, epocas.lugar_baul(p))                 # el diario y lo demás siguen ahí
    # el robo de la noche también mira la casa del baúl, aunque no tenga armario usado
    assert casa.id in (getattr(p.j, "almacen", None) or {}) or epocas.casa_baul(p) is casa


def test_partida_antigua_sin_baul(robot):
    p = _partida(robot)
    _con_baul(p)
    del p.j.baul_epoca
    assert epocas.casa_baul(p) is None
    d = p.j.a_dict()
    assert isinstance(d.get("baul_epoca"), dict)


# ====================================================================== misiones de cada época
def test_misiones_solo_de_tu_epoca(robot):
    p = _partida(robot)
    disp = [{"id": "a", "lugar": "nc_casa_ugarte"}, {"id": "b", "lugar": "ayuntamiento"}]
    vistas, otras = epocas.filtrar_misiones(p, disp)
    assert [m["id"] for m in vistas] == ["b"] and otras == 1
    l = p.lugares["nc_volver"]
    p.cambiar_mapa("new_calder", l.x, l.y)
    vistas, otras = epocas.filtrar_misiones(p, disp)
    assert [m["id"] for m in vistas] == ["a"] and otras == 1
    p.cfg["epoca_misiones"] = "todas"
    vistas, otras = epocas.filtrar_misiones(p, disp)
    assert len(vistas) == 2 and otras == 0
    assert "otra época" in epocas.otras_epocas_txt(p, 3)


# ====================================================================== escenas seguidas
class _Canal:
    def __init__(self):
        self.activo = True

    def parar(self):
        self.activo = False


def _escena(app, monkeypatch, n=3, voces_lista=True):
    canales = []

    def sonar(a, r):
        c = _Canal()
        canales.append(c)
        return c
    monkeypatch.setattr(voces, "sonar", sonar)
    sonidos = []
    original = app.son
    monkeypatch.setattr(app, "son", lambda nombre, **kw: (sonidos.append(nombre), original(nombre, **kw))[1])
    ruta = os.path.join("data", "voces", "historia_principal_es", "x.ogg")
    lineas = [("Encarna", f"Frase {k}.") for k in range(n)]
    e = Dialogo(app, lineas, voces=[ruta] * n if voces_lista else None, escena=True)
    app.abrir(e)
    return e, canales, sonidos


def test_las_frases_grabadas_siguen_solas(app, monkeypatch):
    app.cfg["voces_grabadas"] = True
    app.cfg["voces_seguidas"] = True
    e, canales, sonidos = _escena(app, monkeypatch)
    assert e.seguida() and e.i == 0
    e.actualizar(1.0)
    assert e.i == 0                                   # suena la primera
    canales[-1].activo = False
    e.actualizar(0.1)
    e.actualizar(0.5)
    assert e.i == 1 and len(canales) == 2             # acabada, la siguiente sola
    assert sonidos.count("dialogo") == 1              # el aviso, solo al empezar
    assert "Frase 1" in app.voz.historial[-1]         # al historial (y al braille)
    assert app.texto_ventana().endswith("Frase 1.")   # y a la ventana, como unos subtítulos
    # Espacio la para; Intro sigue
    app.inyectar(pygame.K_SPACE)
    assert e.pausado
    canales[-1].activo = False
    e.actualizar(2.0)
    assert e.i == 1
    app.inyectar(pygame.K_RETURN)
    assert not e.pausado and e.i == 2
    canales[-1].activo = False
    e.actualizar(0.1)
    e.actualizar(0.5)
    assert e not in app.pila                          # se acaba sola
    assert app.subtitulo is None


def test_sin_la_opcion_como_antes(app, monkeypatch):
    app.cfg["voces_grabadas"] = True
    app.cfg["voces_seguidas"] = False
    e, canales, sonidos = _escena(app, monkeypatch)
    canales[-1].activo = False
    e.actualizar(3.0)
    assert e.i == 0 and not e.seguida()
    app.inyectar(pygame.K_DOWN)
    assert e.i == 1 and sonidos.count("dialogo") == 2
    app.inyectar(pygame.K_ESCAPE)
    assert e not in app.pila


def test_con_el_lector_la_frase_sin_grabar_espera(app, monkeypatch):
    app.cfg["voces_grabadas"] = True
    app.cfg["voces_seguidas"] = True
    app.voz.sapi = False
    e, canales, _ = _escena(app, monkeypatch, voces_lista=False)
    assert not e.seguida()                            # sin grabaciones y con lector: a mano
    app.cerrar(e)
    e, canales, _ = _escena(app, monkeypatch)
    e.voces[1] = None                                 # la segunda no está grabada: la lee el lector
    canales[-1].activo = False
    e.actualizar(0.1)
    e.actualizar(0.5)
    assert e.i == 1
    assert e.i == 1 and e._estimada > 1.2             # no se sabe cuándo acaba el lector: se le da el rato de leerla
    e.actualizar(e._estimada)
    e.actualizar(Dialogo.PAUSA + 0.01)
    assert e.i == 2                                   # y sigue sola, como dice al empezar (issue 136)


def test_con_la_voz_de_windows_sigue_sola(app, monkeypatch):
    app.cfg["voces_grabadas"] = True
    app.cfg["voces_seguidas"] = True
    monkeypatch.setattr(app.voz, "sapi", True)
    estado = {"habla": True}
    monkeypatch.setattr(app.voz, "hablando", lambda: estado["habla"])
    e, _, _ = _escena(app, monkeypatch, voces_lista=False)
    assert e.seguida()
    e.actualizar(0.5)
    assert e.i == 0
    estado["habla"] = False
    e.actualizar(0.1)
    e.actualizar(0.5)
    assert e.i == 1


def test_la_ventana_muestra_la_frase_aunque_lleguen_otros_mensajes(app, monkeypatch):
    app.cfg["voces_grabadas"] = True
    app.cfg["voces_seguidas"] = False
    e, _, _ = _escena(app, monkeypatch)
    app.voz.decir("Un mensaje de otro jugador.")
    assert app.voz.ultimo() == "Un mensaje de otro jugador."
    assert app.texto_ventana() == "Encarna: Frase 0. Pulsa Intro para continuar."
    app.cerrar(e)
    assert app.texto_ventana() == app.voz.ultimo()
