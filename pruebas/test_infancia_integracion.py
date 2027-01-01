"""La infancia usa la interfaz real y conserva el comienzo adulto y las partidas."""
import copy
from types import SimpleNamespace

import pygame
import pytest

from juego import ciclo_vida as C, encuentros as E, i18n, menus_infancia as MI, menus_vida as MV
from juego.infancia_actividades import Reglas
from juego.menus import Menu


def nueva(robot):
    app = robot.app
    app.cfg["vida_realista"] = False
    app.cfg["brotes_ficticios"] = False
    app.cfg["brotes_delictivos"] = False
    app.cfg["velocidad_edad"] = 1.0
    app.empezar_partida(None, infancia=True)
    return app.partida


def elegir(app, texto):
    m = app.pila[-1]
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith(texto))
    m.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0, unicode=""))
    return m


def test_nacer_abre_cuidados_y_no_la_historia_adulta(robot):
    p = nueva(robot)
    assert isinstance(p.app.pila[-1], MI.MenuInfancia)
    assert p.sis.infancia.edad == 0
    assert p.misiones_disponibles() == []
    assert any(o.texto == "Ir a la guardería con tu familiar" for o in p.app.pila[-1].opciones)
    assert not any("paintball" in o.texto for o in p.app.pila[-1].opciones)
    assert p.j.infancia.datos["fase"] == "infancia"


def test_escape_y_las_llamadas_directas_no_abren_el_mundo_adulto(robot):
    p = nueva(robot)
    menu = p.app.pila[-1]
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is menu
    antes = (p.j.x, p.j.y, p.j.salud, p.t, p.dia)
    p.app.pila[:] = [p]
    p.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=""))
    assert isinstance(p.app.pila[-1], MI.MenuInfancia)
    p.app.pila[:] = [p]
    p.actualizar(.05)
    assert isinstance(p.app.pila[-1], MI.MenuInfancia)
    assert (p.j.x, p.j.y, p.j.salud, p.t, p.dia) == antes


def test_cargar_infancia_conserva_progreso_y_no_repite_la_intro_adulta(robot):
    p = nueva(robot)
    C.cuerpo(p)["edad_dias"] = 12 * C.ANIO
    p.j.infancia.datos.update(amistad=37, asistencias=18, vales=9)
    p.j.hab["punteria"] = 123
    datos = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(datos)
    q = p.app.partida
    assert isinstance(q.app.pila[-1], MI.MenuInfancia)
    assert q.sis.infancia.edad == 12
    assert q.j.infancia.datos["amistad"] == 37
    assert q.j.infancia.datos["asistencias"] == 18
    assert q.j.infancia.datos["vales"] == 9
    assert q.j.hab["punteria"] == 123


def test_guardado_en_otro_idioma_conserva_identificadores_de_infancia(robot, monkeypatch):
    p = nueva(robot)
    p.j.infancia.datos["ultima_actividad"] = "laser_tag"
    p.j.infancia.datos["actividad_grupos"] = ["premio_juegos"]
    datos = copy.deepcopy(p.a_dict())
    anterior = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        p.app.empezar_partida(datos)
        q = p.app.partida
        assert q.j.infancia.datos["ultima_actividad"] == "laser_tag"
        assert q.j.infancia.datos["actividad_grupos"] == ["premio_juegos"]
        assert q.app.pila[-1].titulo.startswith("Your childhood.")
    finally:
        i18n.cargar(anterior)


def test_el_reto_exige_responder_y_no_paga_dos_veces(robot, monkeypatch):
    p = nueva(robot)
    s = p.sis.infancia
    C.cuerpo(p)["edad_dias"] = 10 * C.ANIO
    menu = p.app.pila[-1]
    menu.refrescar(False)
    ficha = next(a for a in Reglas(p.datos["infancia_actividades"]).opciones(s.edad) if a["id"] == "laser_tag")
    monkeypatch.setattr(MI, "pregunta", lambda *a: ("Blanco a la izquierda", ["izquierda", "derecha"], 0))
    MI.actividad(s, ficha, menu)
    assert s.datos.get("vales", 0) == 0
    elegir(p.app, "derecha")
    assert s.datos.get("vales", 0) == 0
    MI.actividad(s, ficha, menu)
    reto = p.app.pila[-1]
    accion_vieja = reto.opciones[0].accion
    elegir(p.app, "izquierda")
    assert s.datos["vales"] == ficha["premios"]
    xp = p.j.hab["punteria"]
    accion_vieja()
    assert p.j.hab["punteria"] == xp
    assert s.datos["vales"] == ficha["premios"]
    MI.actividad(s, ficha, menu)
    elegir(p.app, "izquierda")
    assert p.j.hab["punteria"] == xp
    assert s.datos["vales"] == ficha["premios"]


def test_premios_se_cambian_una_sola_vez(robot):
    p = nueva(robot)
    p.j.infancia.datos["vales"] = 7
    antes = p.j.dinero
    menu = p.app.pila[-1]
    menu.premios()
    assert p.j.dinero == antes + 7
    assert p.j.infancia.datos["vales"] == 0
    menu.premios()
    assert p.j.dinero == antes + 7


def test_personaje_de_serie_tiene_inicio_infantil_opcional(robot, monkeypatch):
    llamadas = []
    monkeypatch.setattr(robot.app, "empezar_partida", lambda *a, **kw: llamadas.append((a, kw)))
    MV.elegir_personaje(robot.app, infancia=True)
    menu = robot.app.pila[-1]
    menu.opciones[0].accion()
    if not llamadas:
        robot.app.pila[-1].opciones[0].accion()
    assert len(llamadas) == 1
    assert llamadas[0][1]["infancia"] is True


@pytest.mark.parametrize("entrada", ["crear", "guardado"])
def test_personajes_propios_conservan_la_ruta_infantil(robot, monkeypatch, entrada):
    capturado, llamadas = {}, []
    def crear(*a, **kw):
        capturado.update(kw)
    monkeypatch.setattr(robot.app, "empezar_partida", lambda *a, **kw: llamadas.append(kw))
    monkeypatch.setattr(MV, "crear_personaje" if entrada == "crear" else "personajes_guardados", crear)
    MV.elegir_personaje(robot.app, infancia=True)
    elegir(robot.app, "Crear tu propio personaje" if entrada == "crear" else "Tus personajes guardados")
    callback = capturado["al_terminar" if entrada == "crear" else "al_elegir"]
    personaje = {"id": "propio", "nombre": "Luz", "genero": "m"}
    callback(personaje)
    assert llamadas == [{"personaje": personaje, "infancia": True}]
    assert personaje == {"id": "propio", "nombre": "Luz", "genero": "m"}


def test_la_ruta_adulta_normal_no_activa_infancia(robot):
    robot.nueva_partida()
    p = robot.app.partida
    assert not p.sis.infancia.activa()
    assert not isinstance(p.app.pila[-1], MI.MenuInfancia)


def test_inventario_elige_pies_y_cierra_los_menus_de_armas(robot):
    from juego import combate_sin_armas
    robot.nueva_partida()
    p = robot.app.partida
    p.j.armas = {}
    p.j.arma = "punos"
    robot.tecla(pygame.K_i)
    elegir(p.app, "Armas")
    elegir(p.app, "Cuerpo a cuerpo")
    armas = p.app.pila[-1]
    assert any(o.texto.startswith("Combate sin armas") for o in armas.opciones)
    elegir(p.app, "Combate sin armas")
    elegir(p.app, "Pies: dar patadas")
    assert p.app.pila[-1] is p
    assert p.j.arma == "punos"
    assert combate_sin_armas.estilo(p.j) == "patadas"
    assert p.arma()["nombre"] == "Patadas"


def test_rutina_por_fotogramas_se_puede_pausar_guardar_y_reanudar(robot):
    p = nueva(robot)
    menu = p.app.pila[-1]
    assert p.sis.infancia.programar_anio()
    robot.frames(2)
    assert p.dia == 3
    menu.pausar_avance()
    pendiente = p.j.infancia.datos["avance"]["restante"]
    robot.frames(5)
    assert p.dia == 3
    datos = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(datos)
    q = p.app.partida
    assert q.j.infancia.datos["avance"]["restante"] == pendiente
    assert q.j.infancia.datos["avance"]["pausado"]
    q.app.pila[-1].pausar_avance()
    robot.frames(1)
    assert q.dia == 4
    assert q.j.infancia.datos["avance"]["restante"] == pendiente - 1440

class AzarColores:
    def __init__(self):
        self.colores = iter([2, 0, 1])

    def randrange(self, limite):
        assert limite == 3
        return next(self.colores)

    def randint(self, *args):
        raise AssertionError("El club juvenil debe usar memoria, no una suma")


def preparar_club(robot, monkeypatch):
    p = nueva(robot)
    C.cuerpo(p)["edad_dias"] = 12 * C.ANIO
    p.cfg["horarios"] = "todo"
    p.dia = 1
    p.reloj = E.horario_local(p, p.lugares["centro_civico"])[0] * 60
    monkeypatch.setattr(MI, "random", SimpleNamespace(Random=AzarColores))
    menu = p.app.pila[-1]
    menu.refrescar(False)
    return p, menu


def test_el_club_juvenil_utiliza_el_reto_de_colores():
    titulo, opciones, correcta = MI.pregunta("club_juvenil", AzarColores())
    assert titulo == "Recuerda: verde, rojo, azul. ¿Cuál era el segundo color?"
    assert opciones == ["rojo", "azul", "verde"] and correcta == 0


def test_club_con_teclado_practica_premio_y_guardado_nativos(robot, monkeypatch):
    p, menu = preparar_club(robot, monkeypatch)
    s = p.sis.infancia
    antes = p.reloj, p.j.hab["punteria"], p.j.dinero, p.j.x, p.j.y
    menu.i = next(i for i, o in enumerate(menu.opciones) if o.texto.startswith("Jugar a la memoria"))
    robot.tecla(pygame.K_F1)
    assert "dos vales" in robot.dicho()
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1].titulo.startswith("Recuerda:")
    elegir(p.app, "azul")
    assert p.reloj == antes[0] + 60 and s.datos["vales"] == 0
    assert p.j.hab["punteria"] == antes[1]
    elegir(p.app, "Jugar a la memoria")
    elegir(p.app, "rojo")
    assert p.reloj == antes[0] + 120
    assert p.j.hab["punteria"] == antes[1] + 2 and s.datos["vales"] == 2
    assert (p.j.dinero, p.j.x, p.j.y) == antes[2:]
    datos = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(datos)
    q = p.app.partida
    assert isinstance(q.app.pila[-1], MI.MenuInfancia)
    assert q.sis.infancia.realizar("recreativos")["premios"] == 3
    assert q.j.infancia.datos["vales"] == 5 and q.j.hab["punteria"] == antes[1] + 4


@pytest.mark.parametrize("cambio", ["cerrado", "historia", "sin_salidas", "avance", "cubierto", "salir", "sucesor"])
def test_el_reto_juvenil_revalida_sus_condiciones_al_contestar(robot, monkeypatch, cambio):
    p, menu = preparar_club(robot, monkeypatch)
    elegir(p.app, "Jugar a la memoria")
    reto = p.app.pila[-1]
    accion = reto.opciones[0].accion
    if cambio == "cerrado":
        p.reloj = E.horario_local(p, p.lugares["centro_civico"])[1] * 60
    elif cambio == "historia":
        monkeypatch.setattr(p, "lugar_abierto", lambda lugar: False)
    elif cambio == "sin_salidas":
        p.j.infancia.datos["sin_salidas_dia"] = p.dia
    elif cambio == "avance":
        assert p.sis.infancia.programar_anio()
    elif cambio == "cubierto":
        p.app.abrir(Menu(p.app, "Otra ventana", []))
    elif cambio == "salir":
        p.app.cerrar(reto)
    else:
        anterior = p.j
        p.j = copy.deepcopy(anterior)
    calendario = p.dia, p.reloj
    datos, hab = copy.deepcopy(p.j.infancia.datos), copy.deepcopy(p.j.hab)
    accion()
    assert (p.dia, p.reloj) == calendario
    assert p.j.infancia.datos == datos and p.j.hab == hab


def test_solo_compras_acompanadas_y_el_club_cerrado_no_abre_un_reto(robot, monkeypatch):
    p, menu = preparar_club(robot, monkeypatch)
    p.reloj = E.horario_local(p, p.lugares["centro_civico"])[1] * 60 - 59
    antes = p.reloj, p.j.dinero, p.j.hambre, p.j.sed
    elegir(p.app, "Jugar a la memoria")
    espera = p.app.pila[-1]
    assert espera is not menu and "próxima apertura" in espera.titulo
    assert any(o.texto == "Esperar a que esta actividad esté disponible" for o in espera.opciones)
    elegir(p.app, "Volver a tu infancia")
    assert p.app.pila[-1] is menu
    assert (p.reloj, p.j.dinero, p.j.hambre, p.j.sed) == antes
    compras = {o.texto for o in menu.opciones if o.texto.startswith(("Pedir ", "Comprar "))}
    assert compras == {"Comprar comida con tu familiar en Lyons", "Comprar dulces con tu familiar",
                       "Comprar pescado y patatas con tu familiar", "Comprar juguetes en la juguetería"}
    assert p.lugares["centro_civico"].get("carta") == "cafeteria"


def test_las_nuevas_salidas_y_su_ayuda_se_oyen_en_ingles(robot, monkeypatch):
    p = nueva(robot)
    datos = copy.deepcopy(p.a_dict())
    C.cuerpo(p)["edad_dias"] = 8 * C.ANIO
    datos = copy.deepcopy(p.a_dict())
    anterior = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        p.app.empezar_partida(datos)
        q = p.app.partida
        menu = q.app.pila[-1]
        nombres = [o.texto for o in menu.opciones]
        assert "Visit Alameda Park with your guardian" in nombres
        assert "Play at the Alameda playground with your guardian" in nombres
        assert not any("youth club" in nombre for nombre in nombres)
        menu.i = nombres.index("Play at the Alameda playground with your guardian")
        robot.tecla(pygame.K_F1)
        assert "One hour of supervised play" in robot.dicho()
        C.cuerpo(q)["edad_dias"] = 12 * C.ANIO
        menu.refrescar(False)
        assert "Play a memory game at the community center youth club" in [o.texto for o in menu.opciones]
    finally:
        i18n.cargar(anterior)
