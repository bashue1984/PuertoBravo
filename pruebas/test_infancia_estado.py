"""Nacimiento, calendario infantil y continuidad sin volver a simular el mismo tiempo."""
import copy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from juego import ciclo_vida as C, encuentros as E, infancia as I
from juego.estado_infancia import EstadoInfancia
from juego.eventos import Eventos


def _base(monkeypatch, *, inmortal=False, velocidad=1):
    activos = {"inmortal"} if inmortal else set()
    casa = SimpleNamespace(id="casa_abuela", mapa="ciudad", x=40., y=60.)
    bar = SimpleNamespace(id="bar_gaviota", mapa="ciudad", x=80., y=90.)
    lugares = {casa.id: casa, bar.id: bar}
    j = SimpleNamespace(
        infancia=EstadoInfancia(), ciclo_vida={}, x=0., y=0., salud=100.,
        hab=dict(conduccion=0., punteria=0., resistencia=0., pesca=0.),
        objetos={"botiquin": 1}, hambre=50., sed=50., sueno=50.,
    )
    app = SimpleNamespace(partida=None, pila=[], teclas=set(), enlace=None)
    p = SimpleNamespace(
        j=j, app=app, lugares=lugares, mundo=SimpleNamespace(id="ciudad", lugares=lugares), objetos=[],
        datos={"infancia_actividades": [
            dict(id="aprender", edad_min=0, edad_max=18, minutos=60, grupo="aprender",
                 habilidad="resistencia", experiencia=20, texto="Aprendes.", texto_en="You learn."),
            dict(id="comer", edad_min=0, edad_max=18, minutos=20, cuidado="alimentacion"),
        ]},
        cfg={"vida_realista": False, "velocidad_edad": velocidad,
             "brotes_ficticios": False, "brotes_delictivos": False},
        dia=1, reloj=9 * 60., en_servidor=False, intro_pendiente=True, transicion=False,
        online_activo=lambda: False, es_anfitrion=lambda: False,
        truco=lambda nombre: nombre in activos, son=lambda *a, **kw: None,
        decir=lambda *a, **kw: None,
    )
    app.partida, app.pila = p, [p]
    llamadas = {"familia_iniciar": 0, "familia_actualizar": 0, "familia_terminar": 0, "familia_capturar": 0, "intro": 0}
    def anotar(clave):
        def llamada(*args, **kwargs):
            llamadas[clave] += 1
        return llamada
    def intro():
        llamadas["intro"] += 1
        assert p.intro_pendiente
        p.intro_pendiente = False
    p.al_entrar = intro
    def prohibido(*args, **kwargs):
        raise AssertionError("No debe avanzar los sucesos adultos ni cambiar de mapa en estos casos")
    p.pasar_horas = p.cambiar_mapa = prohibido
    monkeypatch.setattr(I.F, "iniciar", anotar("familia_iniciar"))
    monkeypatch.setattr(I.F, "actualizar", anotar("familia_actualizar"))
    monkeypatch.setattr(I.F, "terminar", anotar("familia_terminar"))
    monkeypatch.setattr(I.F, "capturar_botin", anotar("familia_capturar"))
    monkeypatch.setattr(C.random, "random", lambda: 1.0)
    s = I.Infancia(p)
    npc = C.nuevo_cuerpo(p, edad=30, ident="npc:prueba")
    npc["limite_dias"] = 200 * C.ANIO
    monkeypatch.setattr(C, "_registros", lambda partida: [
        (None, C.estado(partida)["jugador"], None), (None, npc, None),
    ])
    return p, s, activos, npc, llamadas


def test_constructor_no_lee_un_reloj_que_partida_aun_no_ha_creado():
    p = SimpleNamespace(datos={}, j=SimpleNamespace(infancia=EstadoInfancia()))
    s = I.Infancia(p)
    assert s.datos == {}
    assert not s.activa()


def test_nacimiento_cuida_el_estado_y_no_reinicia_una_infancia_guardada(monkeypatch):
    p, s, _, _, llamadas = _base(monkeypatch)
    assert s.iniciar()
    assert s.edad == 0
    assert s.datos["fase"] == "infancia" and s.datos["hogar"] == "casa_abuela"
    assert (p.j.x, p.j.y) == (40., 60.)
    assert not p.intro_pendiente
    assert llamadas["familia_iniciar"] == 1
    s.datos["tareas"] = 7
    assert not s.iniciar()
    assert s.datos["tareas"] == 7 and llamadas["familia_iniciar"] == 1


def test_guardado_antiguo_sigue_adulto_y_el_estado_no_comparte_diccionarios(monkeypatch):
    p, s, _, _, _ = _base(monkeypatch)
    p.j.infancia.de_dict({"dinero": 40})
    assert not s.activa() and not s.bloquear()
    assert p.j.ciclo_vida == {}
    s.iniciar()
    s.datos["amistad"] = 12
    guardado = p.j.infancia.a_dict()
    otro = EstadoInfancia()
    otro.de_dict(guardado)
    assert otro.datos == s.datos
    otro.datos["amistad"] = 30
    assert s.datos["amistad"] == 12
    otro.de_dict({"infancia_datos": []})
    assert otro.datos == {}


@pytest.mark.parametrize("velocidad", [.1, 1, 12])
def test_calendario_infantil_envejece_jugador_y_npc_con_realismo_apagado(monkeypatch, velocidad):
    p, s, _, npc, _ = _base(monkeypatch, velocidad=velocidad)
    s.iniciar()
    p.reloj = 0
    assert s.avanzar(1440)
    assert p.dia == 2 and p.reloj == 0
    assert C.cuerpo(p)["edad_dias"] == pytest.approx(velocidad)
    assert npc["edad_dias"] == pytest.approx(30 * C.ANIO + velocidad)
    assert C.estado(p)["dia"] == p.dia
    assert C.cuerpo(p)["marca"] == npc["marca"] == C.estado(p)["tiempo_edad"]


def test_salto_grande_llega_a_dieciocho_sin_congelar_la_edad_npc(monkeypatch):
    p, s, _, npc, _ = _base(monkeypatch, velocidad=3650)
    s.iniciar()
    p.reloj = 0
    assert s.avanzar(2 * 1440)
    assert s.edad == 18 and s.datos["fase"] == "transicion"
    assert npc["edad_dias"] == 50 * C.ANIO
    assert not s.avanzar(1440)


def test_marmota_repite_las_horas_y_no_avanza_el_calendario(monkeypatch):
    p, s, activos, npc, _ = _base(monkeypatch)
    s.iniciar()
    activos.add("dia_marmota")
    p.reloj = 23 * 60 + 30
    assert s.avanzar(90)
    assert p.dia == 1 and p.reloj == 60
    assert s.edad == 0 and npc["edad_dias"] == 30 * C.ANIO
    assert not s.avanzar_anio()


def test_el_siguiente_aniversario_cuida_y_asiste_sin_regalar_experiencia(monkeypatch):
    p, s, _, _, _ = _base(monkeypatch)
    s.iniciar()
    C.cuerpo(p)["edad_dias"] = 6 * C.ANIO
    antes = copy.deepcopy(p.j.hab)
    assert s.avanzar_anio()
    assert s.edad == 7
    assert s.datos["dias_cuidados"] == 365
    assert 250 <= s.datos["asistencias"] <= 263
    assert p.j.hab == antes
    assert p.j.hambre == p.j.sed == p.j.sueno == 0


def test_evento_nativo_no_aplica_dos_veces_la_misma_edad(monkeypatch):
    p, s, _, npc, _ = _base(monkeypatch)
    s.iniciar()
    eventos = Eventos()
    s.conectar(eventos)
    p.dia += 1
    C.dia(p)
    eventos.emitir("dia_nuevo", dia=p.dia)
    assert C.cuerpo(p)["edad_dias"] == 1
    assert npc["edad_dias"] == 30 * C.ANIO + 1


def test_actividad_entrega_experiencia_una_vez_y_respeta_el_tope(monkeypatch):
    p, s, _, _, _ = _base(monkeypatch)
    s.iniciar()
    p.j.hab["resistencia"] = 5990
    resultado = s.realizar("aprender")
    assert resultado["ok"] and p.j.hab["resistencia"] == 6000
    assert p.reloj == 10 * 60
    repetida = s.realizar("aprender")
    assert repetida["practica"] and not repetida["habilidades"]
    assert p.j.hab["resistencia"] == 6000
    assert s.realizar("comer")["ok"]
    assert p.j.hambre == p.j.sed == 0


def test_menus_y_callbacks_antiguos_no_modifican_otra_partida(monkeypatch):
    p, s, _, _, _ = _base(monkeypatch)
    s.iniciar()
    antes = copy.deepcopy((s.datos, p.j.hab, p.dia, p.reloj))
    p.app.partida = object()
    assert not s.bloquear() and not s.avanzar(1440) and not s.avanzar_anio()
    assert not s.realizar("aprender")["ok"]
    assert not s.terminar()
    assert (s.datos, p.j.hab, p.dia, p.reloj) == antes


def test_bloquear_no_abre_menus_duplicados(monkeypatch):
    p, s, _, _, _ = _base(monkeypatch)
    s.iniciar()
    menu = object()
    llamadas = []
    def abrir(sistema):
        llamadas.append(sistema)
        p.app.pila.append(menu)
    monkeypatch.setattr(I.menus_infancia, "abrir", abrir)
    assert s.bloquear() and s.bloquear()
    assert llamadas == [s] and p.app.pila == [p, menu]


@pytest.mark.parametrize("inmortal,edad", [(False, 21), (True, 18)])
def test_historia_adulta_empieza_una_vez_con_habilidades_y_posesiones(monkeypatch, inmortal, edad):
    from juego import prision_prologo as PP
    from pruebas.test_prision_prologo import reloj_aislado
    p, s, _, npc, _ = reloj_aislado(monkeypatch, inmortal=inmortal)
    p.j.hab["punteria"] = 120
    cosas = copy.deepcopy(p.j.objetos)
    while PP.paso_rapido(p):
        pass
    assert s.edad == edad and p.dia == 1096
    p.jus_preso = lambda: None
    assert PP.finalizar(s)
    assert s.datos["fase"] == "adulta" and s.datos["historia_iniciada"]
    assert p.j.hab["punteria"] == 120 and p.j.objetos == cosas
    assert npc["edad_dias"] == 33 * C.ANIO
    assert not PP.finalizar(s) and not s.terminar()
    assert p.dia == 1096

def test_historia_adulta_empieza_una_vez_con_habilidades_y_posesiones(monkeypatch, inmortal, edad):
    p, s, _, npc, llamadas = _base(monkeypatch, inmortal=inmortal)
    s.iniciar()
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
    s.datos["fase"] = "transicion"
    p.j.hab["punteria"] = 120
    cosas = copy.deepcopy(p.j.objetos)
    p.app.pila.append(object())
    assert s.terminar()
    assert s.edad == edad and p.dia == 1 + 1095
    assert s.datos["fase"] == "adulta"
    assert llamadas["intro"] == llamadas["familia_terminar"] == 1
    assert p.app.pila == [p] and (p.j.x, p.j.y) == (55., 90.)
    assert p.j.hab["punteria"] == 120 and p.j.objetos == cosas
    assert npc["edad_dias"] == 33 * C.ANIO
    assert not s.terminar() and llamadas["intro"] == 1
    assert p.dia == 1096


def test_transicion_espera_a_que_el_calendario_deje_de_repetirse(monkeypatch):
    from juego import prision_prologo as PP
    from pruebas.test_prision_prologo import reloj_aislado
    p, s, activos, _, _ = reloj_aislado(monkeypatch)
    activos.add("dia_marmota")
    assert not PP.paso_rapido(p)
    assert p.dia == 1 and not s.datos["prision_rapida"]
    assert not s.datos.get("historia_iniciada")

def test_muerte_natural_conserva_el_menu_de_continuacion_ya_abierto(monkeypatch):
    p, s, _, _, llamadas = _base(monkeypatch)
    s.iniciar()
    C.cuerpo(p)["muerto"] = True
    menu = object()
    continuaciones = []
    p.app.pila.append(object())
    def continuar(partida):
        assert partida.app.pila == [p]
        p._herencia_iniciada = True
        p.app.pila.append(menu)
        continuaciones.append(partida)
        return True
    monkeypatch.setattr(C, "procesar_muerte", continuar)
    assert s.bloquear() and s.bloquear()
    assert continuaciones == [p] and p.app.pila == [p, menu]
    familia_antes = llamadas["familia_actualizar"]
    assert not s.avanzar(1440)
    assert llamadas["familia_actualizar"] == familia_antes


def test_cambiar_de_protagonista_usa_el_estado_del_jugador_actual(monkeypatch):
    p, s, _, _, _ = _base(monkeypatch)
    s.iniciar()
    anterior = p.j
    p.j = SimpleNamespace(infancia=EstadoInfancia())
    assert not s.activa() and s.datos == {}
    p.j = anterior
    assert s.activa() and s.edad == 0


def test_avance_programado_procesa_un_dia_y_se_puede_pausar(monkeypatch):
    p, s, _, _, _ = _base(monkeypatch)
    s.iniciar()
    assert s.programar_anio() and s.avanzando
    assert p.dia == 1 and p.reloj == 540
    assert s.paso_avance()
    assert p.dia == 2 and p.reloj == 540
    assert s.datos["avance"]["restante"] == 364 * 1440
    assert s.cancelar_avance()
    antes = copy.deepcopy((s.datos, p.dia, p.reloj, p.j.ciclo_vida))
    assert not s.paso_avance()
    assert (s.datos, p.dia, p.reloj, p.j.ciclo_vida) == antes
    s.datos["avance"]["pausado"] = False
    assert s.paso_avance() and p.dia == 3


def test_actividades_antiguas_no_dan_premios_durante_un_avance(monkeypatch):
    p, s, _, _, _ = _base(monkeypatch)
    s.iniciar()
    assert s.programar_anio()
    antes = copy.deepcopy((s.datos, p.dia, p.reloj, p.j.hab))
    assert not s.realizar("aprender")["ok"]
    assert not s.avanzar(1440)
    assert not s.programar_anio()
    assert (s.datos, p.dia, p.reloj, p.j.hab) == antes
    assert s.cancelar_avance()
    assert not s.realizar("aprender")["ok"]


def test_marmota_pausa_un_avance_ya_programado(monkeypatch):
    p, s, activos, _, _ = _base(monkeypatch)
    s.iniciar()
    assert s.programar_anio()
    activos.add("dia_marmota")
    assert not s.paso_avance()
    assert s.datos["avance"]["pausado"] and p.dia == 1
    activos.remove("dia_marmota")
    s.datos["avance"]["pausado"] = False
    assert s.paso_avance() and p.dia == 2


def test_reintentar_una_condena_parcial_no_repite_el_tiempo_transcurrido(monkeypatch):
    from juego import prision_prologo as PP
    from pruebas.test_prision_prologo import reloj_aislado
    p, s, _, npc, _ = reloj_aislado(monkeypatch)
    for _ in range(547):
        assert PP.paso_rapido(p)
    assert p.dia == 548
    llamada = I.F.actualizar
    intentos = []
    def interrumpir(sistema):
        if not intentos and p.dia == 549:
            intentos.append(True)
            raise RuntimeError("interrupción simulada después de avanzar el reloj")
        llamada(sistema)
    monkeypatch.setattr(I.F, "actualizar", interrumpir)
    with pytest.raises(RuntimeError, match="interrupción simulada"):
        PP.paso_rapido(p)
    assert p.dia == 549 and p.reloj == 0
    while PP.paso_rapido(p):
        pass
    assert p.dia == 1096 and p.reloj == 540
    assert s.edad == 21 and npc["edad_dias"] == 33 * C.ANIO

def test_guardar_cargar_la_condena_conserva_solo_lo_que_falta(monkeypatch):
    from juego import prision_prologo as PP
    from pruebas.test_prision_prologo import reloj_aislado
    p, s, _, npc, _ = reloj_aislado(monkeypatch)
    for _ in range(3):
        assert PP.paso_rapido(p)
    s.datos["prision_rapida"] = False
    guardado, vida, cuerpo_npc = copy.deepcopy(p.j.infancia.a_dict()), copy.deepcopy(p.j.ciclo_vida), copy.deepcopy(npc)
    dia, reloj = p.dia, p.reloj
    p2, s2, _, npc2, _ = reloj_aislado(monkeypatch)
    p2.j.infancia.de_dict(guardado)
    p2.j.ciclo_vida = vida
    npc2.clear()
    npc2.update(cuerpo_npc)
    p2.dia, p2.reloj = dia, reloj
    assert not PP.paso_rapido(p2)
    s2.datos["prision_rapida"] = True
    while PP.paso_rapido(p2):
        pass
    assert p2.dia == 1096 and p2.reloj == 540
    assert s2.edad == 21 and npc2["edad_dias"] == 33 * C.ANIO

def test_ultimo_paso_de_la_condena_no_repite_la_introduccion(monkeypatch):
    from juego import prision_prologo as PP
    from pruebas.test_prision_prologo import reloj_aislado
    p, s, _, npc, liberaciones = reloj_aislado(monkeypatch)
    while PP.paso_rapido(p):
        pass
    terminar_familia = I.F.terminar
    intentos = []
    def interrumpir(sistema):
        if not intentos:
            intentos.append(True)
            raise RuntimeError("interrupción antes de presentar la vida adulta")
        terminar_familia(sistema)
    monkeypatch.setattr(I.F, "terminar", interrumpir)
    p.jus_preso = lambda: None
    with pytest.raises(RuntimeError, match="interrupción antes de presentar"):
        PP.finalizar(s)
    assert p.dia == 1096 and npc["edad_dias"] == 33 * C.ANIO
    assert PP.finalizar(s) and not PP.finalizar(s)
    assert len(liberaciones) == 1 and not s.terminar()

def test_los_familiares_se_restauran_antes_del_siguiente_paso_de_vida(monkeypatch):
    p, s, _, _, _ = _base(monkeypatch)
    s.iniciar()
    orden = []
    paso = C.paso
    def actualizar(sistema):
        orden.append("familia")
    def vivir(partida, minutos):
        assert orden and orden[-1] == "familia"
        orden.append("vida")
        return paso(partida, minutos)
    monkeypatch.setattr(I.F, "actualizar", actualizar)
    monkeypatch.setattr(C, "paso", vivir)
    assert s.avanzar(60)
    assert orden == ["familia", "vida", "familia"]


def test_medianoche_exacta_y_agonia_agotada_no_detienen_el_avance(monkeypatch):
    p, s, _, npc, _ = _base(monkeypatch)
    s.iniciar()
    p.reloj = 1440
    npc["agonia"] = {"causa": "vejez", "restante": 0, "sonido": -1}
    assert s.avanzar(60)
    assert p.dia == 2 and p.reloj == 60
    assert npc["muerto"] and npc["causa_muerte"] == "vejez"
    assert not C.cuerpo(p)["muerto"]
    assert C.cuerpo(p)["edad_dias"] == 1


def test_captura_solo_el_botin_creado_por_el_paso_de_vida(monkeypatch):
    p, s, _, _, _ = _base(monkeypatch)
    s.iniciar()
    anterior, nuevo = object(), object()
    p.objetos.append(anterior)
    paso = C.paso
    orden = []
    def vivir(partida, minutos):
        orden.append("vida")
        paso(partida, minutos)
        partida.objetos.append(nuevo)
    def capturar(sistema, antes):
        orden.append("captura")
        assert antes == {anterior}
        assert sistema.p.objetos == [anterior, nuevo]
    monkeypatch.setattr(C, "paso", vivir)
    monkeypatch.setattr(I.F, "capturar_botin", capturar)
    assert s.avanzar(60)
    assert orden == ["vida", "captura"]


def test_la_muerte_natural_interrumpe_la_actividad_sin_premios_ni_cuidados(monkeypatch):
    p, s, _, _, _ = _base(monkeypatch)
    s.iniciar()
    s.reglas = I.Reglas([dict(id="aprender", edad_min=0, edad_max=18, minutos=60,
                             grupo="aprender", habilidad="resistencia", experiencia=20,
                             premios=3, cuidado="alimentacion")])
    antes = copy.deepcopy(s.datos)
    C.cuerpo(p)["agonia"] = {"causa": "vejez", "restante": 2, "sonido": -1}
    resultado = s.realizar("aprender")
    assert not resultado["ok"] and resultado["motivo"] == "interrumpida"
    assert resultado["minutos"] == 2 and p.reloj == 542
    assert resultado["habilidades"] == {} and resultado["premios"] == 0
    assert C.cuerpo(p)["muerto"] and C.estado(p)["muerte_pendiente"]
    assert s.datos == antes and p.j.hab["resistencia"] == 0
    assert p.j.hambre == p.j.sed == 50


def test_la_actividad_no_confirma_recompensas_si_falla_un_callback_del_reloj(monkeypatch):
    p, s, _, _, _ = _base(monkeypatch)
    s.iniciar()
    antes = copy.deepcopy(s.datos)
    llamadas = []
    def actualizar(sistema):
        llamadas.append(True)
        if len(llamadas) == 2:
            raise RuntimeError("interrupción del ciclo familiar")
    monkeypatch.setattr(I.F, "actualizar", actualizar)
    with pytest.raises(RuntimeError, match="interrupción del ciclo familiar"):
        s.realizar("aprender")
    assert p.reloj == 600
    assert s.datos == antes and p.j.hab["resistencia"] == 0


def test_la_actividad_completa_conserva_el_nuevo_tutor_y_la_transicion_adulta(monkeypatch):
    p, s, _, _, _ = _base(monkeypatch)
    s.iniciar()
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO - 1
    p.reloj = 1380
    def actualizar(sistema):
        sistema.datos["guardian"] = "Nueva tutora"
        sistema.datos["pertenencias"] = ["reloj"]
    monkeypatch.setattr(I.F, "actualizar", actualizar)
    resultado = s.realizar("aprender")
    assert resultado["ok"] and p.j.hab["resistencia"] == 20
    assert s.datos["ultima_actividad"] == "aprender"
    assert s.datos["guardian"] == "Nueva tutora" and s.datos["pertenencias"] == ["reloj"]
    assert s.datos["fase"] == "transicion" and s.edad == 18
    assert p.dia == 2 and p.reloj == 0


def test_la_actividad_no_premia_si_la_infancia_termina_antes_de_completarla(monkeypatch):
    p, s, _, _, _ = _base(monkeypatch)
    s.iniciar()
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO - 1
    p.reloj = 1430
    resultado = s.realizar("aprender")
    assert not resultado["ok"] and resultado["motivo"] == "interrumpida"
    assert resultado["minutos"] == 10
    assert s.datos["fase"] == "transicion" and s.edad == 18
    assert p.j.hab["resistencia"] == 0 and "ultima_actividad" not in s.datos


def test_la_actividad_no_avanza_ni_premia_a_un_protagonista_reemplazado(monkeypatch):
    p, s, _, _, _ = _base(monkeypatch)
    s.iniciar()
    anterior = p.j
    datos_anteriores = copy.deepcopy(s.datos)
    nuevo = copy.deepcopy(anterior)
    def actualizar(sistema):
        p.j = nuevo
    monkeypatch.setattr(I.F, "actualizar", actualizar)
    resultado = s.realizar("aprender")
    assert not resultado["ok"] and resultado["motivo"] == "interrumpida"
    assert resultado["minutos"] == 0 and p.reloj == 540
    assert anterior.infancia.datos == nuevo.infancia.datos == datos_anteriores
    assert anterior.hab["resistencia"] == nuevo.hab["resistencia"] == 0


def test_la_actividad_no_premia_si_la_partida_se_cierra_durante_el_reloj(monkeypatch):
    p, s, _, _, _ = _base(monkeypatch)
    s.iniciar()
    antes = copy.deepcopy(s.datos)
    llamadas = []
    def actualizar(sistema):
        llamadas.append(True)
        if len(llamadas) == 2:
            p.app.partida = object()
    monkeypatch.setattr(I.F, "actualizar", actualizar)
    resultado = s.realizar("aprender")
    assert not resultado["ok"] and resultado["motivo"] == "interrumpida"
    assert resultado["minutos"] == 60 and p.reloj == 600
    assert s.datos == antes and p.j.hab["resistencia"] == 0


@pytest.mark.parametrize("solicitados,transcurridos,muerto", [(59, 59, False), (60, 60, True), (120, 60, True)])
def test_el_envejecimiento_instantaneo_completa_solo_la_agonia_solicitada(
        monkeypatch, solicitados, transcurridos, muerto):
    p, s, activos, npc, _ = _base(monkeypatch)
    s.iniciar()
    activos.add("envejecimiento_instantaneo")
    assert s.avanzar(solicitados)
    assert p.reloj == 540 + transcurridos
    assert bool(C.cuerpo(p)["muerto"]) is muerto
    assert bool(npc["muerto"]) is muerto
    assert C.cuerpo(p)["agonia"]["rapida"]
    assert C.cuerpo(p)["agonia"]["restante"] == 60 - transcurridos
    if muerto:
        assert C.cuerpo(p)["causa_muerte"] == "vejez"
        assert C.estado(p)["muerte_pendiente"]
    assert s.datos["fase"] == "transicion"


def test_apagar_el_envejecimiento_instantaneo_no_fuerza_la_agonia_al_cruzar_de_etapa(monkeypatch):
    p, s, activos, _, _ = _base(monkeypatch)
    s.iniciar()
    activos.add("envejecimiento_instantaneo")
    def actualizar(sistema):
        if C.cuerpo(p).get("agonia", {}).get("rapida"):
            activos.discard("envejecimiento_instantaneo")
    monkeypatch.setattr(I.F, "actualizar", actualizar)
    assert s.avanzar(60)
    assert p.reloj == 595 and not C.cuerpo(p)["muerto"]
    assert C.cuerpo(p)["agonia"]["restante"] == C.AGONIA_MINUTOS
    assert s.datos["fase"] == "transicion"


def test_el_envejecimiento_instantaneo_no_mata_ni_crece_al_nino_inmortal(monkeypatch):
    p, s, activos, npc, _ = _base(monkeypatch, inmortal=True)
    s.iniciar()
    activos.add("envejecimiento_instantaneo")
    assert s.avanzar(60)
    assert p.reloj == 600 and s.edad == 0
    assert not C.cuerpo(p)["muerto"] and "agonia" not in C.cuerpo(p)
    assert s.datos["fase"] == "infancia" and npc["muerto"]


def test_una_hora_ordinaria_se_detiene_al_llegar_a_la_mayoria_de_edad(monkeypatch):
    p, s, _, npc, _ = _base(monkeypatch)
    s.iniciar()
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO - 1
    p.reloj = 1430
    assert s.avanzar(60)
    assert p.dia == 2 and p.reloj == 0
    assert s.edad == 18 and s.datos["fase"] == "transicion"
    assert npc["edad_dias"] == 30 * C.ANIO + 1
    assert not C.cuerpo(p)["muerto"]


@pytest.mark.parametrize("velocidad,edad_final", [(.1, 18.3), (1, 21), (12, 54)])
def test_la_condena_respeta_la_velocidad_de_edad_del_calendario(monkeypatch, velocidad, edad_final):
    from juego import prision_prologo as PP
    from pruebas.test_prision_prologo import reloj_aislado
    p, s, _, npc, _ = reloj_aislado(monkeypatch, velocidad=velocidad)
    while PP.paso_rapido(p):
        pass
    assert p.dia == 1096 and p.reloj == 540
    assert s.edad == pytest.approx(edad_final)
    assert npc["edad_dias"] / C.ANIO == pytest.approx(30 + 3 * velocidad)
    assert C.cuerpo(p)["marca"] == C.estado(p)["tiempo_edad"]

def test_la_condena_respeta_la_velocidad_de_edad_del_calendario(monkeypatch, velocidad, edad_final):
    p, s, _, npc, llamadas = _base(monkeypatch, velocidad=velocidad)
    s.iniciar()
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
    s.datos["fase"] = "transicion"
    assert s.terminar()
    assert p.dia == 1096 and p.reloj == 540
    assert s.edad == pytest.approx(edad_final)
    assert npc["edad_dias"] / C.ANIO == pytest.approx(30 + 3 * velocidad)
    assert s.datos["fase"] == "adulta" and llamadas["intro"] == 1
    assert C.cuerpo(p)["marca"] == C.estado(p)["tiempo_edad"]


@pytest.mark.parametrize("inmortalidades,edades", [
    ((True, False, True), (18, 30, 30)), ((False, True, False), (30, 30, 42))])
def test_cambiar_la_inmortalidad_durante_la_condena_no_recalcula_ni_rejuvenece(monkeypatch, inmortalidades, edades):
    from juego import prision_prologo as PP
    from pruebas.test_prision_prologo import reloj_aislado
    p, s, activos, npc, _ = reloj_aislado(monkeypatch, velocidad=12)
    for inmortal, edad in zip(inmortalidades, edades):
        if inmortal:
            activos.add("inmortal")
        else:
            activos.discard("inmortal")
        for _ in range(365):
            assert PP.paso_rapido(p)
        assert s.edad == pytest.approx(edad)
    while PP.paso_rapido(p):
        pass
    assert p.dia == 1096 and npc["edad_dias"] == 66 * C.ANIO
    assert C.cuerpo(p)["marca"] == C.estado(p)["tiempo_edad"]

def test_cambiar_la_inmortalidad_durante_la_condena_no_recalcula_ni_rejuvenece(
        monkeypatch, inmortalidades, edades):
    p, s, activos, npc, llamadas = _base(monkeypatch, velocidad=12)
    s.iniciar()
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
    s.datos["fase"] = "transicion"
    assert s.programar_condena()
    for inmortal, edad in zip(inmortalidades, edades):
        if inmortal:
            activos.add("inmortal")
        else:
            activos.discard("inmortal")
        for _ in range(365):
            assert s.paso_avance()
        assert s.edad == pytest.approx(edad)
    assert p.dia == 1096 and s.datos["fase"] == "adulta"
    assert npc["edad_dias"] == 66 * C.ANIO
    assert llamadas["intro"] == 1
    assert C.cuerpo(p)["marca"] == C.estado(p)["tiempo_edad"]


def test_cambiar_la_velocidad_durante_la_condena_aplica_solo_al_tiempo_futuro(monkeypatch):
    from juego import prision_prologo as PP
    from pruebas.test_prision_prologo import reloj_aislado
    p, s, _, npc, _ = reloj_aislado(monkeypatch)
    for velocidad, edad in ((1, 19), (12, 31), (.1, 31.1)):
        p.cfg["velocidad_edad"] = velocidad
        for _ in range(365):
            assert PP.paso_rapido(p)
        assert s.edad == pytest.approx(edad)
    while PP.paso_rapido(p):
        pass
    assert p.dia == 1096 and npc["edad_dias"] / C.ANIO == pytest.approx(43.1)

def test_la_vejez_durante_la_condena_detiene_el_reloj_sin_abrir_la_historia(monkeypatch):
    from juego import prision_prologo as PP
    from pruebas.test_prision_prologo import reloj_aislado
    p, s, _, _, liberaciones = reloj_aislado(monkeypatch, velocidad=12)
    cuerpo = C.cuerpo(p)
    cuerpo["limite_dias"] = 18 * C.ANIO + 12
    continuaciones = []
    monkeypatch.setattr(C, "procesar_muerte", lambda p: continuaciones.append(p))
    assert PP.paso_rapido(p)  # medianoche: empieza la agonía, sin tiempo extra
    assert not PP.paso_rapido(p)
    assert cuerpo["muerto"] and cuerpo["causa_muerte"] == "vejez"
    assert C.estado(p)["muerte_pendiente"]
    assert p.dia == 2 and p.reloj == C.AGONIA_MINUTOS
    assert not s.datos["prision_rapida"] and not s.datos.get("historia_iniciada")
    assert continuaciones == [p] and not liberaciones
    assert not PP.paso_rapido(p) and p.reloj == C.AGONIA_MINUTOS

def _salidas_ciudad(monkeypatch, edad=12):
    p, s, activos, npc, llamadas = _base(monkeypatch)
    s.iniciar()
    C.cuerpo(p)["edad_dias"] = edad * C.ANIO
    p.cfg["horarios"] = "todo"
    p.mision = p.trabajo = None
    p.j.propiedades = set()
    p.lugar_abierto = lambda lugar: True
    from juego.mundo import Lugar
    mundo = SimpleNamespace(id="puerto_bravo")
    centro = Lugar(dict(id="centro_civico", tipo="academia", nombre="Centro cívico", xy=[0, 0]), mundo)
    parque = Lugar(dict(id="parque", tipo="monumento", nombre="Alameda", xy=[0, 0]), mundo)
    p.lugares.update(centro_civico=centro, parque=parque)
    ruta = Path(__file__).resolve().parents[1] / "data/datos/infancia.json"
    p.datos["infancia_actividades"] = json.loads(ruta.read_text(encoding="utf-8"))["infancia_actividades"]
    s.reglas = I.Reglas(p.datos["infancia_actividades"])
    p.reloj = E.horario_local(p, centro)[0] * 60
    return p, s, activos, npc, llamadas


@pytest.mark.parametrize("caso", ["cerrado", "fin_semana", "no_cabe", "fraccion", "ausente", "historia"])
def test_la_salida_juvenil_rechaza_locales_no_disponibles_sin_gastar_tiempo(monkeypatch, caso):
    p, s, _, _, _ = _salidas_ciudad(monkeypatch)
    abre, cierra, _ = E.horario_local(p, p.lugares["centro_civico"])
    esperado = "lugar_cerrado"
    if caso == "cerrado":
        p.reloj = abre * 60 - 1
    elif caso == "fin_semana":
        p.dia = 6
    elif caso in ("no_cabe", "fraccion"):
        p.reloj = cierra * 60 - 59 if caso == "no_cabe" else cierra * 60 - 59.5
        esperado = "lugar_sin_tiempo"
    elif caso == "ausente":
        del p.lugares["centro_civico"]
        esperado = "lugar_no_disponible"
    else:
        p.lugar_abierto = lambda lugar: False
        esperado = "lugar_no_disponible"
    antes = copy.deepcopy(s.datos), copy.deepcopy(p.j.hab), p.reloj, p.dia
    r = s.realizar("club_juvenil")
    assert not r["ok"] and r["motivo"] == esperado
    assert (s.datos, p.j.hab, p.reloj, p.dia) == antes


def test_el_club_cabe_justo_hasta_el_cierre_y_usa_el_reloj_infantil(monkeypatch):
    p, s, _, npc, _ = _salidas_ciudad(monkeypatch)
    p.reloj = E.horario_local(p, p.lugares["centro_civico"])[1] * 60 - 60
    reloj, edad, edad_npc = p.reloj, s.edad, npc["edad_dias"]
    resultado = s.realizar("club_juvenil")
    assert resultado["ok"] and p.reloj == reloj + 60
    assert s.edad == edad and npc["edad_dias"] == edad_npc
    assert p.j.hab["punteria"] == 2 and s.datos["vales"] == 2


@pytest.mark.parametrize("modo", ["apagado", "gente", "propiedad", "mision", "trabajo"])
def test_las_excepciones_nativas_de_apertura_siguen_vigentes(monkeypatch, modo):
    p, s, _, _, _ = _salidas_ciudad(monkeypatch)
    p.dia, p.reloj = 6, 23 * 60
    if modo in ("apagado", "gente"):
        p.cfg["horarios"] = modo
    elif modo == "propiedad":
        p.j.propiedades.add("centro_civico")
    else:
        setattr(p, modo, {"id": "en_curso"})
    r = s.realizar("club_juvenil")
    assert r["ok"] and s.datos["vales"] == 2
    assert p.dia == 7 and p.reloj == 0


@pytest.mark.parametrize("marmota", [False, True])
def test_el_intervalo_sigue_el_dia_real_al_cruzar_medianoche(monkeypatch, marmota):
    p, s, activos, _, _ = _salidas_ciudad(monkeypatch)
    # Apertura continua en viernes; el sábado cierra. Se conserva el cálculo
    # nativo, fijando solo la variación configurable del horario de esta prueba.
    entero = E.AJ.entero
    monkeypatch.setattr(E.AJ, "entero", lambda clave: 0 if clave == "variacion_horas" else entero(clave))
    monkeypatch.setitem(E.HORARIOS, "academia", dict(tipo="academia", abre=0, cierra=24,
                                                  cierra_dias=["sábado", "domingo"]))
    p.dia, p.reloj = 5, 23 * 60 + 30
    if marmota:
        activos.add("dia_marmota")
    antes = copy.deepcopy(s.datos)
    r = s.realizar("club_juvenil")
    assert r["ok"] is marmota
    if marmota:
        assert (p.dia, p.reloj) == (5, 30)
        assert r["premios"] == 2
        p.reloj = 23 * 60 + 30
        assert s.realizar("club_juvenil")["premios"] == 0
    else:
        assert r["motivo"] == "lugar_sin_tiempo"
        assert (p.dia, p.reloj) == (5, 23 * 60 + 30) and s.datos == antes


def test_el_intervalo_no_salta_un_cierre_intermedio_entre_dos_horas_abiertas(monkeypatch):
    p, s, _, _, _ = _salidas_ciudad(monkeypatch)
    entero = E.AJ.entero
    monkeypatch.setattr(E.AJ, "entero", lambda clave: 0 if clave == "variacion_horas" else entero(clave))
    monkeypatch.setitem(E.HORARIOS, "academia", dict(tipo="academia", abre=9, cierra=10, cierra_dias=[]))
    catalogo = copy.deepcopy(p.datos["infancia_actividades"])
    next(a for a in catalogo if a["id"] == "club_juvenil")["minutos"] = 1440
    s.reglas = I.Reglas(catalogo)
    p.reloj = 9 * 60
    assert E.local_abierto(p, p.lugares["centro_civico"])[0]
    r = s.realizar("club_juvenil")
    assert r["motivo"] == "lugar_sin_tiempo" and p.reloj == 540


def test_el_club_no_confirma_premios_si_se_interrumpe_al_cumplir_dieciocho(monkeypatch):
    p, s, _, _, _ = _salidas_ciudad(monkeypatch)
    p.cfg["horarios"] = "apagado"
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO - 1
    p.reloj = 1430
    r = s.realizar("club_juvenil")
    assert r["motivo"] == "interrumpida" and r["minutos"] == 10
    assert s.datos["fase"] == "transicion" and s.edad == 18
    assert s.datos["vales"] == 0 and p.j.hab["punteria"] == 0


def test_los_premios_del_club_no_pisan_la_sucesion_del_tutor(monkeypatch):
    p, s, _, _, _ = _salidas_ciudad(monkeypatch)
    def relevo(sistema):
        sistema.datos.update(guardian="Sucesora", pertenencias=["recuerdo"])
    monkeypatch.setattr(I.F, "actualizar", relevo)
    assert s.realizar("club_juvenil")["ok"]
    assert s.datos["guardian"] == "Sucesora" and s.datos["pertenencias"] == ["recuerdo"]
    assert s.datos["vales"] == 2 and p.j.hab["punteria"] == 2


def test_el_club_pendiente_no_se_ejecuta_y_las_recompensas_se_guardan(monkeypatch):
    p, s, _, _, _ = _salidas_ciudad(monkeypatch)
    assert s.programar_anio()
    antes = copy.deepcopy(s.datos), p.reloj
    assert s.realizar("club_juvenil")["motivo"] == "fase"
    assert (s.datos, p.reloj) == antes
    s.datos.pop("avance")
    assert s.realizar("club_juvenil")["premios"] == 2
    nuevo = EstadoInfancia()
    nuevo.de_dict(s.j.infancia.a_dict())
    p.j.infancia = nuevo
    assert s.realizar("recreativos")["premios"] == 0
    assert s.datos["vales"] == 2 and p.j.hab["punteria"] == 2
