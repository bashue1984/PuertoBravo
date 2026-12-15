"""Familia real, cuidados pagados y límites de edad por identidad guardada."""
import copy
import json

import pygame
import pytest

from juego import ciclo_vida as C, familia_cuidados as F, necesidades_npc as N
from juego import combate_interiores as CI, menus_charla, menus_adultos, sistemas, encuentros
from juego.entidades import Persona
from juego.menus import Menu, EntradaTexto
from pruebas.test_182_trucos import _partida


def _base(robot):
    p = _partida(robot, trucos=False, vida_realista=False, horarios="apagado", atropellos_realistas=False)
    p.j.dinero = 10000
    return p


def _sitio(p, ident):
    l = p.lugares[ident]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    return l


def _actor(p, f):
    return next(q for q, r in p._familia_actores.items() if r is f)


def _recargar(robot, p):
    d = json.loads(json.dumps(p.a_dict()))
    robot.app.empezar_partida(d)
    return robot.p


def _pareja(p):
    ficha = next(f for f in p.dato_adulto("personas") if isinstance(f.get("edad"), (int, float)) and f["edad"] >= 18)
    p.j.pareja = ficha["id"]
    p.j.relaciones[ficha["id"]] = {"estado": "pareja", "afinidad": 90, "hoy": {}}
    return ficha, C.social(p, ficha["id"])


def test_familia_apagada_no_inicia_cuerpos_ni_cobra_por_fotogramas_o_guardar(robot):
    p = _base(robot)
    p.j.ciclo_vida = {}
    dinero = p.j.dinero
    F.entrando_mapa(p)
    F.avanzar(p, 10)
    F.dia(p)
    F.guardar(p)
    assert F.registros(p) == {} and p.j.ciclo_vida == {} and p.j.dinero == dinero
    assert p._familia_actores == {}
    C.estado(p)
    assert p.j.ciclo_vida["jugador"]["id"]


def test_nacimiento_decision_con_pareja_real_plazo_parentesco_y_una_sola_identidad(robot):
    p = _base(robot)
    hospital = _sitio(p, "hospital")
    ficha, pareja = _pareja(p)
    jugador = C.estado(p)["jugador"]["id"]
    assert F.esperar_nacimiento(p, hospital, "Sol")
    assert not F.esperar_nacimiento(p, hospital, "Otro")
    assert not F.registros(p)
    p = _recargar(robot, p)
    e = C.estado(p)
    e["tiempo_edad"] = 269.99
    F.dia(p)
    assert not F.registros(p)
    e["tiempo_edad"] = 270
    F.dia(p)
    hijo = next(iter(F.registros(p).values()))
    assert hijo["nombre"] == "Sol" and set(hijo["padres"]) == {jugador, pareja["id"]}
    assert C.edad(p, hijo) == 0 and hijo["origen"] == "nacimiento"
    q = _actor(p, hijo)
    assert q.ciclo_vida is hijo["cuerpo"] and N.dentro(p, q).id == hospital.id
    F.dia(p)
    F.entrando_mapa(p)
    assert len(F.registros(p)) == 1 and sum(r is hijo for r in p._familia_actores.values()) == 1
    assert "Sol" in F.texto_hijos(p, ficha["id"])


def test_no_se_acuerda_nacimiento_sin_consentimiento_adulto_o_con_pareja_fallecida(robot):
    p = _base(robot)
    l = _sitio(p, "hospital")
    ficha, pareja = _pareja(p)
    p.j.relaciones[ficha["id"]]["afinidad"] = 0
    assert not F.esperar_nacimiento(p, l, "Sol")
    p.j.relaciones[ficha["id"]]["afinidad"] = 90
    pareja["cuerpo"]["muerto"] = True
    assert not F.esperar_nacimiento(p, l, "Sol")
    assert p.persona_social(ficha["id"]) is None
    assert not F.registros(p)


def test_catalogo_adulto_antiguo_sin_edad_admite_valor_nativo_pero_menores_no(robot, monkeypatch):
    p = _base(robot)
    original = p.dato_adulto
    adultos = original("personas") + [{"id": "mod_adulto", "nombre": "Persona adulta del mod"},
                                     {"id": "mod_menor", "nombre": "Menor declarado", "edad": 17}]
    monkeypatch.setattr(p, "dato_adulto", lambda k: adultos if k == "personas" else original(k))
    assert F.social_vivo(p, "mod_adulto") and not F.social_vivo(p, "mod_menor")
    assert not F.social_vivo(p, "inexistente")
    C.estado(p)
    assert F.social_vivo(p, "mod_adulto") and C.edad(p, C.social(p, "mod_adulto")) == 30
    C.social(p, "mod_adulto")["cuerpo"]["muerto"] = True
    assert not F.social_vivo(p, "mod_adulto")


def test_adopcion_interfaz_y_confirmacion_capturada_no_duplica_personas(robot):
    p = _base(robot)
    l = _sitio(p, "hospital")
    opcion = next(o for o in F.opciones_lugar(p, l) if "tramitar una adopción" in o.texto)
    opcion.accion()
    entrada = p.app.pila[-1]
    assert isinstance(entrada, EntradaTexto)
    entrada.texto = "Luz"
    robot.tecla(pygame.K_RETURN)
    confirmacion = p.app.pila[-1]
    assert isinstance(confirmacion, Menu)
    accion = confirmacion.opciones[0].accion
    accion()
    accion()
    hijo = next(iter(F.registros(p).values()))
    assert len(F.registros(p)) == 1 and C.edad(p, hijo) == 5
    assert hijo["padres"] == [C.estado(p)["jugador"]["id"]] and hijo["origen"] == "adopcion"


def test_traslado_tiene_ruta_pago_tiempo_guardado_y_matricula_solo_al_llegar(robot):
    from juego import equipo_especial as E
    p = _base(robot)
    hospital = _sitio(p, "hospital")
    hijo = F.adoptar(p, hospital, "Luz")
    centro = _sitio(p, "centro_civico")
    antes = p.j.dinero
    assert not F.inscribir(p, hijo["id"], centro, "guarderia")
    assert F.traslado(p, hijo["id"], centro)
    precio = hijo["traslado"]["precio"]
    assert p.j.dinero == antes - precio and hijo["lugar"] == hospital.id
    ruta = copy.deepcopy(hijo["traslado"])
    F.avanzar(p, 0)
    assert hijo["traslado"] == ruta
    q = _actor(p, hijo)
    E.estado(q)["dormido"] = 15
    F.avanzar(p, 30)
    assert hijo["traslado"] == ruta
    E.paso(p, 15)
    assert not F.traslado(p, hijo["id"], centro)
    p = _recargar(robot, p)
    hijo = F.registros(p)[hijo["id"]]
    assert hijo["traslado"] == ruta
    F.avanzar(p, ruta["metros"] / 72 + 1)
    assert not hijo.get("traslado") and hijo["lugar"] == centro.id
    q = _actor(p, hijo)
    assert q.dist(centro.x, centro.y) < .01 and N.dentro(p, q).id == centro.id
    assert F.inscribir(p, hijo["id"], p.lugares[centro.id], "guarderia")


@pytest.mark.parametrize("edad,programa,lid", [(1, "guarderia", "centro_civico"), (10, "colegio", "biblioteca"), (70, "residencia", "hospital")])
def test_programas_reales_cobran_consumen_cuidados_con_calidad_y_edad(robot, edad, programa, lid):
    from juego import equipo_especial as E
    p = _base(robot)
    l = _sitio(p, lid)
    # Una familia que ya ha alcanzado esa edad: el caso del nacimiento y la
    # adopción prueban por separado las únicas vías públicas de creación.
    f = F._crear(p, "Familiar", edad, l, [C.estado(p)["jugador"]["id"]], "familia_guardada")
    q = _actor(p, f)
    q.hambre = q.sed = q.sueno = q.suciedad = 90
    antes = p.j.dinero
    assert F.inscribir(p, f["id"], l, programa)
    pr = F.PROGRAMAS[programa]
    personal = C.estado(p)["personal_cuidados"][l.id]
    cuidador = _actor(p, personal)
    assert N.dentro(p, cuidador) is l and cuidador.ciclo_vida is personal["cuerpo"]
    assert p.j.dinero == antes - pr["precio"] and personal["suministros"] == 1
    q = _actor(p, f)
    for registro in (personal, f):
        persona = _actor(p, registro)
        E.estado(persona)["aturdido"] = 8
        F.avanzar(p, 60)
        assert f["cuidado"]["restante"] == pr["horas"] * 60
        assert personal["suministros"] == 1 and personal["consumidos"] == 0
        F.guardar(p)
        F.cargar(p)  # el registro fuera del mapa tampoco atiende estando incapacitado
        F.avanzar(p, 60)
        assert f["cuidado"]["restante"] == pr["horas"] * 60
        F.entrando_mapa(p)
        cuidador, q = _actor(p, personal), _actor(p, f)
        E.paso(p, 8)
    F.avanzar(p, pr["horas"] * 60 - 1)
    assert q.hambre == 90 and f["cuidado"]["atendido"] == 0
    F.avanzar(p, 1)
    assert q.hambre == q.suciedad == 15 and personal["suministros"] == 0
    assert personal["consumidos"] == 1 and f["cuidado"]["atendido"] == 1
    assert f["educacion"] == (.75 if programa == "colegio" else 0)
    F.avanzar(p, 1000)
    assert personal["consumidos"] == 1
    p.j.dinero = p.j.banco = 0
    p.dia += 1
    F.dia(p)
    assert f["cuidado"]["pendiente_pago"] and personal["consumidos"] == 1
    assert F.recoger(p, f["id"], l)
    assert f["lugar"] == l.id and f["cuidado"] is None


def test_guarderia_no_admite_edad_escolar_y_personal_muerto_no_da_cuidados(robot):
    p = _base(robot)
    l = _sitio(p, "centro_civico")
    f = F._crear(p, "Escolar", 8, l, [], "familia_guardada")
    antes = p.j.dinero
    assert not F.inscribir(p, f["id"], l, "guarderia") and p.j.dinero == antes
    f["cuerpo"]["edad_dias"] = 5 * C.ANIO
    assert F.inscribir(p, f["id"], l, "guarderia")
    personal = C.estado(p)["personal_cuidados"][l.id]
    personal["cuerpo"]["muerto"] = personal["muerto"] = True
    pendiente = f["cuidado"]["restante"]
    F.avanzar(p, 1000)
    assert f["cuidado"]["restante"] == pendiente and personal["consumidos"] == 0


def test_dia_real_renueva_cuidados_con_envejecimiento_apagado_sin_cobrar_en_marmota(robot):
    from pruebas.test_182_trucos import _poner
    p = _base(robot)
    l = _sitio(p, "centro_civico")
    p.reloj = 0
    f = F._crear(p, "Luz", 5, l, [], "familia_guardada")
    assert F.inscribir(p, f["id"], l, "guarderia")
    personal = C.estado(p)["personal_cuidados"][l.id]
    dinero = p.j.dinero
    edad = C.edad(p, f)
    p.pasar_horas(8)
    assert f["cuidado"]["atendido"] == 1 and personal["consumidos"] == 1
    p.pasar_horas(16)
    assert p.j.dinero == dinero - 12 and personal["suministros"] == 1
    assert f["cuidado"]["pagado"] == p.dia and C.edad(p, f) == edad
    F.dia(p)
    assert p.j.dinero == dinero - 12
    p.cfg["permitir_trucos"] = True
    _poner(p, "dia_marmota")
    dia, dinero = p.dia, p.j.dinero
    p.pasar_horas(48)
    assert p.dia == dia and p.j.dinero == dinero


def test_nacimiento_en_medianoche_no_recibe_todo_el_salto_de_tiempo_anterior(robot):
    p = _base(robot)
    p.cfg["vida_realista"] = True
    p.cfg["velocidad_edad"] = 1
    p.reloj = 0
    l = _sitio(p, "hospital")
    _pareja(p)
    assert F.esperar_nacimiento(p, l, "Sol")
    e = C.estado(p)
    e["tiempo_edad"] = 269
    e["jugador"]["marca"] = 269
    for f in e["sociales"].values():
        f["cuerpo"]["marca"] = 269
    p.pasar_horas(36)
    hijo = next(iter(F.registros(p).values()))
    assert C.edad(p, hijo) == 0 and hijo["cuerpo"]["marca"] == 270
    assert hijo["cuerpo"]["muerto"] is False and e["nacimientos"][0]["hijo"] == hijo["id"]


def test_menor_real_no_recibe_ficha_adulta_dialogo_ia_ni_acciones_romanticas(robot, monkeypatch):
    p = _base(robot)
    l = _sitio(p, "hospital")
    f = F.adoptar(p, l, "Luz")
    q = _actor(p, f)
    assert CI.abrir(p, l)
    escena = p.app.pila[-1]
    def prohibido(*a, **k):
        raise AssertionError("No se consulta ni genera diálogo adulto para un menor")
    monkeypatch.setattr("juego.charla.ficha", prohibido)
    with escena.contexto():
        menus_charla.conversar(p, q)
        textos = [o.texto for o in p.app.pila[-1].opciones]
        assert any("Saludar" in t for t in textos)
        assert not any("Ligar" in t or "noche" in t or "libre" in t for t in textos)
        assert "cuidados" in p.responder_libre(q, "Hola")
        assert not p.puede_proponer(q) and not p.intercambiar_numero(q)
        assert "cuidados" in p.ligar(q)
    assert not getattr(q, "ficha", None)


def test_pareja_muerta_no_vuelve_por_menu_capturado_paseo_cita_o_encuentro(robot):
    p = _base(robot)
    ficha, pareja = _pareja(p)
    menus_adultos.vida_social(p, directo=ficha["id"])
    menu = p.app.pila[-1]
    assert isinstance(menu, Menu)
    accion = next(o.accion for o in menu.opciones if o.accion is not None and not o.texto.startswith("Volver"))
    relacion = copy.deepcopy(p.j.relaciones)
    pareja["muerto"] = pareja["cuerpo"]["muerto"] = True
    accion()
    assert p.j.relaciones == relacion
    assert not sistemas.empezar_paseo(p, ficha)
    assert not encuentros.cara_a_cara(p, ficha)
    assert not p.encuentro(ficha["nombre"], "pareja", "casa", pid=ficha["id"])
    assert p.persona_social(ficha["id"]) is None


def test_cuerpo_canonico_muerte_mapa_y_reutilizar_guardado_sin_resurreccion(robot):
    p = _base(robot)
    l = _sitio(p, "hospital")
    f = F.adoptar(p, l, "Luz")
    q = _actor(p, f)
    assert CI.abrir(p, l)
    escena = p.app.pila[-1]
    with escena.contexto():
        C.cuerpo(p, q)["ultima_decision"] = "rechaza"  # Este caso prueba el desenlace mortal.
        p.herir_por_otro(q, 1000, None)
    p.app.cerrar(escena)
    assert f["muerto"] and f["cuerpo"]["muerto"] and not f["causa_jugador"]
    p = _recargar(robot, p)
    assert F.registros(p)[f["id"]]["muerto"]
    assert all(r["id"] != f["id"] for r in p._familia_actores.values())
    antiguo = p.a_dict()
    antiguo["jugador"].pop("ciclo_vida")
    p.cargar_dict(antiguo)
    F.entrando_mapa(p)
    assert not F.registros(p) and not p._familia_actores


def test_heredero_seleccionado_no_se_duplica_como_persona_y_red_no_crea_familia(robot):
    p = _base(robot)
    l = _sitio(p, "hospital")
    f = F.adoptar(p, l, "Luz")
    F.cargar(p)
    f["jugador"] = True
    F.entrando_mapa(p)
    assert not p._familia_actores
    antes = copy.deepcopy(p.j.ciclo_vida)
    p.app.enlace = object()
    try:
        assert F.registros(p) == {} and F.opciones_lugar(p, l) == []
        assert F.adoptar(p, l, "Otra") is None
        F.avanzar(p, 1000)
        F.dia(p)
        assert p.j.ciclo_vida == antes
    finally:
        p.app.enlace = None


def test_necesidades_guarda_cuerpo_con_opcion_apagada_y_no_restaura_muertos(robot):
    p = _base(robot)
    q = Persona("civil", p.j.x, p.j.y, "Persona con vida guardada")
    q.ciclo_vida = C.nuevo_cuerpo(p, 70)
    q.plaga_criminal = True
    p.personas = [q]
    guardado = N.guardar(p)
    fila = guardado["mapas"][p.mundo.id][0]
    assert fila["cuerpo"]["ciclo_vida"] == q.ciclo_vida
    assert fila["cuerpo"]["plaga_criminal"] is True
    fila["cuerpo"]["ciclo_vida"]["muerto"] = True
    p.personas = []
    N.cargar(p, guardado)
    N.restaurar(p)
    assert not p.personas
    p.personas = [q]
    N.cargar(p, None)
    assert not getattr(q, "ciclo_vida", None) and not getattr(q, "plaga_criminal", False)


def _persona_cuidados(p, edad):
    q = Persona("civil", p.j.x + .5, p.j.y, "Persona que recibe cuidados")
    q.estado, q.edad = "quieto", edad
    q.ciclo_vida = C.nuevo_cuerpo(p, edad)
    p.personas.append(q)
    return q


@pytest.mark.parametrize("edad", [1, 8, 35, 75])
def test_cuidados_conversacion_de_todas_las_edades_tiempo_real_y_beneficio_diario(robot, edad):
    p = _base(robot)
    q = _persona_cuidados(p, edad)
    menus_charla.conversar(p, q)
    charla = p.app.pila[-1]
    cuidado = next(o for o in charla.opciones if o.texto == "Cuidados")
    assert cuidado.ayuda
    cuidado.accion()
    m = p.app.pila[-1]
    accion = next(o for o in m.opciones if o.texto.startswith("Jugar y compartir")).accion
    reloj = p.dia * 1440 + p.reloj
    accion()
    r = q.ciclo_vida["cuidados_personales"]
    assert p.dia * 1440 + p.reloj == pytest.approx(reloj + 20)
    assert r["bienestar"] == 58 and r["dias"]["jugar"] == p.dia
    accion()
    assert r["bienestar"] == 58 and p.dia * 1440 + p.reloj == pytest.approx(reloj + 20)
    if edad < 3:
        assert not any(o.texto.startswith("Ayudar a aprender") for o in m.opciones)
        assert not F.actividad(p, q, "aprender")
    else:
        next(o for o in m.opciones if o.texto.startswith("Ayudar a aprender")).accion()
        assert r["educacion"] == 2 and p.dia * 1440 + p.reloj == pytest.approx(reloj + 50)
    assert F.registros(p) == {} and "padres" not in q.ciclo_vida
    assert not hasattr(q, "_cuidados_compartidos")
    if edad < 18:
        assert not getattr(q, "ficha", None)


def test_compartir_comida_real_consume_una_unidad_y_no_alimenta_al_jugador(robot):
    p = _base(robot)
    q = _persona_cuidados(p, 72)
    q.hambre, q.sed = 80., 80.
    p.j.hambre, p.j.sed = 40., 40.
    lote = p._lote_de(p.producto("pan"), 2)
    p.j.encima = [lote]
    reloj, dinero, salud = p.reloj, p.j.dinero, p.j.salud
    assert F.alimentar(p, q, lote)
    assert lote["n"] == 1 and q.hambre == 65 and q.sed == 80
    assert p.reloj == pytest.approx(reloj + 10)
    assert (p.j.hambre, p.j.sed, p.j.dinero, p.j.salud) == (40., 40., dinero, salud)
    assert F.alimentar(p, q, lote)
    assert not p.j.encima and q.hambre == 50
    assert q.ciclo_vida["cuidados_personales"]["bienestar"] == 55
    assert not F.alimentar(p, q, lote)
    caducado = p._lote_de(p.producto("pan"))
    caducado["cad"] = p.dia - 1
    if not caducado["cad"]:
        p.dia += 2
        caducado["cad"] = p.dia - 1
    crudo = p._lote_de(p.producto("pollo"))
    p.j.encima = [caducado, crudo]
    assert not F.alimentar(p, q, caducado) and not F.alimentar(p, q, crudo)
    assert caducado["n"] == crudo["n"] == 1


def test_comida_invitada_revalida_oferta_real_precio_cierre_y_debito(robot, monkeypatch):
    p = _base(robot)
    l = next(l for l in p.mundo.lugares.values() if l.tipo in ("comida", "pizzeria"))
    p.j.x, p.j.y = l.x, l.y
    q = _persona_cuidados(p, 30)
    q.hambre = 90
    oferta = next(o for lugar, o in F._ofertas_para(p, q) if lugar is l)
    original = p.mercado
    monkeypatch.setattr(p, "mercado", lambda tipo, ident: original(tipo, ident) * 2)
    fresca = next(o for lugar, o in F._ofertas_para(p, q) if lugar is l and o.get("nombre") == oferta.get("nombre"))
    antes, reloj = p.j.dinero, p.reloj
    assert F.invitar_comida(p, q, l, oferta)
    assert p.j.dinero == antes - fresca["precio"] and q.hambre == 90 - fresca["hambre"]
    assert p.reloj == pytest.approx(reloj + fresca["minutos"])
    monkeypatch.setattr(p, "lugar_abierto", lambda lugar: False)
    antes, hambre = p.j.dinero, q.hambre
    assert not F.invitar_comida(p, q, l, oferta)
    assert p.j.dinero == antes and q.hambre == hambre


def test_cuidado_de_menu_antiguo_rechaza_lejos_dormido_enemigo_muerto_y_red(robot):
    from juego import equipo_especial as E
    p = _base(robot)
    q = _persona_cuidados(p, 35)
    lote = p._lote_de(p.producto("pan"))
    p.j.encima, q.hambre = [lote], 90
    antes = p.reloj
    q.x += 20
    assert not F.alimentar(p, q, lote)
    q.x -= 20
    q.dormido = True
    assert not F.actividad(p, q, "jugar")
    q.dormido = False
    for actor in (p.j, q):
        for efecto in ("aturdido", "dormido"):
            E.estado(actor)[efecto] = 8
            assert E.incapacitado(p, actor)
            assert not F.alimentar(p, q, lote) and not F.actividad(p, q, "jugar")
            E.estado(actor)[efecto] = 0
    q.hostil = True
    assert not F.alimentar(p, q, lote)
    q.hostil, q.muerto = False, True
    assert not F.alimentar(p, q, lote)
    q.muerto = False
    p.app.enlace = object()
    try:
        assert not F.alimentar(p, q, lote) and F.opciones_persona(p, q) == []
    finally:
        p.app.enlace = None
    C.estado(p)["muerte_pendiente"] = True
    assert not F.alimentar(p, q, lote) and not F.actividad(p, q, "jugar")
    C.estado(p).pop("muerte_pendiente")
    assert lote["n"] == 1 and q.hambre == 90 and p.reloj == antes


def test_cuidados_guardados_sin_parentesco_no_se_recompensan_dos_veces(robot):
    p = _base(robot)
    q = _persona_cuidados(p, 35)
    assert F.actividad(p, q, "aprender")
    ident = q.ciclo_vida["id"]
    p = _recargar(robot, p)
    q = next(q for q in p.personas if getattr(q, "ciclo_vida", {}).get("id") == ident)
    p.j.x, p.j.y = q.x, q.y
    antes = p.reloj
    assert not F.actividad(p, q, "aprender") and p.reloj == antes
    assert q.ciclo_vida["cuidados_personales"]["educacion"] == 2
    assert not F.registros(p) and not p.j.ciclo_vida.get("residentes")
    p.pasar_horas(24)
    assert F.actividad(p, q, "aprender")
    assert q.ciclo_vida["cuidados_personales"]["educacion"] == 4


def test_cuidados_interior_callback_diferido_no_alcanza_persona_fuera_del_recinto(robot):
    p = _base(robot)
    l = _sitio(p, "hospital")
    f = F.adoptar(p, l, "Luz")
    q = _actor(p, f)
    q.hambre = 80
    assert F.opciones_persona(p, q) == []  # está dentro; la puerta no atraviesa paredes
    assert CI.abrir(p, l)
    escena = p.app.pila[-1]
    escena.posiciones[q] = (escena.xy[0] + 1, escena.xy[1])
    with escena.contexto():
        menus_charla.conversar(p, q)
        opcion = next(o for o in p.app.pila[-1].opciones if o.texto == "Cuidados")
    opcion.accion()  # callback tras restaurar coordenadas exteriores
    m = p.app.pila[-1]
    aprender = next(o for o in m.opciones if o.texto.startswith("Ayudar a aprender")).accion
    aprender()
    assert q.ciclo_vida["cuidados_personales"]["educacion"] == 2 and f["educacion"] == 2
    assert not hasattr(q, "_interior_pos_original") and p.mundo.id == l.mapa
    while p.app.pila[-1] is not escena:
        p.app.cerrar(p.app.pila[-1])
    p.app.cerrar(escena)
    antes = p.reloj
    aprender()
    assert p.reloj == antes and q.ciclo_vida["cuidados_personales"]["educacion"] == 2


def test_residencia_voluntaria_conserva_persona_paga_cuidados_y_no_crea_hijo(robot):
    p = _base(robot)
    l = _sitio(p, "hospital")
    q = _persona_cuidados(p, 72)
    from juego.charla import ficha
    ficha(q)["confianza"] = 15
    q.hambre = 90
    q.tr_bolsillo = {"dinero": 17, "objetos": []}
    q.arma = "pistola"
    ident, antes = q.ciclo_vida["id"], p.j.dinero
    assert F.residencia_voluntaria(p, q, l)
    r = p.j.ciclo_vida["residentes"][ident]
    assert p._familia_actores[q] is r and r["cuerpo"] is q.ciclo_vida
    assert not F.registros(p) and "padres" not in r and r["consentido"]
    assert p.j.dinero == antes - 45 and q in p.personas and q.hambre == 90
    assert not F.residencia_voluntaria(p, q, l)
    F.entrando_mapa(p)
    personal = p.j.ciclo_vida["personal_cuidados"][l.id]
    F.avanzar(p, 1440)
    assert r["cuidado"]["atendido"] == personal["consumidos"] == 1 and q.hambre < 90
    assert personal["suministros"] == 0
    p = _recargar(robot, p)
    l = p.lugares[l.id]
    r = p.j.ciclo_vida["residentes"][ident]
    q = _actor(p, r)
    assert q.ciclo_vida is r["cuerpo"] and q.tr_bolsillo["dinero"] == 17 and q.arma == r["arma"] == "pistola"
    assert sum(getattr(q, "_residente_id", None) == ident for q in p.personas) == 1
    assert not F.registros(p)
    before = p.j.dinero
    p.dia += 1
    F.dia(p)
    F.dia(p)
    assert p.j.dinero == before - 45
    assert F.recoger(p, ident, l) and not r["cuidado"]
    p.dia += 1
    F.dia(p)
    assert p.j.dinero == before - 45


def test_residencia_no_fuerza_enemigo_trabajador_joven_o_ausente(robot):
    p = _base(robot)
    l = _sitio(p, "hospital")
    q = _persona_cuidados(p, 35)
    from juego.charla import ficha
    ficha(q)["confianza"] = 15
    antes = p.j.dinero
    assert not F.residencia_voluntaria(p, q, l)
    q.ciclo_vida["edad_dias"] = 70 * C.ANIO
    q.ficha["confianza"] = 0
    assert not F.residencia_voluntaria(p, q, l)
    q.ficha["confianza"] = 15
    q.hostil = True
    assert not F.residencia_voluntaria(p, q, l)
    q.hostil, q.tag = False, "mision_real"
    assert not F.residencia_voluntaria(p, q, l)
    q.tag = None
    q.x += 60
    assert not F.residencia_voluntaria(p, q, l)
    assert p.j.dinero == antes and not p.j.ciclo_vida.get("residentes")
