"""El mismo ejemplar viaja, se guarda, se vende y permite producción finita."""
import copy

import pytest

from juego import vehiculos_epocas as V, empresa_temporal as ET
from juego import fabricacion_vehiculos as F, rehabilitacion as R, menus_lugar as ML
from pruebas.test_historica import partida, pasado, ir
from pruebas.test_rehabilitacion import _fabrica


def antiguo(p):
    return next(m for m in p.modelos.values() if m.get("epoca") == 1929
                and not m.get("vuela") and not m.get("barco"))


def trasladado(robot):
    p = partida(robot, permitir_trucos=False)
    pasado(p)
    mo = antiguo(p)
    v = p.crear_vehiculo(mo["id"], *p.pos(), 0, None)
    assert p.hacer_mio(v, callar=True)
    v.salud = v.salud_max * .6
    v.litros = 12.3
    v.equipo_especial = {"prueba_contenido": {"objetos": {"linterna": 2}}}
    p.j.veh = v
    assert V.seleccionar(p, v)
    token = v._rv_id
    ir(p, "casa_abuela")
    nuevo = next(x for x in p.vehiculos if getattr(x, "_rv_id", None) == token)
    return p, v, nuevo


def test_ejemplar_con_estado_y_contenido_no_se_duplica_al_viajar_o_cargar(robot):
    p, antes, v = trasladado(robot)
    assert antes.muerto and antes not in p.vehiculos and v is not antes
    assert v.salud == pytest.approx(v.salud_max * .6)
    assert v.litros == pytest.approx(12.3)
    assert v.equipo_especial == {"prueba_contenido": {"objetos": {"linterna": 2}}}
    assert p.es_mio(v) and p.j.veh is None
    assert not ET.conocido(p, "vehiculo", v.modelo["id"])
    token = v._rv_id
    viaje = copy.deepcopy(ET.estado(p)["viajes"]["ultimo"])
    p.eventos.emitir("viaje_temporal_completado", viaje=viaje)
    assert len([x for x in p.vehiculos if getattr(x, "_rv_id", None) == token]) == 1
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = robot.p
    vivos = [x for x in q.vehiculos if getattr(x, "_rv_id", None) == token]
    assert len(vivos) == 1 and vivos[0].equipo_especial == v.equipo_especial
    assert not any(V.de_ficha(f) == token for f in q.mis_lejos)


def test_no_se_transporta_sin_seleccion_y_la_seleccion_obsoleta_no_sustituye(robot):
    p = partida(robot, permitir_trucos=False)
    v = p.crear_vehiculo("taxi", *p.pos(), 0, None)
    p.hacer_mio(v, callar=True)
    token = V.ident(v)
    pasado(p)
    assert not any(getattr(x, "_rv_id", None) == token for x in p.vehiculos)
    ir(p, "casa_abuela")
    v = next(x for x in p.vehiculos if getattr(x, "_rv_id", None) == token)
    assert V.seleccionar(p, v)
    p.quitar_vehiculo(v)
    otro = p.crear_vehiculo("taxi", *p.pos(), 0, None)
    p.hacer_mio(otro, callar=True)
    segundo = V.ident(otro)
    pasado(p)
    assert not any(getattr(x, "_rv_id", None) in (token, segundo) for x in p.vehiculos)


@pytest.mark.parametrize("rechazo", ["movimiento", "fuego", "encargo", "prestamo"])
def test_transporte_rechaza_estado_no_disponible(robot, rechazo):
    p = partida(robot)
    v = p.crear_vehiculo("taxi", *p.pos(), 0, None)
    p.j.veh = v
    if rechazo == "movimiento":
        v.vel = 5
    elif rechazo == "fuego":
        v.ardiendo = 1
    elif rechazo == "encargo":
        v.tag = "mision"
    else:
        v.alquilado = True
    assert not V.seleccionar(p, v) and V.estado(p)["seleccion"] is None


def test_venta_real_desbloquea_y_callback_repetido_no_vuelve_a_pagar(robot):
    p, _, v = trasladado(robot)
    l = next(l for l in p.lugares.values() if l.tipo == "desguace" and l.mapa == p.mundo.id)
    p.j.x, p.j.y = l.x, l.y
    v.x, v.y = l.x, l.y
    p.j.veh = v
    ML._desguace(p, l)
    m = p.app.pila[-1]
    venta = next(o.accion for o in m.opciones if o.texto.startswith("Vender "))
    dinero = p.j.dinero
    venta()
    assert v.muerto and p.j.dinero > dinero
    assert ET.conocido(p, "vehiculo", v.modelo["id"], "presente")
    ganado = p.j.dinero
    venta()
    assert p.j.dinero == ganado


def test_fabricar_requiere_recursos_y_crea_un_vehiculo_por_lote(robot, monkeypatch):
    p, l = _fabrica(robot)
    modelo = p.modelos["taxi"]
    piezas, euros, horas = F.coste(modelo)
    p.j.objetos[R.COMPONENTES] = piezas - 1
    antes = p.j.dinero
    assert F.fabricar(p, l, modelo) is None and p.j.dinero == antes
    assert not ET.conocido(p, "vehiculo", modelo["id"])
    p.j.objetos[R.COMPONENTES] = piezas * 2
    p.j.dinero = euros * 2
    nativo = p.pasar_horas
    despues_reloj = []
    def avanzar(h):
        nativo(h)
        despues_reloj.append(p.j.dinero)
    monkeypatch.setattr(p, "pasar_horas", avanzar)
    v = F.fabricar(p, l, modelo)
    assert v is not None and p.es_mio(v)
    assert p.j.objetos[R.COMPONENTES] == piezas and p.j.dinero == despues_reloj[0] - euros
    assert p.j.stats["vehiculos_fabricados"] == 1
    assert ET.conocido(p, "vehiculo", modelo["id"], "1929")
    assert ET.conocido(p, "vehiculo", modelo["id"], "presente")


def test_fabricacion_no_completa_si_el_reloj_cambia_el_cuerpo(robot, monkeypatch):
    p, l = _fabrica(robot)
    modelo = p.modelos["taxi"]
    piezas, euros, _ = F.coste(modelo)
    p.j.objetos[R.COMPONENTES] = piezas
    p.j.dinero = euros
    def nuevo(horas):
        p.sis.espiritu.renacer_hospital()
    monkeypatch.setattr(p, "pasar_horas", nuevo)
    assert F.fabricar(p, l, modelo) is None
    assert p.j.objetos[R.COMPONENTES] == piezas and p.j.dinero == euros
    assert not ET.conocido(p, "vehiculo", modelo["id"])


def test_indices_de_propiedad_no_colisionan_entre_personas(robot):
    p = partida(robot, permitir_trucos=False)
    viejo = p.crear_vehiculo("taxi", *p.pos(), 0, None)
    assert p.hacer_mio(viejo, callar=True)
    viejo.mio_n = 1
    token_viejo = V.ident(viejo)
    pasado(p)
    mo = antiguo(p)
    nuevo = p.crear_vehiculo(mo["id"], *p.pos(), 0, None)
    assert p.hacer_mio(nuevo, callar=True)
    nuevo.mio_n = 1
    token_nuevo = V.ident(nuevo)
    assert V.seleccionar(p, nuevo)
    ir(p, "casa_abuela")
    ambos = [v for v in p.vehiculos if getattr(v, "_rv_id", None) in (token_viejo, token_nuevo)]
    assert len(ambos) == 2 and len({v.mio_n for v in ambos}) == 2
    assert all(p.es_mio(v) for v in ambos)


def test_barco_importado_se_amarra_sin_pisar_barco_actual(robot):
    p = partida(robot, permitir_trucos=False)
    modelo = next(m for m in p.modelos.values() if m.get("barco"))
    previo = {"modelo": modelo["id"], "nombre": "Barco presente", "salud": 71, "astillero": {"sonar": 1}}
    p.j.barco_actual = copy.deepcopy(previo)
    pasado(p)
    v = p.crear_vehiculo(modelo["id"], *p.pos(), 0, None)
    v.propio = True
    v.salud = 53
    v.litros = 9.2
    v.equipo_especial = {"carga": {"botiquin": 3}}
    p.j.barco_actual = {"modelo": modelo["id"], "nombre": "Barco pasado", "salud": 53, "astillero": {"bodega": 2}}
    p.j.veh = v
    assert V.seleccionar(p, v)
    token = v._rv_id
    ir(p, "casa_abuela")
    assert p.j.barco_actual == previo
    amarrados = [b for b in p.j.barcos if V.de_ficha(b) == token]
    assert len(amarrados) == 1
    assert amarrados[0]["salud"] == 53 and amarrados[0]["astillero"] == {"bodega": 2}
    assert p.lugares[amarrados[0]["en"]].tipo == "embarcadero"
    assert not any(getattr(x, "_rv_id", None) == token for x in p.vehiculos)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    assert robot.p.j.barco_actual == previo
    assert len([b for b in robot.p.j.barcos if V.de_ficha(b) == token]) == 1


def test_fabricar_barco_conserva_registro_anterior_y_prototipo_amarrado(robot):
    p, l = _fabrica(robot)
    modelo = next(m for m in p.modelos.values() if m.get("barco") and F.disponible(p, m))
    previo = {"modelo": modelo["id"], "nombre": "Ya navegando", "salud": 80}
    p.j.barco_actual = copy.deepcopy(previo)
    piezas, euros, _ = F.coste(modelo)
    p.j.objetos[R.COMPONENTES] = piezas
    p.j.dinero = euros + 10000
    v = F.fabricar(p, l, modelo)
    assert v is not None and v not in p.vehiculos
    assert p.j.barco_actual == previo and p.j.objetos[R.COMPONENTES] == 0
    doc = next(b for b in p.j.barcos if V.de_ficha(b) == v._rv_id)
    assert doc["modelo"] == modelo["id"] and doc["salud"] > 0
    assert ET.conocido(p, "vehiculo", modelo["id"])


@pytest.mark.parametrize("fraccion", [0., .5])
def test_fabricacion_sin_tiempo_completo_no_cobra_ni_produce(robot, monkeypatch, fraccion):
    p, l = _fabrica(robot)
    modelo = p.modelos["taxi"]
    piezas, euros, horas = F.coste(modelo)
    p.j.objetos[R.COMPONENTES] = piezas
    p.j.dinero = euros
    antes = copy.deepcopy((p.j.dinero, p.j.objetos, p.j.stats))
    existentes = list(p.vehiculos)
    def incompleto(h):
        p.eventos.emitir("pasar_horas", horas=h * fraccion, dormir=False)
    monkeypatch.setattr(p, "pasar_horas", incompleto)
    assert F.fabricar(p, l, modelo) is None
    assert (p.j.dinero, p.j.objetos, p.j.stats) == antes
    assert p.vehiculos == existentes and not ET.conocido(p, "vehiculo", modelo["id"])


def test_resumenes_de_traslados_no_guardan_copias_completas(robot):
    p, _, v = trasladado(robot)
    limite = V.AJ.entero("historial_recibos")
    for i in range(limite + 2):
        assert V.seleccionar(p, v)
        if ET.epoca(p) == "presente":
            pasado(p)
        else:
            ir(p, "casa_abuela")
        v = next(q for q in p.vehiculos if getattr(q, "_rv_id", None) == v._rv_id)
        filas = V.estado(p)["traslados"]
        assert len(filas) <= limite
        assert all(f.get("entregado") and "ficha" not in f and "barco" not in f for f in filas.values())
    token = v._rv_id
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    assert len([q for q in robot.p.vehiculos if getattr(q, "_rv_id", None) == token]) == 1
