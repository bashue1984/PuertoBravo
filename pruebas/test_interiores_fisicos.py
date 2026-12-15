"""La puerta, el mobiliario y la caja usan los actores y transacciones nativos."""
import copy
import json
import math
import os

import pygame
import pytest

from juego import combate_interiores as CI, ciclo_vida as C, necesidades_npc as N
from juego import nucleo_estado as NE, nucleo_espiritu as NS, menus_juego, plano_interior, sucesion_laboral as S
from juego.personal_interiores import TAG, clave
from juego.menus import Menu
from juego import cifrado, rutas, compra
from editor import modelo
from editor.esquema import SECCIONES
from pruebas.test_esquemas_de_datos import _claves_desconocidas
from pruebas.test_necesidades_npc import _base, _persona
from pruebas.test_171_cocina import _sin_azar


def preparar(robot):
    p = _base(robot)
    p.datos = copy.deepcopy(p.datos)
    _sin_azar()
    p.cfg["movimiento"] = "brujula"
    p.cfg["invulnerable"] = True
    p.cfg["vida_realista"] = False
    p.cfg["horarios"] = "nada"
    p.mision = p.trabajo = None
    p.vehiculos, p.objetos, p.explosiones = [], [], []
    l = p.lugares["tienda_paco"]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    p.j.dinero, p.j.encima = 1000, []
    p.reloj = 12 * 60
    assert p.sis.comercio_local.negocio(l) is None
    return p, l


def elegir(robot, texto):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu)
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith(texto))
    accion = m.opciones[m.i].accion
    robot.tecla(pygame.K_RETURN)
    return accion


def abrir(robot, p, l):
    menus_juego.lugar(p, l)
    menu = p.app.pila[-1]
    assert isinstance(menu, Menu)
    assert any(o.texto == "Recorrer el local por dentro: los pasillos, con una cesta"
               for o in menu.opciones), [o.texto for o in menu.opciones]
    elegir(robot, "Paseo libre dentro del edificio")
    s = p.app.pila[-1]
    assert isinstance(s, CI.Escena) and s.plano is not None
    return s


def situar(s, ident):
    punto = next(o for o in s.plano.puntos if o["id"] == ident)
    s.xy = punto["x"], punto["y"]
    return punto


def caminar(robot, s, destino):
    """Pulsaciones y fotogramas reales siguiendo los nodos sólidos del plano."""
    ruta = s.mundo.ruta(*s.xy, *destino)
    assert ruta
    for x, y in ruta:
        for _ in range(120):
            dx, dy = x - s.xy[0], y - s.xy[1]
            if math.hypot(dx, dy) <= .22:
                break
            k = (pygame.K_RIGHT if dx > 0 else pygame.K_LEFT) if abs(dx) > abs(dy) else (
                pygame.K_UP if dy > 0 else pygame.K_DOWN)
            robot.tecla(k)
            robot.frames(1, mantener=(k,), dt=.025)
            assert s.mundo.transitable(*s.xy)
        else:
            pytest.fail("La marcha nativa no alcanzó el nodo del plano.")
    assert math.dist(s.xy, destino) <= .3


def pedido(robot, p, s):
    situar(s, "alimentos")
    robot.tecla(pygame.K_RETURN)
    prod = next(prod for _, genero in p.surtido(s.l) for prod in genero
                if prod["pasillo"] in next(o for o in s.plano.puntos if o["id"] == "alimentos")["pasillos"])
    elegir(robot, prod["nombre"] + ":")
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s
    return prod


def test_recorrido_nativo_de_cesta_permanece_utilizable(robot):
    p, l = preparar(robot)
    menus_juego.lugar(p, l)
    elegir(robot, "Recorrer el local por dentro: los pasillos, con una cesta")
    assert isinstance(p.app.pila[-1], compra.Tienda)
    assert p.j.dinero == 1000 and p.j.encima == []
    robot.tecla(pygame.K_ESCAPE)
    # La tienda de pasillos sigue siendo una opción independiente del paseo físico.
    assert isinstance(p.app.pila[-1], Menu)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p
    s = abrir(robot, p, l)
    assert isinstance(s, CI.Escena) and s.plano is not None


def test_recorrido_real_estante_caja_salida_y_mismo_dependiente(robot):
    p, l = preparar(robot)
    exterior, buscado = p.pos(), p.j.puntos_busqueda
    s = abrir(robot, p, l)
    q = s._dependiente_fisico
    cuerpo = C.cuerpo(p, q)["id"]
    bolsillo = copy.deepcopy(q.tr_bolsillo)
    assert q in p.personas and s.gente.count(q) == 1 and q.tag == TAG
    assert s.xy == s.plano.entrada
    punto = next(o for o in s.plano.puntos if o["id"] == "alimentos")
    caminar(robot, s, (punto["x"], punto["y"]))
    robot.tecla(pygame.K_RETURN)
    prod = next(prod for _, genero in p.surtido(l) for prod in genero if prod["pasillo"] in punto["pasillos"])
    elegir(robot, prod["nombre"] + ":")
    assert p.j.encima == [] and p.j.dinero == 1000
    robot.tecla(pygame.K_ESCAPE)
    caminar(robot, s, (s.plano.mostrador["x"], s.plano.mostrador["y"]))
    precio = p.precio_producto(l, prod)
    robot.tecla(pygame.K_RETURN)
    repetir = elegir(robot, "Pagar el pedido")
    assert p.j.dinero == 1000 - precio
    assert p.j.encima == [p._lote_de(prod)]
    despues = copy.deepcopy((p.j.dinero, p.j.encima, p.j.stats))
    repetir()
    assert (p.j.dinero, p.j.encima, p.j.stats) == despues
    assert q.tr_bolsillo == bolsillo and C.cuerpo(p, q)["id"] == cuerpo
    assert p.sis.comercio_local.negocio(l) is None
    caminar(robot, s, s.plano.entrada)
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and p.pos() == exterior
    assert p.j.puntos_busqueda == buscado and q in p.personas
    s = abrir(robot, p, l)
    assert s._dependiente_fisico is q and s.gente.count(q) == 1


def test_mueble_bloquea_marcha_nativa_y_ruta_rodea_sus_bordes(robot):
    p, l = preparar(robot)
    s = abrir(robot, p, l)
    s.xy = (42., 50.)
    robot.tecla(pygame.K_RIGHT)
    robot.frames(50, mantener=(pygame.K_RIGHT,), dt=.05)
    assert 42 < s.xy[0] < 43 and s.xy[1] == pytest.approx(50)
    assert s.mundo.superficie(44, 50) == "pared"
    ruta = s.mundo.ruta(42, 50, 47, 50)
    assert ruta[0] == (42, 50) and ruta[-1] == (47, 50)
    assert all(s.mundo.transitable(*punto) for punto in ruta)
    assert any(y < 46 or y > 54 for _, y in ruta)


@pytest.mark.parametrize("cambio", ["distancia", "cierre", "cuerpo", "dependiente", "precio"])
def test_caja_revalida_callback_antes_de_cobrar(robot, cambio):
    p, l = preparar(robot)
    s = abrir(robot, p, l)
    prod = pedido(robot, p, s)
    situar(s, "mostrador")
    robot.tecla(pygame.K_RETURN)
    accion = next(o.accion for o in p.app.pila[-1].opciones if o.texto == "Pagar el pedido")
    antes = copy.deepcopy((p.j.dinero, p.j.encima, p.j.stats))
    if cambio == "distancia":
        s.xy = s.plano.entrada
    elif cambio == "cierre":
        p.j.locales_vetados[l.id] = {"hasta": p.dia + 1}
    elif cambio == "cuerpo":
        C.cuerpo(p)["id"] = "otro-cuerpo-real"
    elif cambio == "dependiente":
        s._dependiente_fisico.salud = 0
    else:
        prod["precio"] = prod.get("precio", 1) + 17
    accion()
    assert (p.j.dinero, p.j.encima, p.j.stats) == antes


def test_puerta_remota_o_vetada_no_crea_empleado_y_salida_cerrada_sigue_util(robot):
    p, l = preparar(robot)
    p.j.x, p.j.y = l.x + 100, l.y + 100
    assert not CI.abrir(p, l)
    assert p.j.comunidad.interiores == {} and not any(q.tag == TAG for q in p.personas)
    p.j.x, p.j.y = l.x, l.y
    p.j.locales_vetados[l.id] = {"hasta": p.dia + 1}
    assert not CI.abrir(p, l) and not any(q.tag == TAG for q in p.personas)
    p.j.locales_vetados.clear()
    s = abrir(robot, p, l)
    p.j.locales_vetados[l.id] = {"hasta": p.dia + 1}
    situar(s, "salida")
    robot.tecla(pygame.K_l)
    elegir(robot, "Usar el punto cercano")
    assert p.app.pila[-1] is p


def test_guardado_recupera_personal_bolsillo_y_posicion_sin_copia_extra(robot):
    p, l = preparar(robot)
    s = abrir(robot, p, l)
    q = s._dependiente_fisico
    q.tr_bolsillo["objetos"] = [{"id": "objeto_de_mod", "serie": {"lote": 4}}]
    q.tr_bolsillo["dinero"] = q.dinero = 71
    s.posiciones[q] = (60., 60.)
    cuerpo = C.cuerpo(p, q)["id"]
    d = json.loads(json.dumps(p.a_dict()))
    fila = d["jugador"]["interiores_fisicos"]["personal"][clave(l)]
    assert fila["rol"] == "cajero" and fila["origen"] == TAG
    assert fila["cuerpo"]["ciclo_vida"]["id"] == cuerpo
    p.app.cerrar(s)
    while p.app.pila[-1] is not p:
        p.app.cerrar(p.app.pila[-1])
    p.app.empezar_partida(d)
    p = robot.p
    l = p.lugares[l.id]
    s = abrir(robot, p, l)
    nuevo = s._dependiente_fisico
    assert nuevo is not q and C.cuerpo(p, nuevo)["id"] == cuerpo
    assert nuevo.dinero == nuevo.tr_bolsillo["dinero"] == 71
    assert nuevo.tr_bolsillo["objetos"] == [{"id": "objeto_de_mod", "serie": {"lote": 4}}]
    assert s.posiciones[nuevo] == (60., 60.)
    assert sum(C.cuerpo(p, a)["id"] == cuerpo for a in p.personas) == 1


def test_dependiente_muerto_no_se_regenera_y_empleado_asignado_no_duplica(robot):
    p, l = preparar(robot)
    s = abrir(robot, p, l)
    q = s._dependiente_fisico
    q.muerto, q.salud = True, 0
    p.sis.interiores_fisicos.personal.guardar()
    p.app.cerrar(s)
    while p.app.pila[-1] is not p:
        p.app.cerrar(p.app.pila[-1])
    assert CI.abrir(p, l)
    s = p.app.pila[-1]
    assert s._dependiente_fisico is None and sum(a.tag == TAG for a in p.personas) == 1
    empleado = _persona(p, lugar=l)
    empleado._sucesion_empleado = l.id
    empleado.necesidades_lugar, empleado.necesidades_mapa = l.id, l.mapa
    robot.frames(1, dt=.05)
    assert s._dependiente_fisico is empleado and s.gente.count(empleado) == 1


def test_cliente_real_entra_paga_solo_una_vez_sale_por_puerta_y_vuelve(robot):
    p, l = preparar(robot)
    p.cfg["vida_realista"] = True
    q = _persona(p, lugar=l, dinero=100)
    q.estado, q.arma, q.hostil, q.activo = "quieto", None, False, False
    N._preparar(p, q)
    q.hambre = 90
    oferta = next(o for o in N._ofertas(p, l, "hambre") if o.get("producto"))
    q.necesidades_npc = {"fase": "camino", "mapa": l.mapa, "lugar": l.id, "necesidad": "hambre",
                        "oferta": oferta, "ruta": [], "retorno": {"xy": [l.x, l.y], "bloque": q.bloque,
                                                                  "u": q.u, "estado": "quieto"}}
    s = abrir(robot, p, l)
    assert q not in s.gente
    robot.frames(2, dt=.05)
    assert q in s.gente and s.gente.count(q) == 1
    assert p.sis.interiores_fisicos.caja.esperando(q) and q.dinero == 100
    for _ in range(700):
        robot.frames(1, dt=.05)
        if q.necesidades_npc.get("fase") == "cuidado":
            break
    else:
        pytest.fail("El cliente no alcanzó y pagó en la caja física.")
    coste = q.necesidades_npc["pagado"]
    assert coste > 0 and q.dinero == q.tr_bolsillo["dinero"] == 100 - coste
    q.necesidades_npc["restante"] = 1000
    robot.frames(45, dt=.05)
    assert math.dist(s.posiciones[q], s.plano.entrada) > 1
    assert q.dinero == 100 - coste and p.j.dinero == 1000
    q.necesidades_npc["restante"] = .001
    for _ in range(500):
        robot.frames(1, dt=.05)
        if q not in s.gente and not q.necesidades_npc.get("fase"):
            break
    else:
        pytest.fail("El cliente no terminó su salida y retorno nativos.")
    assert q in p.personas and q.necesidades_lugar is None
    assert q.dinero == q.tr_bolsillo["dinero"] == 100 - coste
    assert q.necesidades_compras == 1 and p.j.encima == []


def test_dependiente_del_nucleo_reencarna_y_carga_su_mismo_patrimonio(robot):
    p, l = preparar(robot)
    s = abrir(robot, p, l)
    q = s._dependiente_fisico
    q.ficha["confianza"] = 100
    assert p.sis.nucleo.agregar(q)
    identidad = NE.ficha(p, q)["id"]
    q.tr_bolsillo["objetos"] = [{"id": "objeto_de_mod", "dueno": identidad}]
    p.sis.interiores_fisicos.personal.guardar()
    anterior = C.cuerpo(p, q)["id"]
    assert NS.entrar(p, q)
    assert NS.reencarnar(p, q)
    actual = C.cuerpo(p, q)["id"]
    assert actual != anterior and NE.ficha(p, q)["id"] == identidad
    d = json.loads(json.dumps(p.a_dict()))
    p.app.cerrar(s)
    while p.app.pila[-1] is not p:
        p.app.cerrar(p.app.pila[-1])
    p.app.empezar_partida(d)
    p = robot.p
    s = abrir(robot, p, p.lugares[l.id])
    nuevo = s._dependiente_fisico
    assert nuevo is not None and NE.ficha(p, nuevo)["id"] == identidad
    assert C.cuerpo(p, nuevo)["id"] == actual and NE.miembro(p, nuevo)
    assert nuevo.tr_bolsillo["objetos"] == [{"id": "objeto_de_mod", "dueno": identidad}]


def test_plano_invalido_no_activa_un_menu_fisico_parcial(robot):
    p, l = preparar(robot)
    p.datos = copy.deepcopy(p.datos)
    fila = p.datos["interiores_fisicos"][0]
    fila["obstaculos"].append(dict(x_min=38, x_max=62, y_min=41, y_max=42))
    assert plano_interior.cargar(p, l) is None
    assert not p.sis.interiores_fisicos.tiene_plano(l)


def test_asignacion_nativa_despues_de_guardar_conserva_dependiente_anterior_una_vez(robot):
    p, l = preparar(robot)
    s = abrir(robot, p, l)
    q = s._dependiente_fisico
    ident = C.cuerpo(p, q)["id"]
    q.tr_bolsillo["objetos"] = [{"id": "objeto_de_mod", "serie": "empleado-anterior"}]
    q.dinero = q.tr_bolsillo["dinero"] = 61
    p.app.cerrar(s)
    while p.app.pila[-1] is not p:
        p.app.cerrar(p.app.pila[-1])
    p.j.contrato = {"empleo": "comercio", "puesto": 0, "jefe": "Responsable de prueba", "caracter": "justo",
                    "desde": p.dia, "fin": p.dia + 7, "turnos": 0, "calidad": [], "avisos": 0,
                    "meritos": 0, "periodos": 0}
    assert S.asignar(p, l, p.j.contrato)
    assert p.j.comunidad.interiores["personal"][clave(l)]["rol"] == "cajero"
    d = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(d)
    p = robot.p
    l = p.lugares[l.id]
    assert not any(getattr(a, "tag", None) == TAG for a in p.personas)
    s = abrir(robot, p, l)
    anteriores = [a for a in p.personas if C.cuerpo(p, a)["id"] == ident]
    assert len(anteriores) == 1
    anterior = anteriores[0]
    assert anterior is not s._dependiente_fisico and anterior.tag is None
    assert anterior.necesidades_npc["fase"] == "salir"
    assert anterior.dinero == anterior.tr_bolsillo["dinero"] == 61
    assert anterior.tr_bolsillo["objetos"] == [{"id": "objeto_de_mod", "serie": "empleado-anterior"}]
    assert getattr(s._dependiente_fisico, "_sucesion_jefe", None) or getattr(s._dependiente_fisico, "_sucesion_empleado", None)
    d = json.loads(json.dumps(p.a_dict()))
    fila = d["jugador"]["interiores_fisicos"]["personal"][clave(l)]
    assert fila["rol"] == "cedido" and "cuerpo" not in fila
    filas = d["necesidades_npc"]["mapas"][l.mapa]
    assert sum(f["cuerpo"]["ciclo_vida"]["id"] == ident for f in filas) == 1


def test_datos_del_plano_pasan_el_validador_nativo_sin_errores_ni_claves_ocultas():
    datos = cifrado.leer_json(os.path.join(rutas.DATOS, "interiores_fisicos.json"))
    assert any(k == "interiores_fisicos" and esquema == "interior_fisico"
               for k, _, esquema in SECCIONES)
    assert len(datos["interiores_fisicos"]) == 9
    mod = modelo.Mod.desde_crudo(datos)
    errores, _ = modelo.comprobar(mod, modelo.Catalogo())
    assert errores == []
    assert _claves_desconocidas(mod.secciones["interiores_fisicos"], "interiores_fisicos", []) == []
    for fila in datos["interiores_fisicos"]:
        plano = plano_interior.Plano(fila)
        assert plano.ruta(*plano.entrada, plano.mostrador["x"], plano.mostrador["y"])
