"""Issue 171, primera fase: el contrato de paridad en línea, el piloto del GPS en el agua frente a las correcciones de
posición, la alarma del vehículo que no se instala dos veces y las peticiones de los tuyos que siempre se pueden contestar.

Lo que cubre esta prueba, por su nombre en la lista (data/datos/contenido_en_linea.json): banda_viva, piloto_agua,
comunidad_servidor, y en lo que nunca se juega en línea, clima, prestamos, tiempo_real y ventanillas_carretera."""
import json
import math
import os
import random
import re
from types import SimpleNamespace

import pygame
import pytest

from juego import config, contenido, paridad, piloto_vehiculos as PV, robo_vehiculos as RB, sistemas, trucos_mundo, rutas
from juego import banda_viva as BV
from juego.menus import Opcion
from servidor import contenido as SC, paridad as SP

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _datos():
    with open(os.path.join(rutas.DATOS, "contenido_en_linea.json"), encoding="utf-8") as f:
        return json.load(f)


def _perfil(nombre):
    m = SC.matriz_de({"perfil_contenido": nombre})
    return {"v": 1, "perfil": nombre, "nivel": SC.nivel_de(m), "sis": m, "limites": {}}


# ====================================================================== 1. el contrato de paridad
def test_cada_sistema_tiene_su_contrato_entero():
    d = _datos()
    todos = paridad.fichas(d)
    assert len(todos) == len({e["id"] for e in todos}) >= 48 + 10
    for e in todos:
        est = paridad.estado(e)
        assert est in paridad.ESTADOS and e.get("estado") == est, e["id"]
        assert re.fullmatch(r"\d+\.\d+(\.\d+)?", str(e.get("version", ""))), e["id"]
        assert e.get("version_cambio", "") == "" or re.fullmatch(r"\d+\.\d+\.\d+", e["version_cambio"]), e["id"]
        assert e.get("entrada"), e["id"]
        if est in ("partial", "offline_by_design", "not_applicable"):
            assert e.get("motivo"), ("le falta el motivo", e["id"])
        if est in ("online", "private", "partial"):
            assert e.get("prueba"), ("lo que se juega en línea necesita su prueba", e["id"])
        if e.get("prueba"):                                     # la prueba existe y nombra lo que cubre
            ruta = os.path.join(RAIZ, e["prueba"])
            assert os.path.isfile(ruta), (e["id"], e["prueba"])
            with open(ruta, encoding="utf-8") as f:
                texto = f.read()
            assert any(re.search(r"\b" + re.escape(x) + r"\b", texto) for x in [e["id"]] + list(e.get("sistemas") or ())), (e["id"], e["prueba"])
    nuevos = {e["id"] for e in todos}
    for ident in ("palmares", "clasificaciones", "torre", "llamar_encargado", "piloto_agua", "carretera", "carretera_a_pie", "parque_rampas", "trailers",
                  "azar", "banda_viva", "alcaldia", "golpes_preparados"):
        assert ident in nuevos, ident


def _puertas_del_codigo():
    """Cada identificador que el código pasa a contenido.permite, puerta, fuera, juega, comun, opciones_fuera o motivo."""
    patron = re.compile(r"contenido\.(?:permite|puerta|fuera|juega|comun|opciones_fuera|motivo|cap_de)\(\s*[\w.]+\s*,\s*\"([a-z_0-9]+)\"")
    vistas = set()
    for carpeta in ("juego",):
        for nombre in os.listdir(os.path.join(RAIZ, carpeta)):
            if nombre.endswith(".py"):
                with open(os.path.join(RAIZ, carpeta, nombre), encoding="utf-8") as f:
                    vistas |= set(patron.findall(f.read()))
    return vistas


def test_ninguna_puerta_ni_capacidad_queda_fuera_de_la_lista():
    d = _datos()
    ids = {e["id"] for e in paridad.fichas(d)}
    en_lista = {s for e in d["contenido_en_linea"] for s in e["sistemas"]}
    assert set(contenido.SISTEMAS) <= en_lista, sorted(set(contenido.SISTEMAS) - en_lista)
    assert set(contenido.CAPACIDADES) <= {e["capacidad"] for e in d["contenido_en_linea"]}
    puertas = _puertas_del_codigo()
    assert len(puertas) > 40                                   # la búsqueda encuentra lo que hay
    sueltas = {x for x in puertas if x not in en_lista and x not in ids and x not in contenido.CAPACIDADES}
    assert not sueltas, ("puertas sin ficha en contenido_en_linea.json", sorted(sueltas))


def test_el_perfil_minimo_es_el_que_sale_de_los_perfiles_del_servidor():
    for e in _datos()["contenido_en_linea"]:
        if e["estado"] in paridad.FUERA:
            assert e["perfil_min"] == "ninguno", e["id"]
            continue
        caps = [] if e.get("ya") else [e["capacidad"]] + [contenido.SISTEMAS[s] for s in e["sistemas"]]
        esperado = next(pf for pf in paridad.PERFILES if all(SC.PREAJUSTES[pf][c] != "no" for c in caps))
        assert e["perfil_min"] == esperado, (e["id"], e["perfil_min"], esperado)
        # y el juego, con ese perfil, lo deja jugar
        vista = paridad.Vista(_perfil(esperado), dict(config.POR_DEFECTO), _datos())
        assert paridad.aqui(vista, e) in ("si", "parte"), e["id"]


def test_lo_que_ve_el_jugador_en_cada_servidor():
    d = _datos()
    cfg = dict(config.POR_DEFECTO)
    rol, basico, viejo = (paridad.Vista(_perfil("rol_completo"), cfg, d), paridad.Vista(_perfil("basico"), cfg, d), paridad.Vista(None, cfg, d))
    n_rol, n_bas = paridad.cuentas(rol, d), paridad.cuentas(basico, d)
    assert n_rol["si"] + n_rol["parte"] > n_bas["si"] + n_bas["parte"] and n_rol["nunca"] == n_bas["nunca"] > 5
    assert paridad.cuentas(viejo, d)["no"] == n_bas["no"]             # un servidor anterior: solo lo de siempre
    assert "Se juegan aquí" in paridad.resumen(rol, d)
    palmares = next(e for e in paridad.fichas(d) if e["id"] == "palmares")
    assert paridad.aqui(basico, palmares) == "parte" and "policía" in paridad.ayuda(basico, palmares)
    robos = next(e for e in paridad.fichas(d) if e["id"] == "robo_casas")
    assert paridad.aqui(basico, robos) == "no" and "apagado" in paridad.linea(basico, robos) and "quien lo lleva" in paridad.ayuda(basico, robos)
    carretera = next(e for e in paridad.fichas(d) if e["id"] == "carretera")
    assert paridad.aqui(rol, carretera) == "nunca" and "Por qué" in paridad.ayuda(rol, carretera)
    medida = paridad.Vista(_perfil("rol_completo"), dict(cfg, contenido_en_linea="basico"), d)      # el techo del jugador también cuenta
    assert paridad.cuentas(medida, d)["no"] == n_bas["no"]


@pytest.mark.parametrize("ident", ["carretera", "carretera_a_pie", "ventanillas_carretera", "trailers", "parque_rampas", "suenos_noche", "tiempo_real",
                                   "golpes_preparados", "clima", "prestamos", "alcaldia", "partidas_extremas"])
def test_lo_que_no_se_juega_en_linea_dice_por_que_en_su_puerta(ident):
    p = SimpleNamespace(en_servidor=True, cfg=dict(config.POR_DEFECTO), datos=_datos(),
                        sv={"info": {"contenido": _perfil("amigos")}, "funciones": ["contenido"]})
    e = contenido.entrada(p, ident)
    texto = contenido.fuera(p, ident)
    assert e is not None and texto and e["motivo"][:30] in texto, (ident, texto)
    assert contenido.fuera(SimpleNamespace(en_servidor=False), ident) == ""      # sin conexión, todo se juega


def test_la_guia_del_servidor_lleva_la_lista_con_cada_sistema():
    d = _datos()
    t = SP.html_paridad(3, d)
    assert t.startswith("<ul") and "<table" not in t           # una lista, que se lee bien con un lector; nada de tablas
    for e in paridad.fichas(d):
        import html
        assert html.escape(e["nombre"]) in t, e["id"]
    assert t.count("<li>") == len(paridad.fichas(d))
    assert SP.html_paridad(3) == t                              # la lee de la misma lista que el juego
    from herramientas import preparar_carpeta_servidor as PCS
    guia = "<!-- OPCIONES:INICIO -->x<!-- OPCIONES:FIN --><!-- ORDENES:INICIO --><!-- ORDENES:FIN -->"
    hecho = PCS.poner_bloques(guia)
    assert 'id="paridad"' in hecho and hecho.index('id="paridad"') < hecho.index("<!-- OPCIONES:FIN -->")
    con_marcas = guia + "<!-- PARIDAD:INICIO --><!-- PARIDAD:FIN -->"
    hecho = PCS.poner_bloques(con_marcas)
    assert hecho.index('id="paridad"') > hecho.index("<!-- PARIDAD:INICIO -->") and hecho.count('id="paridad"') == 1


def test_el_movil_y_la_lista_de_servidores_ensenan_la_lista(robot):
    from juego import menus_contenido as MC
    p = robot.nueva_partida()
    app = p.app
    vista = paridad.Vista(_perfil("rol_completo"), app.cfg, app.datos)
    o = MC.opcion_lista(app, vista, app.datos, "Lo que se juega en prueba")
    assert "sistema a sistema" in o.texto and "Se juegan aquí" in o.texto and o.ayuda
    o.accion()
    m = app.pila[-1]
    assert m.titulo == "Lo que se juega en prueba"
    textos = [x.texto for x in m.opciones]
    assert len(textos) == len(paridad.fichas(app.datos)) + 1
    assert any(t.startswith("Conducir la carretera entre localidades: solo sin conexión") for t in textos)
    assert all(x.ayuda for x in m.opciones)
    # en el móvil, en Datos y reglas de este servidor, con la partida en un servidor
    p.en_servidor = True
    p.sv = {"info": {"contenido": _perfil("rol_completo")}, "funciones": ["contenido"]}
    ops = MC.opciones_info(p)
    assert any("sistema a sistema" in x.texto for x in ops)


def test_en_un_servidor_la_salida_dice_por_que_no_se_conduce_la_carretera(robot):
    from juego import carretera
    p = robot.nueva_partida()
    p.en_servidor = True
    p.sv = {"info": {"contenido": _perfil("rol_completo")}, "funciones": ["contenido"]}
    ops = contenido.opciones_fuera(p, "carretera", Opcion, "Conducir la carretera")
    assert ops and "no se juega en este servidor" in ops[0].texto and "kilómetro" in ops[0].ayuda
    assert not carretera.conducible(p, SimpleNamespace(modelo={}))
    assert "recinto para ti solo" in contenido.fuera(p, "parque_rampas")
    assert "carretera" in contenido.fuera(p, "trailers")


def test_la_comunidad_servidor_y_lo_de_siempre_se_juegan_en_cualquier_servidor():
    d = _datos()
    vista = paridad.Vista(_perfil("basico"), dict(config.POR_DEFECTO), d)
    for ident in ("comunidad_servidor", "clasificaciones", "torre", "piloto_agua", "ajustes_servidor"):
        e = next(x for x in d["contenido_en_linea"] if x["id"] == ident)
        assert e.get("ya") and paridad.aqui(vista, e) == "si", ident


# ====================================================================== 2. el piloto del GPS en el agua
class _Mar:
    tipo, id, ancho, alto = "mar", "mar", 900.0, 900.0

    def __init__(self, islas):
        self.islas = islas

    def superficie(self, x, y):
        if x < 0 or y < 0 or x > self.ancho or y > self.alto:
            return "fuera"
        return "arena" if any(math.hypot(x - i["x"], y - i["y"]) <= i["r"] for i in self.islas) else "agua"

    def transitable(self, x, y):
        return self.superficie(x, y) == "agua"


class _P:
    """Lo que el piloto necesita de una partida."""

    def __init__(self, mundo, dest):
        self.cfg = {"piloto_todos": True, "piloto_gps": True}
        self.gps = {"dest": dest, "nombre": "la cala", "radio": 12.0}
        self.mundo = mundo
        self.dicho = []
        self.sonidos = []
        self.app = SimpleNamespace(son=lambda n, *a, **k: self.sonidos.append(n))
        self.combustible = True
        self.j = SimpleNamespace(stats={"metros_coche": 0.0}, veh=None)

    def decir(self, t, *a, **k):
        self.dicho.append(t)

    def piloto_puesto(self):
        return self.cfg["piloto_gps"]

    def truco(self, _):
        return False

    def gastar_combustible(self, v, dt):
        return self.combustible

    def vuelo_real(self):
        return False


def _barco(x, y, rumbo=0.0):
    return SimpleNamespace(modelo={"barco": True, "vel_max": 14.0, "acel": 3.0, "tono": 1.0}, x=x, y=y, rumbo=rumbo, vel=0.0, salud=100.0, salud_max=100.0, canal=None)


def _ruta(latencia=None, segundos=600, dt=1 / 30.0, azar=None):
    """Una travesía por la costa, rodeando una isla, con el servidor corrigiendo la posición cada segundo a lo que tenía hace
    `latencia` segundos (y con algo de ruido). Devuelve lo que ha pasado."""
    mar = _Mar([{"x": 300.0, "y": 300.0, "r": 90.0}])
    p = _P(mar, (520.0, 520.0))
    v = _barco(80.0, 80.0, 0.0)
    p.j.veh = v
    azar = azar or random.Random(7)
    historia, giros, t, cada, corregido = [], [], 0.0, 0.0, 0
    while t < segundos:
        antes = v.rumbo
        assert trucos_mundo.pilotar(p, v, dt, frozenset())
        giros.append(abs(PV._angulo(antes, v.rumbo)))
        assert mar.transitable(v.x, v.y), (v.x, v.y)           # nunca encalla
        historia.append((t, v.x, v.y))
        t += dt
        cada += dt
        if latencia and cada >= 1.0:
            cada = 0.0
            viejo = next(((x, y) for tt, x, y in reversed(historia) if tt <= t - latencia), None)
            if viejo is not None:                                # el servidor te pone donde te tenía, con su retraso
                v.x, v.y = viejo[0] + azar.uniform(-1, 1), viejo[1] + azar.uniform(-1, 1)
                if not mar.transitable(v.x, v.y):
                    v.x, v.y = viejo
                corregido += 1
        if PV.de(v).estado == "llegado":
            break
    return p, v, t, giros, corregido


@pytest.mark.parametrize("latencia", [None, 0.08, 0.2, 0.4])
def test_el_barco_llega_sin_bandazos_aunque_el_servidor_corrija(latencia):
    p, v, t, giros, corregido = _ruta(latencia)
    pil = PV.de(v)
    assert pil.estado == "llegado", (latencia, pil.estado, pil.motivo, p.dicho[-3:])
    assert math.hypot(v.x - 520, v.y - 520) <= 12.5
    assert max(giros) <= PV.GIRO / 30.0 + 1e-6                  # el timón nunca da un salto
    assert sum(giros) < 720, sum(giros)                          # ni da vueltas ni se pelea con las correcciones
    assert sum(1 for x in p.dicho if "se detiene" in x) == 1     # llega una vez, sin pasarse y volver
    assert bool(corregido) == bool(latencia)                    # el servidor ha corregido la posición de verdad
    if latencia and latencia * 14.0 * PV.LIMITE > PV.TOLERANCIA:
        assert pil.correcciones > 0                              # y las grandes las ha notado el piloto
    assert t < 600


def test_si_el_servidor_lo_adelanta_sigue_por_delante_sin_volver_atras():
    mar = _Mar([])
    p = _P(mar, (100.0, 700.0))
    v = _barco(100.0, 100.0)
    for _ in range(300):
        trucos_mundo.pilotar(p, v, 1 / 30.0, frozenset())
    v.y += 60.0                                                  # el servidor lo tenía más adelante
    rumbo = v.rumbo
    for _ in range(60):
        trucos_mundo.pilotar(p, v, 1 / 30.0, frozenset())
        assert abs(PV._angulo(rumbo, v.rumbo)) < 30            # no da la vuelta para buscar un punto que ya pasó
    assert PV.de(v).correcciones == 1


def test_las_flechas_le_quitan_el_mando_al_momento_y_la_y_se_lo_devuelve():
    mar = _Mar([])
    p = _P(mar, (100.0, 700.0))
    v = _barco(100.0, 100.0)
    for _ in range(60):
        assert trucos_mundo.pilotar(p, v, 1 / 30.0, frozenset())
    assert not trucos_mundo.pilotar(p, v, 1 / 30.0, frozenset({pygame.K_LEFT}))
    pil = PV.de(v)
    assert pil.estado == "cancelado" and pil.motivo == "mano" and "Tomas el mando" in p.dicho[-1]
    for _ in range(30):                                          # soltar la flecha no le devuelve el mando: no se pelea contigo
        assert not trucos_mundo.pilotar(p, v, 1 / 30.0, frozenset())
    assert PV.reanudar(p, v) and pil.estado == "navega"
    assert trucos_mundo.pilotar(p, v, 1 / 30.0, frozenset())
    p.cfg["piloto_gps"] = False                                  # quitar el piloto del GPS lo quita también aquí
    assert not trucos_mundo.pilotar(p, v, 1 / 30.0, frozenset()) and pil.estado == "cancelado" and pil.motivo == "sin_destino"


def test_se_para_diciendo_por_que_y_sigue_cuando_puede():
    mar = _Mar([])
    p = _P(mar, (100.0, 700.0))
    v = _barco(100.0, 100.0)
    for _ in range(90):
        trucos_mundo.pilotar(p, v, 1 / 30.0, frozenset())
    pil = PV.de(v)
    # muy dañado
    v.salud = 10.0
    vel = v.vel
    trucos_mundo.pilotar(p, v, 1 / 30.0, frozenset())
    assert pil.estado == "pausado" and pil.motivo == "danado" and v.vel < vel and "dañado" in p.dicho[-1]
    v.salud = 100.0
    trucos_mundo.pilotar(p, v, 1 / 30.0, frozenset())
    assert pil.estado == "navega" and "sigue" in p.dicho[-1]
    # sin combustible
    p.combustible = False
    trucos_mundo.pilotar(p, v, 1 / 30.0, frozenset())
    assert pil.motivo == "sin_combustible"
    p.combustible = True
    # poca agua delante: una isla que aparece en el camino
    trucos_mundo.pilotar(p, v, 1 / 30.0, frozenset())
    mar.islas.append({"x": v.x, "y": v.y + 22.0, "r": 10.0})
    trucos_mundo.pilotar(p, v, 1 / 30.0, frozenset())
    assert pil.estado == "pausado" and pil.motivo == "poca_agua" and "poca agua" in p.dicho[-1]
    for _ in range(int(PV.REINTENTO * 30) + 60):                 # busca otro camino y sigue
        trucos_mundo.pilotar(p, v, 1 / 30.0, frozenset())
    assert pil.estado == "navega"
    # sin camino: el destino en tierra
    p.gps = {"dest": (500.0, 500.0), "nombre": "el islote", "radio": 5.0}
    mar.islas.append({"x": 500.0, "y": 500.0, "r": 60.0})
    trucos_mundo.pilotar(p, v, 1 / 30.0, frozenset())
    assert pil.estado == "pausado" and pil.motivo == "sin_camino" and "no encuentra un camino" in p.dicho[-1]


def test_al_volver_al_servidor_sigue_desde_un_punto_seguro_o_se_quita():
    mar = _Mar([{"x": 300.0, "y": 300.0, "r": 60.0}])
    p = _P(mar, (500.0, 500.0))
    v = _barco(80.0, 80.0)
    p.j.veh = v
    for _ in range(120):
        trucos_mundo.pilotar(p, v, 1 / 30.0, frozenset())
    v.x, v.y = 150.0, 60.0                                       # el servidor lo tenía en otro sitio
    assert "sigue hacia el destino" in PV.al_volver(p)
    assert PV.de(v).estado == "navega" and PV.de(v).ruta
    PV.de(v).destino = (300.0, 300.0)                            # desde donde está ya no hay camino hasta él
    assert "se ha quitado" in PV.al_volver(p)
    assert PV.de(v).estado == "cancelado" and v.vel == 0.0
    assert PV.al_volver(SimpleNamespace(j=SimpleNamespace(veh=None))) == ""


# ====================================================================== 3. la alarma del vehículo
def _coche(p):
    x, y, d = p.mundo.plaza_junto_a(p.lugares["ayuntamiento"]) if p.lugares["ayuntamiento"].mapa == p.mundo.id else (p.j.x, p.j.y, 0)
    v = p.crear_vehiculo("sedan", x, y, d, "aparcado")
    assert p.hacer_mio(v, callar=True)
    return v


def _opcion(ops, nombre):
    return next(o for o in ops if nombre in o.texto.lower())


def test_la_alarma_no_se_instala_dos_veces_ni_se_cobra(robot):
    p = robot.nueva_partida()
    if p.cfg["robo_vehiculos"] == "no":
        p.cfg["robo_vehiculos"] = "moderado"
    assert RB.activo(p)
    v = _coche(p)
    p.j.dinero = 100000
    ops = sistemas.opciones_taller(p, v, Opcion)
    al = _opcion(ops, "alarma antirrobo")
    assert al.texto.startswith("Instalar alarma antirrobo")
    assert "Se instala una vez" in al.ayuda
    al.accion()
    assert sistemas.nivel(v, "alarma") == 1 and p.j.dinero == 100000 - 350
    al.accion()                                                  # Intro otra vez, sin volver a oír el menú: no instala otra
    assert sistemas.nivel(v, "alarma") == 1 and p.j.dinero == 100000 - 350 and RB.seguridad(v)["alarma"] == 1
    assert "ya lleva alarma antirrobo, nivel 1 de 2: no se te cobra nada" in robot.dicho()
    assert al.texto.startswith("Ya lleva alarma antirrobo, nivel 1 de 2. Subir al nivel 2")
    al.accion()                                                  # dicho lo que lleva, Intro sube el nivel a propósito
    assert sistemas.nivel(v, "alarma") == 2 and p.j.dinero == 100000 - 350 - 700
    assert al.texto.endswith("al máximo")
    al.accion()
    assert sistemas.nivel(v, "alarma") == 2 and p.j.dinero == 100000 - 1050 and "No se te cobra nada" in robot.dicho()
    inm = _opcion(ops, "inmovilizador")
    inm.texto
    inm.accion()
    inm.accion()
    assert sistemas.nivel(v, "inmovilizador") == 1 and p.j.dinero == 100000 - 1050 - 600
    # va con el vehículo: el garaje, la ficha del servidor y el seguro (sin las mejoras, si la póliza no las cubre)
    assert p._ficha_garaje(v)["mejoras"]["alarma"] == 2
    otro = p.crear_vehiculo("sedan", v.x, v.y, 0, "aparcado")
    sistemas.poner(otro, {"alarma": 5})                          # nunca pasa de su tope, venga de donde venga
    assert sistemas.nivel(otro, "alarma") == 2


def test_la_seguridad_de_una_casa_no_se_cobra_dos_veces(robot):
    p = robot.nueva_partida()
    l = next(x for x in p.lugares.values() if x.tipo == "casa")
    p.j.propiedades.append(l.id)
    seg = p.sis.seguridad
    if not seg.activo():
        p.cfg["seguridad_privada"] = True
    p.j.dinero = 100000
    seg.menu(l)
    m = p.app.pila[-1]
    m.opciones[0].accion()
    pagado = 100000 - p.j.dinero
    assert pagado > 0 and p.j.seguridad.contratos[l.id]
    seg.menu(l)
    m = p.app.pila[-1]
    assert "la que tienes" in m.opciones[0].texto
    m.opciones[0].accion()
    assert 100000 - p.j.dinero == pagado and "no se te cobra nada" in robot.dicho()


# ====================================================================== 4. lo que te piden los tuyos
def _banda(robot):
    from pruebas.test_185_sedes import _banda as banda
    p = banda(robot.nueva_partida())
    p.reloj = 12 * 60
    return p, p.sis.banda_viva


def test_cada_peticion_dice_cuanto_por_que_hasta_cuando_y_que_contestar(robot):
    p, bv = _banda(robot)
    f = p.banda_fichas()[0]
    x = bv._nuevo_aviso("ayuda", f, texto="«Me han robado el coche. Serían 400 euros».", euros=400, problema=3)
    n = p.sis.movil.st().notifs[-1]
    assert n["accion"] == {"sis": "banda_viva", "ref": x["uid"]} and n["tipo"] == "peticion"
    for trozo in ("400 euros", "Tienes hasta el día", "Dárselo: 400 euros", "Decirle que no", "Pedirle tiempo", "Notificaciones"):
        assert trozo in n["t"], trozo
    assert sum(1 for y in p.sis.movil.st().notifs if "robado el coche" in y["t"]) == 1      # se guarda una sola vez
    assert any("Lo que te piden los tuyos: 1" == o.texto for o in bv.opciones_movil(Opcion))
    # desde la notificación, Intro abre lo que se contesta
    p.sis.movil.menu_notificaciones()
    lista = p.app.pila[-1]
    o = next(o for o in lista.opciones if "Espera tu respuesta" in o.texto)
    o.accion()
    mm = p.app.pila[-1]
    assert "robado el coche" in mm.titulo and [op.texto for op in mm.opciones][:3] == ["Dárselo: 400 euros", "Decirle que no", "Pedirle tiempo: 24 horas más"]


def test_pagar_cobra_una_vez_y_la_peticion_desaparece(robot):
    p, bv = _banda(robot)
    f = p.banda_fichas()[0]
    x = bv._nuevo_aviso("dinero", f, texto="dinero", euros=300)
    p.j.dinero, p.j.banco = 1000, 0
    lealtad = f["lealtad"]
    assert "no lo olvidará" in bv.resolver(x, "dar")
    assert p.j.dinero == 700 and f["lealtad"] > lealtad and not p.j.banda_viva.avisos
    assert bv.resolver(x, "dar") == "Eso ya está resuelto." and p.j.dinero == 700
    n = p.sis.movil.st().notifs[-1]
    assert "accion" not in n and "no lo olvidará" in n["estado"] and not p.sis.movil.pendientes()
    assert not bv.abrir_peticion(x["uid"])


def test_sin_dinero_no_se_pierde_y_se_puede_pedir_tiempo_una_vez(robot):
    p, bv = _banda(robot)
    f = p.banda_fichas()[0]
    x = bv._nuevo_aviso("dinero", f, texto="dinero", euros=600)
    p.j.dinero, p.j.banco = 100, 0
    assert "No tienes 600 euros" in bv.resolver(x, "dar")
    assert x in p.j.banda_viva.avisos and p.j.dinero == 100 and p.sis.movil.pendientes()
    hasta = x["hasta"]
    assert "Le pides unos días" in bv.resolver(x, "tiempo")
    assert x["hasta"] == hasta + 24 * 60 and x in p.j.banda_viva.avisos
    assert "tiempo" not in [c for _, c in bv.opciones_aviso(x)]
    assert str(x["hasta"] // 1440) in p.sis.movil.pendientes()[0]["t"]       # la notificación dice el plazo nuevo
    assert "Le dices que no" in bv.resolver(x, "negar") and not p.j.banda_viva.avisos and not p.sis.movil.pendientes()


def test_caduca_se_cancela_si_se_va_y_si_su_problema_se_arregla(robot):
    p, bv = _banda(robot)
    a, b, c = p.banda_fichas()[:3]
    x = bv._nuevo_aviso("dinero", a, texto="dinero", euros=200)
    x["hasta"] = 0
    bv._caducar()
    assert not p.j.banda_viva.avisos and "a tiempo" in robot.dicho() and not p.sis.movil.pendientes()
    y = bv._nuevo_aviso("dinero", b, texto="dinero", euros=200)
    p.banda_echar(b["id"], callar=True)
    bv._caducar()
    assert y not in p.j.banda_viva.avisos and "ya no está en tu banda" in robot.dicho()
    z = bv._nuevo_aviso("ayuda", c, texto="coche", euros=400, problema=3)

    class _Cero(random.Random):
        def random(self):
            return 0.0
    bv._arreglos(_Cero(1))
    assert z not in p.j.banda_viva.avisos and "encontrado mi coche" in robot.dicho() and not p.sis.movil.pendientes()


def test_las_peticiones_sobreviven_al_guardado(robot):
    from juego.entidades import Jugador
    p, bv = _banda(robot)
    x = bv._nuevo_aviso("dinero", p.banda_fichas()[0], texto="dinero", euros=250)
    otro = Jugador()
    otro.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert otro.banda_viva.avisos == [x] and BV.uid(otro.banda_viva.avisos[0]) == x["uid"]
    assert [n.get("accion") for n in otro.movil_vivo.notifs][-1] == {"sis": "banda_viva", "ref": x["uid"]}
    viejo = {k: v for k, v in x.items() if k not in ("uid", "n")}            # una de una partida anterior, sin identificador
    assert BV.uid(viejo) == BV.uid(dict(viejo))


def test_el_favor_de_la_familia_tambien_se_contesta_desde_la_notificacion(robot):
    p = robot.nueva_partida()
    fp = p.sis.familia_prota
    assert fp.miembros()

    class _Cero(random.Random):
        def random(self):
            return 0.0
    p.j.estrellas = 0
    fp._al_dia(p.dia, _Cero(1))
    assert fp.st().favor
    ref = fp.st().favor["uid"]
    assert p.sis.movil.pendientes()[-1]["accion"] == {"sis": "familia_prota", "ref": ref}
    assert fp.abrir_peticion(ref)
    m = p.app.pila[-1]
    p.j.dinero = 0
    m.opciones[0].accion()                                       # sin dinero encima: el favor sigue esperando
    assert fp.st().favor and p.sis.movil.pendientes()
    p.j.dinero = 100000
    m.opciones[0].accion()
    assert not fp.st().favor and not p.sis.movil.pendientes()
