"""Transferencias nativas finitas, identidad, procedencia, guardado y menús."""
import copy
import json

import pytest

from juego import ciclo_vida as CV, herencia_personaje as H, i18n, menus_lugar
from juego import menus_trapero as MT, realismo_vehiculos as RV, trapero as T, sucesion_laboral as SL
from juego.entidades import Jugador
from juego.estado_trapero import EstadoTrapero
from juego.menus import Menu, Opcion, ampliar_menu
from pruebas.test_182_trucos import _partida
from pruebas.test_herencia_personaje import hijo, elegir, perfil

LUGAR = "trapero_hierro"


@pytest.fixture
def puesto(robot):
    p = _partida(robot, horarios="apagado", ciclo_vida=False, mercado_vivo=True)
    p.mision = p.trabajo = None
    p.j.infancia.datos["fase"] = "adulta"
    p.j.estrellas = p.j.puntos_busqueda = 0
    p.j.dinero = 10000
    p.reloj = 720
    l = p.lug(LUGAR)
    p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    p.personas = []
    p.t_poblar = p.t_evento = p.t_policia = 1e9
    p.j.mochila = []
    p.j.objetos = {}
    p.datos = copy.deepcopy(p.datos)
    assert isinstance(p.j.trapero, EstadoTrapero) and isinstance(p.sis.trapero, T.Trapero)
    return p, l, p.sis.trapero


def foto(p):
    return copy.deepcopy((p.j.dinero, p.j.mochila, p.j.objetos, p.j.stats, p.j.trapero.datos,
                          p.j.honra, p.j.mercado_vivo.ventas))


def oferta(c, l, direccion="comprar", tipo="componentes"):
    return next(o for o in c.ofertas(l, direccion) if o["tipo"] == tipo)


def token(p, l, c, o=None, n=1, permiso=None):
    o = o or oferta(c, l)
    s = c.solicitud(l, o, n, permiso or (lambda: p.app.pila[-1] is p))
    assert s is not None
    return s


def abrir(p, l):
    menus_lugar.lugar(p, l)
    m = p.app.pila[-1]
    assert isinstance(m, MT.MenuTrapero)
    assert all(o.ayuda for o in m.opciones)
    return m


def accion(m, prefijo):
    return next(o.accion for o in m.opciones if o.texto.startswith(prefijo))


def test_consulta_no_crea_caja_y_compra_componentes_reales_una_vez(puesto):
    p, l, c = puesto
    original = foto(p)
    inicial = c.cuentas(l)
    assert c.ofertas(l, "comprar") and not c.datos and foto(p) == original
    s = token(p, l, c, n=3)
    precio = s.oferta["precio"] * 3
    r = c.transferir(l, s)
    assert r["ok"] and r["importe"] == precio
    assert p.j.objetos[T.COMPONENTES] == 3 and p.j.dinero == 10000 - precio
    assert c.cuentas(l)["efectivo"] == inicial["efectivo"] + precio
    assert c.cuentas(l)["unidades"] == inicial["unidades"] - 3
    antes = foto(p)
    assert c.transferir(l, s) == r and foto(p) == antes
    p.dia += 100
    p.tru()["dia_repetido"] = p.dia
    assert c.cuentas(l)["unidades"] == inicial["unidades"] - 3


def test_objeto_portatil_exactamente_transferido_y_devuelto(puesto):
    p, l, c = puesto
    a = dict(id="reloj", robado=False, inscripcion={"texto": "Recuerdo", "fecha": [1, 2]})
    igual = copy.deepcopy(a)
    p.j.mochila = [igual, a]
    o = c.ofertas(l, "vender")[1]
    s = token(p, l, c, o)
    antes = c.cuentas(l)["efectivo"]
    p.j.mochila.reverse()
    r = c.transferir(l, s)
    assert r["ok"] and len(p.j.mochila) == 1 and p.j.mochila[0] is igual
    assert c.cuentas(l)["efectivo"] == antes - o["precio"]
    vendido = next(x for x in c.datos["puestos"][LUGAR]["valores"] if x["uid"] == s.ident)
    assert vendido["objeto"] == a and vendido["objeto"] is not a
    o2 = next(o for o in c.ofertas(l, "comprar") if o["clave"] == s.ident)
    assert o2["precio"] > o["precio"]
    assert c.transferir(l, token(p, l, c, o2))["ok"]
    assert p.j.mochila == [igual, a]
    assert p.j.mochila[1] is not a and p.j.mochila[1] is not igual


def test_venta_robada_liquida_contabilidad_antes_del_audio_y_no_repite(puesto, monkeypatch):
    p, l, c = puesto
    p.j.mochila = [dict(id="reloj", robado=True, marca="Original")]
    p.hon()
    s = token(p, l, c, oferta(c, l, "vender", "valor"))
    negro, ventas = p.j.honra["negro"], p.j.mercado_vivo.ventas.get("robado", 0)
    llamadas = []
    monkeypatch.setattr(T.social_red, "venta_mercado", lambda *a: llamadas.append(a))
    def ruido(*a, **kw):
        raise RuntimeError("audio deliberately unavailable")
    monkeypatch.setattr(p, "son", ruido)
    with pytest.raises(RuntimeError, match="audio deliberately"):
        c.transferir(l, s)
    assert p.j.honra["negro"] == negro + s.oferta["precio"]
    assert p.j.mercado_vivo.ventas["robado"] == ventas + 1
    assert p.j.stats["dinero_ganado"] >= s.oferta["precio"] and len(llamadas) == 1
    antes = foto(p)
    assert c.transferir(l, s)["ok"] and foto(p) == antes and len(llamadas) == 1


def test_contabilidad_nativa_fallida_no_compromete_bienes(puesto, monkeypatch):
    p, l, c = puesto
    p.j.mochila = [dict(id="reloj", robado=True)]
    s = token(p, l, c, oferta(c, l, "vender", "valor"))
    def roto(self, que, n):
        self.j.mercado_vivo.ventas[que] = 999
        raise RuntimeError("calculation")
    monkeypatch.setattr(T.mercado_vivo.Mercado, "vendido", roto)
    antes = foto(p)
    with pytest.raises(RuntimeError, match="calculation"):
        c.transferir(l, s)
    assert foto(p) == antes


def test_componentes_comprados_reparan_un_vehiculo_real(puesto):
    p, l, c = puesto
    v = p.crear_vehiculo("utilitario", l.x, l.y, 0, None)
    v.salud = v.salud_max - 20
    n = RV.componentes_necesarios(p, v)
    assert 0 < n <= oferta(c, l)["disponibles"]
    assert c.transferir(l, token(p, l, c, n=n))["ok"]
    r = RV.reparar_con_componentes(p, v, n)
    assert r["ok"] and r["usados"] == n
    assert p.j.objetos[T.COMPONENTES] == 0 and v.salud == v.salud_max


@pytest.mark.parametrize("tipo", ["dinero", "caja", "almacen", "mochila", "agotado"])
def test_limites_finitos_sin_transferencias_parciales(puesto, tipo):
    p, l, c = puesto
    f = p.datos["traperos"][0]
    direccion, clase = "comprar", "componentes"
    if tipo == "dinero":
        p.j.dinero = 0
    elif tipo in ("caja", "almacen"):
        p.j.objetos[T.COMPONENTES] = 1
        direccion = "vender"
        if tipo == "caja":
            f["efectivo"] = 0
        else:
            f["capacidad"] = f["componentes"] + sum(x["cantidad"] for x in f["iniciales"])
    elif tipo == "mochila":
        p.j.mochila = [dict(id="herramientas", robado=False)] * 50
        clase = "valor"
    s = token(p, l, c, oferta(c, l, direccion, clase), n=100 if tipo == "agotado" else 1)
    antes = foto(p)
    assert not c.transferir(l, s)["ok"] and foto(p) == antes


@pytest.mark.parametrize("mal", [None, [], {"version": 2}, {"version": 1, "puestos": {LUGAR: None}, "recibos": {}}])
def test_guardado_malformado_no_resucita_caja(puesto, mal):
    p, l, c = puesto
    p.j.trapero.de_dict({"trapero_datos": mal})
    antes = foto(p)
    assert c.cuentas(l) is None and c.ofertas(l, "comprar") == []
    assert foto(p) == antes


def test_objetos_desconocidos_y_muebles_instalados_no_se_inventan(puesto):
    p, l, c = puesto
    p.j.mochila = [{"id": "desconocido"}, {"id": "reloj", "robado": "sí"}]
    p.j.muebles["casa_abuela"] = ["sofa"]
    antes = foto(p)
    assert c.ofertas(l, "vender") == [] and foto(p) == antes


@pytest.mark.parametrize("cambio", ["precio", "objeto", "cantidad"])
def test_cotizacion_y_carga_no_se_reinterpretan(puesto, monkeypatch, cambio):
    p, l, c = puesto
    p.j.mochila = [dict(id="reloj", robado=False, recuerdo="A")]
    o = oferta(c, l, "vender", "valor")
    s = token(p, l, c, o)
    if cambio == "precio":
        precio = p.moc_precio
        monkeypatch.setattr(p, "moc_precio", lambda *a: precio(*a) + 1)
    elif cambio == "objeto":
        p.j.mochila[0]["recuerdo"] = "B"
    else:
        p.j.mochila.clear()
    antes = foto(p)
    assert not c.transferir(l, s)["ok"] and foto(p) == antes


@pytest.mark.parametrize("cambio", ["lejos", "menu", "cuerpo", "generacion", "jugador", "partida",
                                    "transicion", "caida", "infancia", "menor", "cerrado"])
def test_callback_obsoleto_no_mueve_nada(puesto, cambio, monkeypatch):
    p, l, c = puesto
    s = token(p, l, c)
    original_j = p.j
    if cambio == "lejos":
        p.j.x += 100
    elif cambio == "menu":
        p.app.abrir(Menu(p.app, "Otra pantalla", [Opcion("Dato")]))
    elif cambio == "cuerpo":
        CV.cuerpo(p)["id"] = "otro"
    elif cambio == "generacion":
        p.j.stats["generacion"] = p.j.stats.get("generacion", 0) + 1
    elif cambio == "jugador":
        p.j = Jugador()
    elif cambio == "partida":
        p.app.partida = object()
    elif cambio == "transicion":
        p.transicion = True
    elif cambio == "caida":
        p.caida = {"altura": 10}
    elif cambio == "infancia":
        p.j.infancia.datos["fase"] = "transicion"
    elif cambio == "menor":
        CV.cuerpo(p)["edad_dias"] = 17 * CV.ANIO
    else:
        monkeypatch.setattr(p, "lugar_abierto", lambda lugar: False)
    antes = foto(p)
    assert not c.transferir(l, s)["ok"] and foto(p) == antes
    p.app.partida, p.j = p, original_j


@pytest.mark.parametrize("cambio", ["caja", "payload", "dinero", "stats", "honra", "mercado", "bolsa", "objetos"])
def test_callback_final_no_pisa_cambios_intercalados(puesto, cambio):
    p, l, c = puesto
    assert c.transferir(l, token(p, l, c))["ok"]
    p.j.mochila = [dict(id="reloj", robado=False)]
    contador, observado = 0, None
    def permiso():
        nonlocal contador, observado
        contador += 1
        if contador == 3:  # solicitud, preflight, justo antes del compromiso
            if cambio == "caja":
                c.datos["puestos"][LUGAR]["efectivo"] += 7
            elif cambio == "payload":
                p.j.mochila[0]["inscripcion"] = "cambió"
            elif cambio == "dinero":
                p.j.dinero += 7
            elif cambio == "stats":
                p.j.stats["otro"] = 1
            elif cambio == "honra":
                p.j.honra["otra"] = 1
            elif cambio == "bolsa":
                p.j.mochila = list(p.j.mochila)
            elif cambio == "objetos":
                p.j.objetos = dict(p.j.objetos)
            else:
                p.j.mercado_vivo.ventas["otra"] = 1
            observado = foto(p)
        return True
    s = token(p, l, c, oferta(c, l, "vender", "valor"), permiso=permiso)
    assert not c.transferir(l, s)["ok"] and observado is not None and foto(p) == observado


def test_relevo_nativo_misma_instancia_invalida_callback(puesto):
    p, l, c = puesto
    p.j.mochila = [dict(id="reloj", robado=False)]
    m = abrir(p, l)
    accion(m, "Vender lo que llevo")()
    accion(p.app.pila[-1], oferta(c, l, "vender", "valor")["nombre"])()
    vender = accion(p.app.pila[-1], "Vender")
    j, identidad = p.j, CV.cuerpo(p)["id"]
    generacion = j.stats.get("generacion", 0)
    heredero = p.fam_nacer("Luis", sexo="h", presente=False, via="adopcion", edad=p.fam_dias_para(20))
    assert p.fam_anios(heredero) >= 18
    p.vs_relevar("h:" + str(heredero["id"]), {}, p.j.nombre)
    assert p.j is j and CV.cuerpo(p)["id"] != identidad
    anterior = p.mv()["antepasados"][-1]["vida_anterior"]["cuerpo"]
    assert anterior["id"] == identidad and anterior["muerto"]
    assert j.stats["generacion"] == generacion + 1
    p.j.x, p.j.y = l.x, l.y  # volver físicamente no reactiva un permiso de la vida anterior
    antes = foto(p)
    vender()
    assert foto(p) == antes


def test_menu_real_refresca_sin_duplicados_y_rechaza_replay(puesto):
    p, l, c = puesto
    m = abrir(p, l)
    accion(m, "Comprar y recuperar")()
    listado = p.app.pila[-1]
    accion(listado, "componentes de vehículos")()
    pedido = p.app.pila[-1]
    confirmar = accion(pedido, "Comprar")
    confirmar()
    assert p.j.objetos[T.COMPONENTES] == 1
    antes = foto(p)
    confirmar()
    assert foto(p) == antes
    assert all(o.ayuda for o in pedido.opciones)
    assert len([o for o in pedido.opciones if o.texto.startswith("Comprar")]) == 1
    accion(pedido, "Comprar")()
    assert p.j.objetos[T.COMPONENTES] == 2


def test_ampliacion_nativa_se_regenera_y_su_callback_revalida(puesto):
    p, l, c = puesto
    m = abrir(p, l)
    llamadas = []
    ampliar_menu(m, "prueba", lambda: [Opcion("Acción nativa", lambda: llamadas.append(1), ayuda="Prueba.")])
    vieja = accion(m, "Acción nativa")
    p.app.abrir(Menu(p.app, "Submenú", []))
    p.app.cerrar(p.app.pila[-1])
    vieja()
    assert llamadas == []
    accion(m, "Acción nativa")()
    assert llamadas == [1]
    for _ in range(3):
        m.refrescar(False)
    assert len([o for o in m.opciones if o.texto == "Acción nativa"]) == 1
    capturada = accion(m, "Acción nativa")
    p.j.x += 100
    capturada()
    assert llamadas == [1]


def test_guardado_nativo_recarga_ledger_y_payload_sin_alias(puesto, robot):
    p, l, c = puesto
    p.j.mochila = [dict(id="reloj", robado=True, etiqueta={"texto": "Historia"})]
    assert c.transferir(l, token(p, l, c, oferta(c, l, "vender", "valor")))["ok"]
    antes = copy.deepcopy(c.datos)
    d = json.loads(json.dumps(p.a_dict()))
    robot.app.empezar_partida(d)
    nuevo = robot.p
    assert nuevo is not p and nuevo.j.trapero.datos == antes
    nuevo.j.trapero.datos["puestos"][LUGAR]["efectivo"] = 0
    assert c.datos == antes


@pytest.mark.parametrize("con_hijo", [True, False])
def test_heredero_y_hospital_conservan_el_mismo_mundo(puesto, robot, con_hijo):
    p, l, c = puesto
    assert c.transferir(l, token(p, l, c))["ok"]
    anterior = copy.deepcopy(c.datos)
    p.cfg[H.PREFERENCIAS] = perfil()
    if con_hijo:
        hijo(p)
    p.j.salud = 0
    assert H.muerte_natural(p)
    if con_hijo:
        elegir(robot, "Continuar como Elena")
    robot.saltar_dialogos()
    assert robot.p is p
    assert robot.p.j.trapero.datos == anterior
    assert c.datos == anterior


def test_traduccion_inglesa_propia_y_datos_coherentes():
    from pathlib import Path
    d = json.loads(Path("data/datos/trapero.json").read_text(encoding="utf-8"))
    textos = json.loads(Path("data/idiomas/en/mods/trapero.json").read_text(encoding="utf-8"))["textos"]
    assert textos[d["traperos"][0]["nombre"]] == "Second Life Rag-and-Bone Shop"
    assert textos["Vender lo que llevo"] == "Sell what I am carrying"
    assert "installed furniture" in textos[d["traperos"][0]["ayuda"]]


@pytest.mark.parametrize("robado", [False, True])
def test_intercambio_conserva_alias_del_jefe_real(puesto, robado):
    p, l, c = puesto
    assert p.hon_firmar(p.hon_empleo("hosteleria"))
    centro = p.lugares["bar_puerto"]
    assert SL.asignar(p, centro, p.j.contrato)
    estado = SL.estados(p)[centro.id]
    SL.entrando_mapa(p)
    jefe = next(q for q, e in p._sucesion_actores.items() if e is estado)
    assert SL.jefe_propio(p, jefe)
    antes = p.j.honra
    if robado:
        p.j.mochila = [dict(id="reloj", robado=True)]
        o = oferta(c, l, "vender", "valor")
    else:
        o = oferta(c, l)
    assert c.transferir(l, token(p, l, c, o))["ok"]
    assert p.j.honra is antes and SL.estados(p)[centro.id] is estado
    assert SL.jefe_propio(p, jefe)


def test_robado_recuperado_sigue_siendo_requisable(puesto):
    p, l, c = puesto
    p.j.mochila = [dict(id="reloj", robado=True, serie="77")]
    s = token(p, l, c, oferta(c, l, "vender", "valor"))
    assert c.transferir(l, s)["ok"]
    o = next(o for o in c.ofertas(l, "comprar") if o["clave"] == s.ident)
    assert c.transferir(l, token(p, l, c, o))["ok"]
    assert p.j.mochila == [dict(id="reloj", robado=True, serie="77")]
    assert p.moc_requisar() == 1 and p.j.mochila == []


def test_ingles_real_y_cambio_de_idioma_preservan_payload(puesto, robot, monkeypatch):
    p, l, c = puesto
    p.j.mochila = [dict(id="reloj", robado=False, recuerdo="Vender")]
    assert c.transferir(l, token(p, l, c, oferta(c, l, "vender", "valor")))["ok"]
    antes = copy.deepcopy(c.datos)
    d = json.loads(json.dumps(p.a_dict()))
    previo = dict(i18n._estado)
    monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
    try:
        assert i18n.cargar() == "en"
        robot.app.empezar_partida(d)
        nuevo = robot.p
        assert nuevo.j.trapero.datos == antes
        lugar = nuevo.lug(LUGAR)
        nuevo.j.x, nuevo.j.y = lugar.x, lugar.y
        m = abrir(nuevo, lugar)
        assert any(o.texto == "Sell what I am carrying" for o in m.opciones)
        assert any("finite" in o.ayuda for o in m.opciones)
    finally:
        i18n._estado.clear()
        i18n._estado.update(previo)


def test_componentes_del_menor_se_conservan_y_se_venden_solo_al_ser_adulto(puesto):
    p, l, c = puesto
    p.j.objetos[T.COMPONENTES] = 4
    CV.cuerpo(p)["edad_dias"] = 17 * CV.ANIO
    assert p.j.objetos[T.COMPONENTES] == 4
    o = oferta(c, l, "vender", "componentes")
    antes = foto(p)
    assert c.solicitud(l, o, 1, lambda: True) is None and foto(p) == antes
    CV.cuerpo(p)["edad_dias"] = 18 * CV.ANIO
    p.j.infancia.datos["fase"] = "transicion"
    assert c.solicitud(l, o, 1, lambda: True) is None
    assert p.j.objetos[T.COMPONENTES] == 4
    p.j.infancia.datos["fase"] = "adulta"
    assert c.transferir(l, token(p, l, c, o))["ok"]
    assert p.j.objetos[T.COMPONENTES] == 3 and not T.IP.retenidas(p, "objetos", T.COMPONENTES)
