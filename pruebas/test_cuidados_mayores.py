"""Cuidados del jugador mayor mediante el reloj, los pagos y los actores reales."""
import copy
import json
from pathlib import Path

import pytest

from editor import modelo
from editor.esquema_cuidados_mayores import aplicar
from juego import ciclo_vida as C, equipo_especial as E, familia_cuidados as F
from juego import menus_cuidados_mayores as M, menus_lugar, ocio_mesa
from juego.adultos import Adultos
from juego.cuidados_mayores import CuidadosMayores
from juego.entidades import Jugador, Vehiculo
from juego.estado_cuidados_mayores import EstadoCuidadosMayores
from juego.menus import Menu, Opcion
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_familia_cuidados import _sitio, _recargar


def _base(robot, edad=70):
    p = _partida(robot, trucos=False, vida_realista=False, horarios="apagado",
                 atropellos_realistas=False)
    p.j.dinero = 10000
    C.cuerpo(p).update(edad_dias=edad * C.ANIO, limite_dias=150 * C.ANIO)
    for k in ("hambre", "sed", "sueno", "suciedad"):
        setattr(p.j, k, 90.0)
    p.j.animo = 40.0
    l = _sitio(p, "hospital")
    return p, p.sis.cuidados_mayores, l


def _personal(p, l):
    return C.estado(p)["personal_cuidados"][l.id]


def _actor(p, personal):
    return next(q for q, r in p._familia_actores.items() if r is personal)


def test_el_estado_es_independiente_y_el_guardado_antiguo_no_inscribe():
    a, b = EstadoCuidadosMayores(), EstadoCuidadosMayores()
    a.datos["centros"] = {"hospital": {"pagado": 1}}
    b.de_dict(a.a_dict())
    b.datos["centros"]["hospital"]["pagado"] = 2
    assert a.datos["centros"]["hospital"]["pagado"] == 1
    b.de_dict({"cuidados_mayores_datos": []})
    assert b.datos == {}
    c = EstadoCuidadosMayores()
    c.de_dict({"dinero": 20})
    assert c.datos == {}


def test_el_jugador_mayor_entra_recibe_cuidados_reales_y_sale_libremente(robot, monkeypatch):
    atenciones, medianoches = [], []
    cuidar, normalizar = CuidadosMayores._al_tiempo, Adultos.dia_adultos

    def atender(s, minutos, dt=0.0):
        antes = s.j.animo
        centros = s.datos.get("centros", {})
        recibos = sum(r.get("atendido", 0) for r in centros.values())
        resultado = cuidar(s, minutos, dt)
        nuevos = sum(r.get("atendido", 0) for r in s.datos.get("centros", {}).values())
        if nuevos != recibos:
            atenciones.append((s.p.dia, s.p.reloj, nuevos - recibos, antes, s.j.animo))
        return resultado

    def medianoche(p):
        antes = p.j.animo
        resultado = normalizar(p)
        medianoches.append((p.dia, antes, p.j.animo, bool(p.j.perro)))
        return resultado

    # Observar ambos efectos reales sin reemplazar sus reglas ni apagar el resto del mundo.
    monkeypatch.setattr(CuidadosMayores, "_al_tiempo", atender)
    monkeypatch.setattr(Adultos, "dia_adultos", medianoche)
    p, s, l = _base(robot)
    menus_lugar.lugar(p, l)
    exterior = p.app.pila[-1]
    menus_lugar._ampliar_edificio(p, l, exterior)
    opciones = [o for o in exterior.opciones if getattr(o, "cuidados_mayores", False)]
    assert len(opciones) == 1
    opciones[0].accion()
    assert isinstance(p.app.pila[-1], Menu)
    assert s.inscribir(l)
    personal = _personal(p, l)
    assert _actor(p, personal).ciclo_vida is personal["cuerpo"]
    assert p.j.dinero == 9955 and personal["suministros"] == 1
    assert len(F._beneficiarios(p)) == 0
    assert not any(c is C.cuerpo(p) for r in F._todos(p) for c in [r["cuerpo"]])
    assert s.usar(l)
    assert (p.dia, p.reloj) == (2, 540)
    assert s.estado(l)["atendido"] == 1
    assert personal["ingresos"] == 90 and personal["consumidos"] == 1
    assert personal["suministros"] == 1
    assert p.j.hambre == p.j.sed == p.j.sueno == p.j.suciedad == 15
    # La medianoche aplica su normalización una vez; los sucesos ajenos conservan sus efectos.
    assert len(medianoches) == 1
    dia, antes, despues, perro = medianoches[0]
    assert dia == 2 and not perro
    assert despues == pytest.approx(antes + (55 - antes) * 0.12)
    # Solo al completar las 24 horas se añade el beneficio real de calidad 75.
    assert len(atenciones) == 1
    dia, hora, recibos, antes, despues = atenciones[0]
    assert (dia, hora, recibos) == (2, 540, 1)
    assert despues == pytest.approx(antes + 7.5)
    xy = p.j.x, p.j.y
    assert s.salir(l)
    assert (p.j.x, p.j.y) == xy and s.estado(l) is None
    dinero = p.j.dinero
    p.pasar_horas(24)
    assert p.j.dinero == dinero and personal["consumidos"] == 1


def test_guardar_cargar_conserva_cuidados_parciales_y_no_duplica_pago(robot):
    p, s, l = _base(robot)
    assert s.inscribir(l)
    p.pasar_horas(12)
    assert s.estado(l)["restante"] == 720
    p = _recargar(robot, p)
    s, l = p.sis.cuidados_mayores, p.lugares["hospital"]
    dinero = p.j.dinero
    assert s.estado(l)["restante"] == 720
    assert s.inscribir(l) and p.j.dinero == dinero
    p.pasar_horas(12)
    assert s.estado(l)["atendido"] == 1
    assert _personal(p, l)["consumidos"] == 1
    assert p.j.hambre == 15


def test_sin_personal_suministros_o_calidad_no_se_inventan_cuidados(robot):
    p, s, l = _base(robot)
    assert s.inscribir(l)
    personal = _personal(p, l)
    personal["suministros"] = 0
    p.pasar_horas(1)
    assert s.estado(l)["restante"] == 1440 and personal["consumidos"] == 0
    personal["suministros"] = 1
    personal["calidad"] = 0
    p.pasar_horas(1)
    assert s.estado(l)["restante"] == 1440
    personal["calidad"] = 75
    q = _actor(p, personal)
    E.estado(q)["aturdido"] = 10000
    p.pasar_horas(1)
    assert s.estado(l)["restante"] == 1440
    E.estado(q)["aturdido"] = 0
    q.salud = 50
    p.pasar_horas(24)
    assert personal["consumidos"] == 1
    assert p.j.hambre == pytest.approx(52.5)
    personal["muerto"] = personal["cuerpo"]["muerto"] = True
    dinero = p.j.dinero
    p.pasar_horas(24)
    assert personal["consumidos"] == 1 and p.j.dinero == dinero


def test_sin_dinero_la_renovacion_no_da_suministros_y_se_puede_reintentar(robot):
    p, s, l = _base(robot)
    assert s.inscribir(l)
    personal = _personal(p, l)
    p.j.dinero = p.j.banco = 0
    p.pasar_horas(15)
    assert p.dia == 2 and s.estado(l)["pendiente_pago"]
    assert personal["ingresos"] == 45 and personal["suministros"] == 1
    pendiente = s.estado(l)["restante"]
    p.pasar_horas(1)
    assert s.estado(l)["restante"] == pendiente
    assert not s.inscribir(l)
    p.j.dinero = 100
    assert s.inscribir(l)
    assert p.j.dinero == 55 and personal["ingresos"] == 90
    assert not s.estado(l)["pendiente_pago"]


def test_marcharse_cancela_los_cuidados_sin_teletransportar_ni_cobrar(robot):
    p, s, l = _base(robot)
    assert s.inscribir(l)
    p.j.x, p.j.y = l.x + 100, l.y
    p.salir_interior(silencio=True)
    xy, dinero = (p.j.x, p.j.y), p.j.dinero
    p.eventos.emitir("jugador", dt=0.0)
    assert not s.datos["sesion"]["activa"]
    p.pasar_horas(24)
    assert p.j.dinero == dinero and _personal(p, l)["consumidos"] == 0
    assert (p.j.x, p.j.y) == xy
    _sitio(p, l.id)
    assert s.inscribir(l)


def test_medianoche_no_reinicia_el_progreso_ni_duplica_los_cobros(robot):
    p, s, l = _base(robot)
    assert s.inscribir(l)
    p.pasar_horas(15)
    assert p.dia == 2 and p.reloj == 0 and s.estado(l)["restante"] == 540
    personal, dinero = _personal(p, l), p.j.dinero
    p.eventos.emitir("dia_nuevo", dia=p.dia)
    p.eventos.emitir("dia_nuevo", dia=p.dia)
    assert p.j.dinero == dinero and personal["ingresos"] == 90
    p.pasar_horas(9)
    assert s.estado(l)["atendido"] == 1


def test_marmota_no_repite_pagos_ni_beneficios_y_reinscribirse_no_los_reinicia(robot):
    p, s, l = _base(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "dia_marmota")
    assert s.inscribir(l)
    dinero = p.j.dinero
    p.pasar_horas(24)
    assert p.dia == 1 and s.estado(l)["atendido"] == 1
    assert s.salir(l) and s.inscribir(l)
    p.j.hambre = 90
    p.pasar_horas(48)
    assert s.estado(l)["atendido"] == 1 and p.j.hambre == 90
    assert p.j.dinero == dinero and _personal(p, l)["consumidos"] == 1


def test_reloj_detenido_no_avanza_cuidados_ni_consumos(robot, monkeypatch):
    p, s, l = _base(robot)
    assert s.inscribir(l)
    antes = copy.deepcopy((s.datos, p.j.dinero, _personal(p, l), p.dia, p.reloj))
    monkeypatch.setattr(p, "ritmo_reloj", lambda: 0)
    p._tiempo(20)
    assert not s.usar(l)
    assert (s.datos, p.j.dinero, _personal(p, l), p.dia, p.reloj) == antes


@pytest.mark.parametrize("modo", ["menor", "vehiculo", "red", "muerto", "otra_partida"])
def test_los_limites_rechazan_la_inscripcion_sin_cobrar(robot, modo):
    p, s, l = _base(robot)
    if modo == "menor":
        C.cuerpo(p)["edad_dias"] = 64.99 * C.ANIO
    elif modo == "vehiculo":
        p.j.veh = Vehiculo(next(iter(p.modelos.values())), l.x, l.y)
    elif modo == "red":
        p.en_servidor = True
    elif modo == "muerto":
        C.cuerpo(p)["muerto"] = True
    else:
        p.app.partida = object()
    dinero = p.j.dinero
    assert not s.inscribir(l) and not M.opciones_lugar(p, l)
    assert p.j.dinero == dinero and not s.datos


def test_callback_de_otro_protagonista_no_inscribe_al_sucesor(robot):
    p, s, l = _base(robot)
    accion = M.opciones_lugar(p, l)[0].accion
    anterior = p.j
    nuevo = Jugador()
    p.j = nuevo
    C.cuerpo(p)["edad_dias"] = 70 * C.ANIO
    pila = list(p.app.pila)
    accion()
    assert p.app.pila == pila and not nuevo.cuidados_mayores.datos
    assert not anterior.cuidados_mayores.datos


def test_la_muerte_natural_detiene_la_atencion_y_no_mejora_al_fallecido(robot):
    p, s, l = _base(robot)
    assert s.inscribir(l)
    p.cfg["vida_realista"] = True
    C._terminal(C.cuerpo(p), "vejez")
    cuerpo = C.cuerpo(p)
    assert not s.usar(l)
    assert cuerpo["muerto"] and p.j.ciclo_vida["muerte_pendiente"]
    assert _personal(p, l)["consumidos"] == 0
    assert not s.datos["sesion"]["activa"]
    assert p.dia == 1 and p.reloj == 540 + C.AGONIA_MINUTOS


def test_la_comida_gratuita_y_las_actividades_usan_el_reloj_y_limite_diario(robot):
    p, s, _ = _base(robot)
    comedor = _sitio(p, "comedor_social")
    dinero = p.j.dinero
    assert s.actividad(comedor, "comida_mayores")
    assert p.reloj == 570 and p.j.hambre == 25 and p.j.sed == 40
    assert p.j.dinero == dinero
    assert not s.actividad(comedor, "comida_mayores") and p.reloj == 570
    centro = _sitio(p, "centro_civico")
    animo = p.j.animo
    assert s.actividad(centro, "tertulia_mayores")
    assert p.reloj == 630 and p.j.animo == animo + 8
    parque = _sitio(p, "parque")
    assert s.actividad(parque, "parque_mayores") and p.reloj == 660
    assert not s.actividad(parque, "comida_mayores")


def test_los_juegos_de_mayores_abren_la_preparacion_nativa(robot):
    p, s, _ = _base(robot)
    l = _sitio(p, "centro_civico")
    p.cfg["mesa_ajedrez"] = True
    m = M.menu(p, l)
    actividad = next(a for a in s.actividades(l) if a.get("juego") == "ajedrez")
    opcion = next(o for o in m.opciones if o.texto == actividad["nombre"])
    opcion.accion()
    assert isinstance(p.app.pila[-1], Menu) and p.app.pila[-1] is not m
    assert ocio_mesa.juego_def(p, "ajedrez")
    assert not s.actividad(l, actividad["id"])


def test_editor_conserva_el_catalogo_y_no_duplica_la_seccion(monkeypatch):
    esquemas, secciones = dict(modelo.ESQUEMAS), list(modelo.SECCIONES)
    aplicar(esquemas, secciones)
    aplicar(esquemas, secciones)
    assert sum(k == "actividades_mayores" for k, _, _ in secciones) == 1
    monkeypatch.setattr(modelo, "ESQUEMAS", esquemas)
    monkeypatch.setattr(modelo, "SECCIONES", secciones)
    datos = json.loads(Path("data/datos/cuidados_mayores.json").read_text(encoding="utf-8"))
    mod = modelo.Mod.desde_crudo(datos)
    errores, _ = modelo.comprobar(mod, modelo.Catalogo())
    assert errores == []
    assert mod.crudo()["actividades_mayores"] == datos["actividades_mayores"]


def test_un_nuevo_cuerpo_no_hereda_los_recibos_diarios_del_anterior(robot):
    p, s, l = _base(robot)
    accion = M.opciones_lugar(p, l)[0].accion
    assert s.inscribir(l)
    dinero = p.j.dinero
    p.j.ciclo_vida["jugador"] = C.nuevo_cuerpo(p, edad=70)
    p.eventos.emitir("jugador", dt=0)
    pila = list(p.app.pila)
    accion()
    assert p.app.pila == pila and not s.datos["sesion"]["activa"]
    assert s.inscribir(l)
    assert p.j.dinero == dinero - 45
    assert s.datos["titular"] == C.cuerpo(p)["id"]
    assert s.estado(l)["atendido"] == 0


def test_solicitar_cuidados_con_reloj_detenido_no_reintenta_un_pago_pendiente(robot, monkeypatch):
    p, s, l = _base(robot)
    assert s.inscribir(l)
    p.j.dinero = p.j.banco = 0
    p.pasar_horas(15)
    assert s.estado(l)["pendiente_pago"]
    p.j.dinero = 100
    monkeypatch.setattr(p, "ritmo_reloj", lambda: 0)
    assert not s.usar(l)
    assert p.j.dinero == 100 and s.estado(l)["pendiente_pago"]


@pytest.mark.parametrize("cubierto", [False, True])
@pytest.mark.parametrize("accion_tipo", ["inscribir", "usar", "mesa"])
def test_acciones_capturadas_de_menu_cerrado_o_cubierto_no_hacen_nada(robot, cubierto, accion_tipo):
    p, s, l = _base(robot)
    if accion_tipo == "usar":
        assert s.inscribir(l)
    elif accion_tipo == "mesa":
        l = _sitio(p, "centro_civico")
        p.cfg["mesa_ajedrez"] = True
    m = M.menu(p, l)
    assert isinstance(m, Menu) and p.app.pila[-1] is m
    if accion_tipo == "mesa":
        a = next(a for a in s.actividades(l) if a.get("juego") == "ajedrez")
        accion = next(o.accion for o in m.opciones if o.texto == a["nombre"])
    else:
        accion = m.opciones[1 if accion_tipo == "usar" else 0].accion
    if cubierto:
        p.app.abrir(Menu(p.app, "Otro menú", [Opcion("Permanecer aquí")]))
    else:
        p.app.cerrar(m)
    datos, dinero, dia, reloj = copy.deepcopy(s.datos), p.j.dinero, p.dia, p.reloj
    pila = list(p.app.pila)
    accion()
    assert (s.datos, p.j.dinero, p.dia, p.reloj) == (datos, dinero, dia, reloj)
    assert p.app.pila == pila


@pytest.mark.parametrize("cubierto", [False, True])
def test_entrada_capturada_respeta_el_menu_de_lugar_que_la_creo(robot, cubierto):
    p, s, l = _base(robot)
    padre = Menu(p.app, l.nombre, [Opcion("Descripción")])
    p.app.abrir(padre)
    accion = M.opciones_lugar(p, l, padre)[0].accion
    if cubierto:
        p.app.abrir(Menu(p.app, "Otro menú", [Opcion("Permanecer aquí")]))
    else:
        p.app.cerrar(padre)
    pila = list(p.app.pila)
    accion()
    assert p.app.pila == pila and not s.datos


def test_entrada_en_menu_actual_abre_el_menu_y_su_constructor_sigue_funcionando(robot):
    p, s, l = _base(robot)
    padre = Menu(p.app, l.nombre, [Opcion("Descripción")])
    p.app.abrir(padre)
    M.opciones_lugar(p, l, padre)[0].accion()
    m = p.app.pila[-1]
    assert isinstance(m, Menu) and m is not padre
    m.opciones[0].accion()
    assert s.estado(l) is not None and p.j.dinero == 9955
