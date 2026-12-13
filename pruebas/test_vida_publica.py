"""Ocio adulto, límites de mayores y compras reales en la cafetería del centro."""
import copy

import pygame
import pytest

from juego import ciclo_vida as C, equipo_especial as E, necesidades_npc as N, necesidades
from juego import menus_cuidados_mayores as M, menus_lugar, menus_vida, encuentros
from juego.entidades import Jugador, Vehiculo
from juego.menus import Menu, Opcion
from pruebas.test_182_trucos import _poner
from pruebas.test_cuidados_mayores import _base
from pruebas.test_familia_cuidados import _sitio, _recargar
from pruebas.test_necesidades_npc import _base as _base_npc, _persona


def _ir(p, ident):
    p.salir_interior(silencio=True)
    return _sitio(p, ident)


def _publica(robot, edad=25, lugar="centro_civico"):
    p, s, _ = _base(robot, edad)
    return p, s, _ir(p, lugar)


def _cafe(robot, edad=25):
    p, s, l = _publica(robot, edad)
    assert l.d.get("carta") == "cafeteria"
    p.cfg["vida_realista"] = True
    p.j.hambre = p.j.sed = 80
    p.j.salud = 50
    menus_lugar.lugar(p, l)
    padre = p.app.pila[-1]
    opcion = next(o for o in padre.opciones if getattr(o, "carta_civica", False))
    opcion.accion()
    return p, s, l, padre, p.app.pila[-1]


@pytest.mark.parametrize("edad", [17, 18, 64, 65])
def test_edad_publica_no_rebaja_residencia_comida_ni_juegos_de_mayores(robot, edad):
    p, s, centro = _publica(robot, edad)
    assert s.aqui_actividad(centro) is (edad >= 18)
    ids = {a["id"] for a in s.actividades(centro)}
    assert ("tertulia_mayores" in ids) is (edad >= 18)
    assert ("ajedrez_mayores" in ids) is (edad >= 65)
    assert ("parchis_mayores" in ids) is (edad >= 65)
    assert M.es_suyo(p, centro) is (edad >= 18)
    parque = _ir(p, "parque")
    assert bool(s.actividades(parque)) is (edad >= 18)
    comedor = _ir(p, "comedor_social")
    assert bool(s.actividades(comedor)) is (edad >= 65)
    hospital = _ir(p, "hospital")
    dinero = p.j.dinero
    assert s.elegible() is (edad >= 65)
    assert s.aqui(hospital) is (edad >= 65)
    assert s.inscribir(hospital) is (edad >= 65)
    assert p.j.dinero == dinero - (45 if edad >= 65 else 0)


@pytest.mark.parametrize("fase", ["infancia", "transicion"])
def test_cumplir_dieciocho_no_abre_ocio_publico_antes_de_terminar_la_infancia(robot, fase):
    p, s, l = _publica(robot, 18)
    p.j.infancia.datos["fase"] = fase
    l.d = dict(l.d, carta="cafeteria")
    padre = p.app.pila[-1]
    antes = copy.deepcopy(s.datos), p.dia, p.reloj, p.j.animo, p.j.dinero
    assert not s.aqui_actividad(l) and not s.actividad(l, "tertulia_mayores")
    assert not M.opciones_lugar(p, l, padre)
    assert not menus_lugar.opciones_carta_civica(p, l, padre)
    assert (s.datos, p.dia, p.reloj, p.j.animo, p.j.dinero) == antes


def test_partida_sin_cuerpo_previo_puede_usar_ocio_publico_sin_activar_realismo(robot):
    p, s, l = _publica(robot)
    p.j.ciclo_vida = {}
    assert s.aqui_actividad(l) and not p.cfg["vida_realista"]
    assert C.edad(p) >= 18
    assert s.actividad(l, "tertulia_mayores")
    assert p.reloj == 600 and p.j.animo == 48


def test_recibos_antiguos_guardados_conservan_ids_y_actividades_independientes(robot):
    p, s, l = _publica(robot)
    s.datos.update(titular=C.cuerpo(p)["id"], actividades={"tertulia_mayores": p.dia})
    p = _recargar(robot, p)
    s, l = p.sis.cuidados_mayores, _ir(p, "centro_civico")
    antes = p.reloj, p.j.animo
    assert not s.actividad(l, "tertulia_mayores")
    m = M.menu(p, l)
    next(o for o in m.opciones if o.texto == "Tertulia del centro cívico").accion()
    assert (p.reloj, p.j.animo) == antes
    parque = _ir(p, "parque")
    assert s.actividad(parque, "parque_mayores")
    assert s.datos["actividades"] == {"tertulia_mayores": p.dia, "parque_mayores": p.dia}
    assert not s.actividad(parque, "parque_mayores")


def test_medianoche_guarda_la_fecha_final_y_no_confunde_el_animo_diario(robot):
    p, s, l = _publica(robot, lugar="parque")
    p.reloj = 1425
    assert s.actividad(l, "parque_mayores")
    assert (p.dia, p.reloj) == (2, 15)
    assert p.j.animo == pytest.approx(40 + (55 - 40) * .12 + 5)
    assert s.datos["actividades"]["parque_mayores"] == 2
    antes = p.reloj, p.j.animo
    assert not s.actividad(l, "parque_mayores")
    assert (p.reloj, p.j.animo) == antes


def test_marmota_y_fecha_atrasada_no_reabren_el_recibo_publico(robot):
    p, s, l = _publica(robot, lugar="parque")
    p.cfg["permitir_trucos"] = True
    _poner(p, "dia_marmota")
    p.reloj = 1430
    assert s.actividad(l, "parque_mayores") and p.dia == 1 and p.reloj == 20
    p.pasar_horas(24)
    assert not s.actividad(l, "parque_mayores")
    p.dia = 0
    antes = p.reloj, p.j.animo, copy.deepcopy(s.datos)
    assert not s.actividad(l, "parque_mayores")
    assert (p.reloj, p.j.animo, s.datos) == antes


def test_reloj_parado_no_crea_recibo_ni_beneficio_publico(robot, monkeypatch):
    p, s, l = _publica(robot)
    monkeypatch.setattr(p, "ritmo_reloj", lambda: 0)
    antes = p.dia, p.reloj, p.j.animo, copy.deepcopy(s.datos)
    assert not s.actividad(l, "tertulia_mayores")
    assert (p.dia, p.reloj, p.j.animo, s.datos) == antes


@pytest.mark.parametrize("modo", ["vehiculo", "red", "incapaz", "muerto", "otra_partida", "otro_lugar"])
def test_accion_publica_revalida_la_presencia_y_el_actor(robot, modo):
    p, s, l = _publica(robot)
    m = M.menu(p, l)
    accion = next(o.accion for o in m.opciones if o.texto == "Tertulia del centro cívico")
    if modo == "vehiculo":
        p.j.veh = Vehiculo(next(iter(p.modelos.values())), l.x, l.y)
    elif modo == "red":
        p.en_servidor = True
    elif modo == "incapaz":
        E.estado(p.j)["aturdido"] = 100
    elif modo == "muerto":
        C.cuerpo(p)["muerto"] = True
    elif modo == "otra_partida":
        p.app.partida = object()
    else:
        _ir(p, "hospital")
    antes = copy.deepcopy(s.datos), p.dia, p.reloj, p.j.animo, list(p.app.pila)
    accion()
    assert (s.datos, p.dia, p.reloj, p.j.animo, p.app.pila) == antes


@pytest.mark.parametrize("cambio", ["cerrado", "cubierto", "jugador", "cuerpo", "lugar"])
def test_callback_capturado_no_premia_otro_menu_cuerpo_o_lugar(robot, cambio):
    p, s, l = _publica(robot)
    m = M.menu(p, l)
    accion = next(o.accion for o in m.opciones if o.texto == "Tertulia del centro cívico")
    if cambio == "cerrado":
        p.app.cerrar(m)
    elif cambio == "cubierto":
        p.app.abrir(Menu(p.app, "Otro", [Opcion("Esperar")]))
    elif cambio == "jugador":
        p.j = Jugador()
        C.cuerpo(p)["edad_dias"] = 25 * C.ANIO
    elif cambio == "cuerpo":
        p.j.ciclo_vida["jugador"] = C.nuevo_cuerpo(p, edad=25)
    else:
        p.lugares = dict(p.lugares, centro_civico=copy.copy(l))
    antes = copy.deepcopy(s.datos), p.dia, p.reloj, p.j.animo, list(p.app.pila)
    accion()
    assert (s.datos, p.dia, p.reloj, p.j.animo, p.app.pila) == antes


def test_cubrir_y_restaurar_menu_durante_el_tiempo_no_completa_la_actividad(robot, monkeypatch):
    p, s, l = _publica(robot)
    m = M.menu(p, l)
    avanzar = p.pasar_horas

    def interrumpir(horas, dormir=False):
        avanzar(horas / 2, dormir=dormir)
        cubierta = Menu(p.app, "Otra actividad", [Opcion("Esperar")])
        p.app.abrir(cubierta)
        avanzar(horas / 2, dormir=dormir)
        p.app.cerrar(cubierta)

    monkeypatch.setattr(p, "pasar_horas", interrumpir)
    next(o for o in m.opciones if o.texto == "Tertulia del centro cívico").accion()
    assert p.app.pila[-1] is m and p.reloj == 600 and p.j.animo == 40
    assert "tertulia_mayores" not in s.datos.get("actividades", {})


def test_muerte_natural_interrumpe_ocio_sin_beneficio_de_finalizacion(robot):
    p, s, l = _publica(robot, lugar="parque")
    p.cfg["vida_realista"] = True
    C._terminal(C.cuerpo(p), "vejez")
    m = M.menu(p, l)
    next(o for o in m.opciones if o.texto == "Descansar al aire libre en el parque").accion()
    assert C.cuerpo(p)["muerto"] and p.j.ciclo_vida["muerte_pendiente"]
    assert p.reloj == 540 + C.AGONIA_MINUTOS
    assert "parque_mayores" not in s.datos.get("actividades", {})


def test_dato_sin_edad_conserva_sesenta_y_cinco_y_no_rebaja_comida_o_mesa(robot):
    p, s, l = _publica(robot)
    p.datos = dict(p.datos, actividades_mayores=copy.deepcopy(p.datos["actividades_mayores"]))
    for a in p.datos["actividades_mayores"]:
        if a["tipo"] in ("mesa", "comida"):
            a["edad_min"] = 18
        else:
            a.pop("edad_min", None)
    assert not s.actividades(l)
    comedor = _ir(p, "comedor_social")
    assert not s.actividad(comedor, "comida_mayores")
    C.cuerpo(p)["edad_dias"] = 65 * C.ANIO
    assert s.actividad(comedor, "comida_mayores")


def test_cafeteria_conserva_cursos_precios_efectos_y_ayuda_sin_duplicados(robot):
    p, s, l, padre, carta = _cafe(robot)
    assert isinstance(carta, Menu) and carta is not padre
    assert sum(o.texto.startswith("Curso de " + menus_vida.HAB_NOMBRE["resistencia"] + ":") for o in padre.opciones) == 1
    assert len(menus_lugar.carta_de(p, l)) == 7
    for o in carta.opciones:
        assert o.ayuda
    m = next(o for o in carta.opciones if o.texto.startswith("Sándwich mixto:"))
    precio = int(4 * p.mercado("comida", l.id))
    dinero, reloj = p.j.dinero, p.reloj
    carta.i = carta.opciones.index(m)
    robot.tecla(pygame.K_F1)
    assert m.ayuda in robot.dicho()
    robot.tecla(pygame.K_RETURN)
    assert p.j.dinero == dinero - precio and p.j.hambre == 45 and p.j.sed == 80
    assert p.j.salud == 62 and p.reloj == reloj
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is padre
    for _ in range(3):
        padre.refrescar(False)
        menus_lugar._ampliar_edificio(p, l, padre)
        assert sum(getattr(o, "carta_civica", False) for o in padre.opciones) == 1
        assert sum(getattr(o, "cuidados_mayores", False) for o in padre.opciones) == 1
        assert sum(o.texto.startswith("Curso de " + menus_vida.HAB_NOMBRE["resistencia"] + ":") for o in padre.opciones) == 1


@pytest.mark.parametrize("modo", ["cerrado", "cubierto", "jugador", "cuerpo", "fuera", "vehiculo", "red", "muerto"])
def test_cafe_capturado_no_cobra_ni_consume_para_un_contexto_invalido(robot, modo):
    p, s, l, padre, carta = _cafe(robot)
    accion = next(o.accion for o in carta.opciones if o.texto.startswith("Sándwich mixto:"))
    if modo == "cerrado":
        p.app.cerrar(carta)
    elif modo == "cubierto":
        p.app.abrir(Menu(p.app, "Otro", [Opcion("Esperar")]))
    elif modo == "jugador":
        p.j = Jugador()
        C.cuerpo(p)["edad_dias"] = 25 * C.ANIO
    elif modo == "cuerpo":
        p.j.ciclo_vida["jugador"] = C.nuevo_cuerpo(p, edad=25)
    elif modo == "fuera":
        _ir(p, "hospital")
    elif modo == "vehiculo":
        p.j.veh = Vehiculo(next(iter(p.modelos.values())), l.x, l.y)
    elif modo == "red":
        p.en_servidor = True
    else:
        C.cuerpo(p)["muerto"] = True
    antes = p.j.dinero, p.j.hambre, p.j.sed, p.j.salud, p.reloj, list(p.app.pila)
    accion()
    assert (p.j.dinero, p.j.hambre, p.j.sed, p.j.salud, p.reloj, p.app.pila) == antes


def test_cafe_rechaza_sin_fondos_pero_cobra_consumo_sin_hambre(robot):
    p, s, l, padre, carta = _cafe(robot)
    accion = next(o.accion for o in carta.opciones if o.texto.startswith("Sándwich mixto:"))
    p.j.dinero = p.j.banco = 0
    antes = p.j.hambre, p.j.sed, p.j.salud
    accion()
    assert p.j.dinero == 0 and (p.j.hambre, p.j.sed, p.j.salud) == antes
    p.j.dinero = 100
    p.j.salud, p.j.hambre, p.j.sed = p.j.salud_max, 0, 0
    accion()
    assert p.j.dinero == 100 - int(4 * p.mercado("comida", l.id))
    assert p.j.hambre == p.j.sed == 0 and p.j.salud == p.j.salud_max


@pytest.mark.parametrize("cubierto", [False, True])
def test_entrada_antigua_a_cafeteria_no_abre_desde_otro_menu(robot, cubierto):
    p, s, l, padre, carta = _cafe(robot)
    p.app.cerrar(carta)
    entrada = next(o.accion for o in padre.opciones if getattr(o, "carta_civica", False))
    if cubierto:
        p.app.abrir(Menu(p.app, "Otro", [Opcion("Esperar")]))
    else:
        p.app.cerrar(padre)
    pila = list(p.app.pila)
    entrada()
    assert p.app.pila == pila


def test_fuente_y_ocio_publico_coexisten_en_menu_real_de_alameda(robot):
    p, s, l = _publica(robot, lugar="parque")
    p.cfg["vida_realista"] = True
    menus_lugar.lugar(p, l)
    m = p.app.pila[-1]
    for _ in range(3):
        menus_lugar._ampliar_edificio(p, l, m)
        m.refrescar(False)
        assert sum(o.texto == "Beber agua de la fuente" for o in m.opciones) == 1
        opciones = [o for o in m.opciones if getattr(o, "cuidados_mayores", False)]
        assert len(opciones) == 1 and opciones[0].ayuda
        assert opciones[0].texto == "Actividades del parque y del centro cívico"
    opciones[0].accion()
    ocio = p.app.pila[-1]
    siguiente = next(o for o in ocio.opciones if o.texto == "Descansar al aire libre en el parque")
    ocio.i = ocio.opciones.index(siguiente)
    robot.tecla(pygame.K_F1)
    assert siguiente.ayuda in robot.dicho()


def test_npc_llega_a_cafeteria_compra_con_su_bolsillo_y_consume_tiempo_real(robot):
    p = _base_npc(robot)
    l = p.lugares["centro_civico"]
    assert l.d.get("carta") == "cafeteria"
    q = _persona(p, "banda", l, 100)
    q.x, q.y = next((l.x + dx, l.y + dy) for dx, dy in ((8, 0), (-8, 0), (0, 8), (0, -8))
                    if p.mundo.transitable(l.x + dx, l.y + dy))
    q.hambre = 90
    q.hostil = False
    assert N.persona(p, q, .05)
    assert q.necesidades_npc["lugar"] == l.id
    assert q.necesidades_npc["fase"] == "camino" and q.dinero == 100
    for _ in range(1200):
        robot.frames(1, dt=.05)
        if q.necesidades_npc.get("fase") == "cuidado":
            break
    a = q.necesidades_npc
    assert a.get("fase") == "cuidado" and N.dentro(p, q) is l
    assert q.dist(l.x, l.y) <= 2.5 and a["pagado"] > 0
    coste, hambre, efecto, demora = a["pagado"], q.hambre, a["oferta"]["hambre"], a["restante"]
    jugador = p.j.dinero, p.j.hambre, p.j.sed, p.j.salud
    N.avanzar(p, demora / 2)
    assert q.hambre > hambre and q.dinero == 100 - coste
    N.avanzar(p, demora / 2)
    assert q.hambre == pytest.approx(hambre + demora * necesidades.HAMBRE_POR_MINUTO - efecto)
    assert q.necesidades_compras == 1 and q.tr_bolsillo["dinero"] == q.dinero == 100 - coste
    assert (p.j.dinero, p.j.hambre, p.j.sed, p.j.salud) == jugador


@pytest.mark.parametrize("cambio", ["jugador", "cuerpo"])
def test_reemplazo_durante_la_actividad_no_premia_al_sucesor(robot, monkeypatch, cambio):
    p, s, l = _publica(robot)
    anterior, cuerpo = p.j, C.cuerpo(p)
    avanzar = p.pasar_horas

    def reemplazar(horas, dormir=False):
        avanzar(horas / 2, dormir=dormir)
        if cambio == "jugador":
            p.j = Jugador()
        C.cuerpo(p).update(id="sucesor", edad_dias=25 * C.ANIO)
        p.j.animo = 31
        avanzar(horas / 2, dormir=dormir)

    monkeypatch.setattr(p, "pasar_horas", reemplazar)
    assert not s.actividad(l, "tertulia_mayores")
    assert p.j.animo == 31
    assert "tertulia_mayores" not in s.datos.get("actividades", {})
    if cambio == "jugador":
        assert anterior.animo == 40 and C.cuerpo(p) is not cuerpo


def test_horario_real_impide_una_actividad_y_una_compra_con_menu_antiguo(robot):
    p, s, l, padre, carta = _cafe(robot)
    p.cfg["horarios"] = "todo"
    horario = encuentros.horario_local(p, l)
    assert horario is not None
    abre, cierra, _ = horario
    p.reloj = (cierra % 24) * 60
    assert not encuentros.local_abierto(p, l)[0]
    accion = next(o.accion for o in carta.opciones if o.texto.startswith("Sándwich mixto:"))
    antes = p.j.dinero, p.j.hambre, p.reloj
    accion()
    assert not s.actividad(l, "tertulia_mayores")
    assert (p.j.dinero, p.j.hambre, p.reloj) == antes


@pytest.mark.parametrize("minima", [21, 64, 65])
def test_la_ayuda_del_menu_refleja_la_edad_publica_configurada(robot, minima):
    p, s, l = _publica(robot, 70)
    p.datos = dict(p.datos, actividades_mayores=copy.deepcopy(p.datos["actividades_mayores"]))
    actividad = next(a for a in p.datos["actividades_mayores"] if a["id"] == "tertulia_mayores")
    actividad["edad_min"] = minima
    C.cuerpo(p)["edad_dias"] = (minima - 1) * C.ANIO
    assert not s.actividades(l) and not M.opciones_lugar(p, l)
    C.cuerpo(p)["edad_dias"] = minima * C.ANIO
    opcion = M.opciones_lugar(p, l)[0]
    if minima < 65:
        assert opcion.texto == "Actividades del parque y del centro cívico"
        assert opcion.ayuda.startswith(f"Desde los {minima} años y tras la infancia,")
        assert "65 años" not in opcion.ayuda and "18 años" not in opcion.ayuda
    else:
        assert opcion.texto == "Actividades para mayores"
        assert opcion.ayuda.startswith("Desde los 65 años,")
    assert s.actividad(l, "tertulia_mayores")
    assert p.reloj == 600 and p.j.animo == 48
