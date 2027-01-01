"""I y el mando usan el inventario real, sin otorgar ni consumir objetos ficticios."""
import copy

import pygame
import pytest

from juego import cifrado, inventario, trucos as T, vuelo_pantalla as VP
from juego.menus import Menu
from pruebas.test_182_trucos import _partida
from pruebas.test_cheats import _calle_despejada


def _elegir(robot, texto):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu), m
    indice = next(i for i, o in enumerate(m.opciones) if texto.casefold() in o.texto.casefold())
    robot.tecla(pygame.K_HOME)
    for _ in range(indice):
        robot.tecla(pygame.K_DOWN)
    robot.tecla(pygame.K_RETURN)
    return m


@pytest.mark.parametrize("modelo", [None, "sedan", "lancha", "avioneta", "ferro_tranvia"])
def test_i_categorias_y_arma_real_con_trucos_apagados_preservan_el_vehiculo(robot, modelo):
    p = _partida(robot, trucos=False, sin_policia=True)
    v = None
    if modelo == "lancha":
        x, y = p.mapas["mar"].punto_libre(800, 1200)
        p.cambiar_mapa("mar", x, y, 0)
    else:
        _calle_despejada(p)
    if modelo:
        v = p.crear_vehiculo(modelo, *p.pos(), 0, None)
        p._subir(v, False, callar=True)
        if modelo == "avioneta":
            v.fase, v.alt = "vuelo", 200.0
    p.dar_arma("pistola", 20)
    p.j.arma = "punos"
    antes = (p.pos(), p.j.veh, getattr(v, "alt", None), getattr(v, "fase", None))
    dinero, invent = p.j.dinero, copy.deepcopy(p.j.objetos)
    robot.tecla(pygame.K_i)
    m = robot.app.pila[-1]
    assert isinstance(m, Menu) and m.titulo == "Inventario"
    assert {"Armas", "Tienda de campaña", "Comida y bebida", "Salud y protección", "Herramientas y equipo", "Objetos de valor y mercancía"} <= {o.texto for o in m.opciones}
    assert all(o.ayuda for o in m.opciones)
    robot.tecla(pygame.K_F1)
    assert "munición" in robot.dicho()
    _elegir(robot, "Armas")
    assert robot.app.pila[-1].titulo == "Tus armas"
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1] is m
    _elegir(robot, "Armas")
    _elegir(robot, "A distancia")
    _elegir(robot, p.armas_d["pistola"]["nombre"])
    assert p.j.arma == "pistola" and robot.app.pila[-1] is p
    assert antes == (p.pos(), p.j.veh, getattr(v, "alt", None), getattr(v, "fase", None))
    assert p.j.dinero == dinero and p.j.objetos == invent and not p.cfg["permitir_trucos"]


@pytest.mark.parametrize("mando", [False, True])
def test_i_en_travesia_vuelve_al_mismo_vuelo_sin_aterrizar_ni_perder_destino(robot, mando):
    p = _partida(robot, vuelo_real=True)
    p.app.vuelo_en_pruebas = True
    _calle_despejada(p)
    v = p.crear_vehiculo("avioneta", *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    v.fase, v.alt = "vuelo", 240.0
    c = VP.Crucero(p, v, p.vuelo_destinos(v)[0])
    p.dar_arma("pistola", 10)
    p.j.arma = "punos"
    p.app.abrir(c)
    antes = (c.alt, c.km_hechos, c.t_vuelo, p.pos(), p.j.veh)
    if mando:
        from pruebas.test_171_mando import Md
        md = Md(robot)
        md.pulsar("r3")
    else:
        robot.tecla(pygame.K_i)
    robot.frames(8)
    if mando:
        md.elegir("Armas")
        md.elegir("A distancia")
        md.elegir(p.armas_d["pistola"]["nombre"])
    else:
        _elegir(robot, "Armas")
        _elegir(robot, "A distancia")
        _elegir(robot, p.armas_d["pistola"]["nombre"])
    assert robot.app.pila[-1] is c and not c.hecho and p.j.arma == "pistola"
    assert antes == (c.alt, c.km_hechos, c.t_vuelo, p.pos(), p.j.veh)


@pytest.mark.parametrize("tipo", ["pasajeros", "tranvia", "mercancias"])
def test_inventario_en_cabina_conserva_servicio_y_tiene_acceso_por_mando(robot, tipo):
    from pruebas.test_cheats_ferrocarril import _servicio
    from pruebas.test_171_mando import Md
    p, c = _servicio(robot, tipo, activo=False)
    p.cfg["permitir_trucos"] = False
    p.dar_arma("pistola", 10)
    p.j.arma = "punos"
    antes = (c.s, c.v, c.t, c.a_bordo, p.j.dinero)
    servicio = c.sv
    ruta = c.R
    paradas = [(s["s"], s["nombre"], s["para"]) for s in c.R["paradas"]]
    if tipo == "pasajeros":
        md = Md(robot)
        md.pulsar("b")
        md.elegir("Inventario")
        md.elegir("Armas")
        md.elegir("A distancia")
        md.elegir(p.armas_d["pistola"]["nombre"])
    else:
        robot.tecla(pygame.K_i)
        _elegir(robot, "Armas")
        _elegir(robot, "A distancia")
        _elegir(robot, p.armas_d["pistola"]["nombre"])
    while robot.app.pila[-1] is not c:
        robot.tecla(pygame.K_ESCAPE)
    assert not c.hecho and c.sv is servicio and c.R is ruta and p.j.arma == "pistola"
    assert [(s["s"], s["nombre"], s["para"]) for s in c.R["paradas"]] == paradas
    assert antes == (c.s, c.v, c.t, c.a_bordo, p.j.dinero)


def test_inventario_consumibles_conservan_cantidad_efectos_y_rechazo_de_ingredientes(robot):
    p = _partida(robot, trucos=False, vida_realista=True)
    p.j.sed, p.j.hambre, p.j.salud = 80, 60, 25
    agua = p._lote_de(p.producto("agua_botella"), 2)
    arroz = p._lote_de(p.producto("arroz"), 1)
    p.j.encima = [agua, arroz]
    p.j.objetos["botiquin"] = 2
    robot.tecla(pygame.K_i)
    _elegir(robot, "Comida y bebida")
    _elegir(robot, "Comida y compra que llevas")
    _elegir(robot, p.producto("agua_botella")["nombre"])
    assert agua["n"] == 1 and p.j.sed < 80
    salud, hambre = p.j.salud, p.j.hambre
    _elegir(robot, p.producto("arroz")["nombre"])
    assert arroz["n"] == 1 and p.j.salud == salud and p.j.hambre == hambre
    assert "para cocinar" in robot.dicho()
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    _elegir(robot, "Salud y protección")
    _elegir(robot, "Botiquines")
    assert p.j.salud > salud and p.j.objetos["botiquin"] == 1
    p.j.salud = p.j.salud_max
    _elegir(robot, "Botiquines")
    assert p.j.objetos["botiquin"] == 1


def test_inventario_herramientas_usa_bidon_y_rueda_con_limites_nativos(robot):
    p = _partida(robot, trucos=False, combustible=True, averias=True)
    _calle_despejada(p)
    v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    v.litros, v.pinchada, v.vel = 0, True, 5
    p.j.objetos.update(bidon=1, rueda=1, ganzua=2)
    robot.tecla(pygame.K_i)
    _elegir(robot, "Herramientas y equipo")
    _elegir(robot, "rueda")
    assert v.pinchada and p.j.objetos["rueda"] == 1
    v.vel = 0
    _elegir(robot, "rueda")
    assert not v.pinchada and p.j.objetos["rueda"] == 0
    _elegir(robot, "Bidones")
    assert p.litros(v) > 0 and p.j.objetos["bidon"] == 0 and p.j.veh is v
    _elegir(robot, "ganzúas")
    assert p.j.objetos["ganzua"] == 2                         # herramienta automática, no acción ficticia


def test_i_tienda_directa_descansa_y_guarda_el_armario_real_aun_con_interruptores_apagados(robot, tmp_path):
    p = _partida(robot, trucos=False, sin_policia=True)
    _calle_despejada(p)
    p.tru()["tienda"] = True                                # objeto ya ganado en una partida anterior
    p.reloj, p.j.salud = 8 * 60, 20
    p.j.mochila = [dict(id="reloj", robado=True)]
    robot.tecla(pygame.K_i)
    _elegir(robot, "Tienda de campaña")
    assert robot.app.pila[-1].titulo == "Tu tienda de campaña"
    _elegir(robot, "Descansar")
    assert p.j.salud == p.j.salud_max and p.reloj == pytest.approx(((8 + T.AJ("tienda_horas")) % 24) * 60)
    _elegir(robot, "Tienda de campaña")
    _elegir(robot, "El armario de la tienda")
    _elegir(robot, "Guardar objetos de la mochila")
    _elegir(robot, "reloj")
    assert p.j.mochila == [] and p.almacen("tienda_trucos")["objetos"] == [dict(id="reloj", robado=True)]
    for _ in range(3):
        robot.tecla(pygame.K_ESCAPE)
    _elegir(robot, "Comida y bebida")                   # limpia armarios de casas perdidas, pero no la tienda ganada
    assert p.almacen("tienda_trucos")["objetos"] == [dict(id="reloj", robado=True)]
    archivo = tmp_path / "tienda-inventario.pbs"
    cifrado.escribir_json(str(archivo), p.a_dict(), cifrado=True)
    robot.app.empezar_partida(cifrado.leer_json(str(archivo)))
    p = robot.p
    assert not p.cfg["permitir_trucos"] and p.tru()["tienda"]
    assert p.almacen("tienda_trucos")["objetos"] == [dict(id="reloj", robado=True)]
    robot.tecla(pygame.K_i)
    _elegir(robot, "Tienda de campaña")
    assert robot.app.pila[-1].titulo == "Tu tienda de campaña"


@pytest.mark.parametrize("limite", ["sin_tienda", "vehiculo", "mar", "amigos", "servidor", "enlace"])
def test_i_tienda_no_otorga_objeto_ni_elude_restricciones(robot, monkeypatch, limite):
    p = _partida(robot, trucos=False)
    _calle_despejada(p)
    p.tru()["tienda"] = limite != "sin_tienda"
    if limite == "vehiculo":
        v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
        p._subir(v, False, callar=True)
    elif limite == "mar":
        x, y = p.mapas["mar"].punto_libre(800, 1200)
        p.cambiar_mapa("mar", x, y, 0)
    elif limite == "amigos":
        monkeypatch.setattr(p, "online_activo", lambda: True)
    elif limite == "servidor":
        p.en_servidor = True
    elif limite == "enlace":
        p.app.enlace = object()
    antes = (p.reloj, p.j.salud, p.pos(), p.j.veh, p.tru()["tienda"])
    robot.tecla(pygame.K_i)
    m = robot.app.pila[-1]
    _elegir(robot, "Tienda de campaña")
    assert robot.app.pila[-1] is m and m.titulo == "Inventario"
    assert antes == (p.reloj, p.j.salud, p.pos(), p.j.veh, p.tru()["tienda"])


@pytest.mark.parametrize("nivel", [1, 5])
def test_i_tienda_con_busqueda_aseo_y_armario_sin_dormir_ni_guardar(robot, nivel):
    p = _partida(robot, trucos=False, vida_realista=True)
    _calle_despejada(p)
    p.tru()["tienda"] = True
    p.j.estrellas, p.j.suciedad, p.j.salud = nivel, 100, 40
    assert p.sucio() and not p.truco("sin_suciedad")
    antes = (p.reloj, p.j.salud, p.pos(), p.j.estrellas)
    robot.tecla(pygame.K_i)
    _elegir(robot, "Tienda de campaña")
    m = robot.app.pila[-1]
    assert m.titulo == "Tu tienda de campaña" and p.sucio()
    assert not {"Descansar", "Guardar la partida"} & {o.texto for o in m.opciones}
    _elegir(robot, "Ducharte")
    assert p.j.suciedad == 0 and not p.truco("sin_suciedad")
    _elegir(robot, "El armario de la tienda")
    p.j.dinero = 89
    _elegir(robot, "Guardar todo el dinero")
    assert p.almacen("tienda_trucos")["dinero"] == 89
    robot.tecla(pygame.K_ESCAPE)
    _elegir(robot, "Recoger la tienda")
    assert robot.app.pila[-1].titulo == "Inventario"
    assert antes == (p.reloj, p.j.salud, p.pos(), p.j.estrellas)


def test_i_mochila_suelta_objeto_real_y_el_movil_abre_las_mismas_categorias(robot):
    p = _partida(robot, trucos=False)
    p.j.mochila = [dict(id="reloj", robado=True)]
    robot.tecla(pygame.K_i)
    categorias = [o.texto for o in robot.app.pila[-1].opciones]
    _elegir(robot, "Objetos de valor")
    antes = list(p.objetos)
    _elegir(robot, "reloj")
    nuevos = [o for o in p.objetos if o not in antes]
    assert len(nuevos) == 1 and nuevos[0].item == "reloj" and nuevos[0].no_auto and not p.j.mochila
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_m)
    _elegir(robot, "Inventario")
    assert robot.app.pila[-1].titulo == "Inventario" and [o.texto for o in robot.app.pila[-1].opciones] == categorias


def test_todas_las_armas_incluye_arsenal_local_cargado_y_seleccionable(robot):
    from juego import equipo_especial as E
    p = _partida(robot, sin_policia=True)
    p.j.armas["pistola"] = {"cargador": 3, "reserva": 17, "ampliado": True}
    conservada = copy.deepcopy(p.j.armas["pistola"])
    dinero, opciones = p.j.dinero, list(p.tru()["activos"])
    nuevas = {"mina_incendiaria", "lanzallamas", "extintor"} | {a["id"] for a in E.ARMAS}
    p.truco_hacer("todas_las_armas")
    assert set(p.armas_d) <= set(p.j.armas)
    assert p.j.armas["pistola"] == dict(conservada, silenciador=True)
    for ident in sorted(nuevas):
        a, municion = p.armas_d[ident], p.j.armas[ident]
        assert municion["cargador"] == p.capacidad(ident) > 0
        if ident == "lanzallamas":
            assert municion["ampliado"] and not municion.get("silenciador")
            assert municion["cargador"] == int(a["cargador"] * 1.5)
        else:
            assert municion["cargador"] == a["cargador"]
            assert not municion.get("ampliado") and not municion.get("silenciador")
        assert municion["reserva"] >= 200 if a["tipo"] in ("fuego", "explosivo") else municion["reserva"] == 0
        robot.tecla(pygame.K_i)
        _elegir(robot, "Armas")
        _elegir(robot, "Fuego y explosivos")
        _elegir(robot, a["nombre"])
        assert p.j.arma == ident and robot.app.pila[-1] is p
    assert p.j.dinero == dinero and p.tru()["activos"] == opciones
    antes = copy.deepcopy(p.j.armas)
    p.truco_hacer("todas_las_armas")
    assert p.j.armas == antes


def test_todas_las_armas_usa_registro_actual_sin_mutar_catalogo_ni_saltar_maestro(robot):
    p = _partida(robot, trucos=False)
    base = copy.deepcopy(p.app.datos["armas"])
    extra = dict(p.armas_d["pistola"], id="arma_local_de_prueba", nombre="Arma local de prueba")
    p.armas_d[extra["id"]] = extra
    p.orden_armas.append(extra["id"])
    antes = copy.deepcopy(p.j.armas)
    p.truco_hacer("todas_las_armas")
    assert p.j.armas == antes
    p.cfg["permitir_trucos"] = True
    p.truco_hacer("todas_las_armas")
    assert p.j.armas[extra["id"]]["cargador"] == p.capacidad(extra["id"]) == int(extra["cargador"] * 1.5)
    assert p.j.armas[extra["id"]]["silenciador"] and p.j.armas[extra["id"]]["ampliado"]
    assert p.j.armas[extra["id"]]["reserva"] >= 200
    assert p.app.datos["armas"] == base and p.armas_d[extra["id"]] is extra


def test_todas_las_armas_desde_el_movil_conserva_eleccion_estado_y_mejoras_al_cargar(robot, tmp_path):
    p = _partida(robot, sin_policia=True)
    p.dar_arma("pistola", 5)
    p.j.arma = "pistola"
    mia = p.j.armas[p.j.arma]
    assert not mia.get("silenciador") and not mia.get("ampliado") and not p.trucos_marcada()
    mia.update(cargador=2, reserva=5, silenciador=True, silenciador_usos=3, municion="normal")
    original = copy.deepcopy(mia)
    dinero = p.j.dinero
    robot.tecla(pygame.K_m)
    _elegir(robot, "Trucos")
    _elegir(robot, "Sí, ver los trucos")
    _elegir(robot, "Dinero y objetos")
    _elegir(robot, "Todas las armas")
    assert p.j.arma == "pistola" and p.j.armas[p.j.arma] is mia
    assert mia == dict(original, ampliado=True) and p.j.dinero == dinero
    assert p.trucos_marcada() and p.tru()["usos"] == 1
    inventario = copy.deepcopy(p.j.armas)
    _elegir(robot, "Todas las armas")
    assert p.j.armas == inventario and p.tru()["usos"] == 1
    archivo = tmp_path / "mejoras-inventario.pbs"
    cifrado.escribir_json(str(archivo), p.a_dict(), cifrado=True)
    robot.app.empezar_partida(cifrado.leer_json(str(archivo)))
    p = robot.p
    assert p.j.arma == "pistola" and p.j.armas == inventario
    assert p.tru()["usos"] == 1
    # Con el catálogo completo la acción aún puede reponer una mejora que falte.
    p.j.armas["pistola"].pop("ampliado")
    p.truco_hacer("todas_las_armas")
    assert p.j.armas == inventario and p.tru()["usos"] == 2


def test_todas_las_armas_respeta_exclusiones_y_objetos_por_recuperar(robot):
    p = _partida(robot)
    modelos = (("sin_ruido", dict(ruido=0), {"ampliado"}),
               ("una_plaza", dict(cargador=1), {"silenciador"}),
               ("excluido", dict(sin_silenciador=True, cargador=1), set()),
               ("otro_tipo", dict(tipo="defensa"), set()))
    for ident, cambios, _ in modelos:
        p.armas_d[ident] = dict(p.armas_d["pistola"], id=ident, **cambios)
    pendiente = dict(arma="navaja", estado="suelo", datos=dict(cargador=0, reserva=0, marca="propia"))
    p.j.armas.pop("navaja", None)
    p.tru()["arrojadas"] = [copy.deepcopy(pendiente)]
    p.truco_hacer("todas_las_armas")
    assert p.tru()["arrojadas"] == [pendiente] and "navaja" not in p.j.armas
    assert not p.j.armas["escopeta"].get("silenciador")
    assert not p.j.armas["punos"].get("ampliado") and not p.j.armas["punos"].get("silenciador")
    for ident, _, esperadas in modelos:
        assert {k for k in ("ampliado", "silenciador") if p.j.armas[ident].get(k)} == esperadas
