"""1.8.4, foro (sobre la 1.8.3): tres cosas de la policía.

1. Mayúsculas L no encontraba el coche patrulla del turno ni los vehículos que te prestan para trabajar: llevan una
   etiqueta y no contaban como «el vehículo del que te has bajado». Ahora los encuentra y dice que es el del trabajo.
2. De agente, en una persecución el conductor se baja y huye a pie; le alcanzabas corriendo y la detención a veces no
   contaba: si te sacaba ventaja un rato, se paraba sin aliento y dejaba de ser «quien huye», así que Intro ya no le
   detenía y el aviso no se cerraba nunca; y el aviso de «le has alcanzado» salía a metro y medio más de lo que Intro
   llegaba. Ahora quien se para sigue contando, e Intro llega hasta donde se avisa.
3. Hacerse pasar por policía: el disfraz de policía de las tiendas de ropa (engaña de lejos, no a los agentes, y es un
   delito) y la placa de un agente muerto (requisar, pedir paso, sacar información; y la búsqueda especial cuando se
   descubre). El uniforme de un muerto no se puede usar.
"""
import pygame
import pytest

from juego import agente as AG, combate, config, disfraces, golpes_comun as C, mundo as M, opciones_dep as dep, suplantacion as S
from juego.entidades import Objeto, Persona

from pruebas.test_171_tanda5 import _agente, _aviso, _empezar, _hasta, _solo_avisos, _todo
from pruebas.test_183_foro856_fallos import _fugado
from pruebas.test_183_policia import datos_de_serie  # noqa: F401


@pytest.fixture
def ajustes_sup():
    antes = dict(S.AJ.n)
    yield S.AJ.n
    S.AJ.n.clear()
    S.AJ.n.update(antes)


# ====================================================================== 1. Mayúsculas L y el coche patrulla
def test_mayusculas_l_encuentra_el_coche_patrulla(robot, datos_de_serie):
    p = _agente(robot)
    assert p.ingresar_policia() and p.empezar_turno(p.lugares["comisaria"])
    patrulla = p.trabajo["patrulla"]
    assert patrulla.tag == "servicio" and patrulla.de_trabajo
    p._subir(patrulla, False, callar=True)
    p.salir_vehiculo()
    assert p.de_servicio()                                         # bajarse del coche patrulla no acaba el turno
    p.j.x += 40
    robot.app.voz.registro.clear()
    assert p.localizar_vehiculo()
    assert "vehículo del trabajo" in _todo(robot)
    assert p.gps is not None and p.gps.get("cosa") is patrulla
    # te subes a otro (tuyo o robado) y te bajas: ese es el último
    x, y = p.mundo.punto_libre(*p.pos())
    otro = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    p._subir(otro, False, callar=True)
    p.salir_vehiculo()
    assert p.veh_trabajo_fuera() is None and p.tu_vehiculo() is otro


def test_mayusculas_l_dice_si_el_vehiculo_es_del_oficio(robot):
    p = _empezar(robot)
    x, y = p.mundo.punto_libre(*p.pos())
    v = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    v.de_trabajo = True
    p._subir(v, False, callar=True)
    p.salir_vehiculo()
    robot.app.voz.registro.clear()
    assert p.localizar_vehiculo() and "vehículo del trabajo" in _todo(robot)


# ====================================================================== 2. el conductor que huye a pie
def test_el_fugado_que_se_para_sin_aliento_sigue_pudiendo_detenerse(robot, datos_de_serie, monkeypatch):
    """Lo que contó el foro: le alcanzas corriendo y la detención no cuenta."""
    p, a, s = _fugado(robot, monkeypatch)
    p.salir_vehiculo(forzado=True)
    # le pierdes de vista un rato: se le acaba la carrera y se queda parado
    s.x, s.y = p.mundo.punto_libre(p.j.x + 60, p.j.y)
    s.t_estado = 0.01
    robot.frames(3)
    assert s.estado != "huye" and s in a["sospechosos"]
    assert s in p.huidos()                                         # antes dejaba de contar aquí
    assert "sin aliento" in _todo(robot)
    # llegas a su lado (a la distancia a la que se avisa) e Intro le esposa: el aviso se cierra y se paga
    dinero = p.j.dinero
    p.j.x, p.j.y = s.x - AG.AJ("alcance_metros") * 1.5, s.y
    robot.tecla(pygame.K_RETURN)
    assert s not in a["sospechosos"] and a["detenidos"] == 1
    robot.frames(2)
    assert p.trabajo["aviso"] is None and p.j.dinero > dinero


def test_intro_llega_hasta_donde_se_avisa_el_alcance(robot, datos_de_serie, monkeypatch):
    p, a, s = _fugado(robot, monkeypatch)
    p.salir_vehiculo(forzado=True)
    assert p.alcance_intro() >= AG.AJ("alcance_metros") * 1.5      # el aviso sale a 1,5 veces el alcance: Intro tiene que llegar
    p.j.x, p.j.y = s.x - AG.AJ("alcance_metros") * 1.45, s.y
    assert p.agente_intro()
    assert a["detenidos"] == 1


# ====================================================================== 3a. opciones, datos y editor
def test_opciones_datos_y_editor():
    M.cargar_datos()
    assert config.POR_DEFECTO["disfraz_policia"] == "normal" and config.OPCIONES["disfraz_policia"] == ["normal", "suave", "atentos", "no"]
    assert config.POR_DEFECTO["placa_policia"] == "normal" and config.OPCIONES["placa_policia"] == ["normal", "creible", "dudosa", "no"]
    assert config.POR_DEFECTO["placa_busqueda"] == "normal" and config.OPCIONES["placa_busqueda"] == ["normal", "suave", "dura"]
    for k in ("disfraz_policia", "placa_policia", "placa_busqueda"):
        assert k in dep.FOTO
    assert S.AJ.entero("caza_nivel_normal") == 3 and S.AJ.lista("frases_requisa")            # de policia_golpes.json
    assert any(u.get("policia") for u in disfraces.UNIFORMES)
    from editor import esquema
    assert "ajuste_suplantacion" in esquema.ESQUEMAS and any(s[0] == "suplantacion" for s in esquema.SECCIONES)


# ====================================================================== 3b. el disfraz de policía
def _disfraz(robot, **op):
    p = _empezar(robot, sin_policia=False, **op)
    p.j.dinero = 1000
    ropa = next(l for l in p.lugares.values() if l.tipo == "ropa")
    ops = disfraces.opciones_lugar(p, ropa)
    comprar = next(o for o in ops if "policía" in (o.texto() if callable(o.texto) else o.texto))
    comprar.accion()
    assert "policia" in p.dis()["tienes"]
    p.dis_poner("policia")
    assert p.sup_disfraz_puesto()
    return p


def _lejos_de_comisarias(p):
    for l in p.mundo.lugares.values():
        if l.tipo == "comisaria":
            continue
        if all(((l.x - c.x) ** 2 + (l.y - c.y) ** 2) ** 0.5 > 150 for c in p.mundo.lugares.values() if c.tipo == "comisaria"):
            p.j.x, p.j.y = p.mundo.punto_libre(l.x, l.y)
            return


def test_el_disfraz_se_compra_engana_de_lejos_y_un_agente_lo_cala(robot, ajustes_sup):
    p = _disfraz(robot)
    _lejos_de_comisarias(p)
    # de lejos, quien ve algo te toma por agente
    S.AJ.n["testigo_prob"] = 100
    q = Persona("civil", *p.mundo.punto_libre(p.j.x + 30, p.j.y))
    p.personas.append(q)
    assert p.sup_testigo_calla(*p.pos())
    p.delito(2, "agresión")
    assert p.j.puntos_busqueda == 0
    # un agente de verdad se acerca: la sospecha sube y te cala
    ag = Persona("policia", *p.mundo.punto_libre(p.j.x + 5, p.j.y))
    p.personas.append(ag)
    assert not p.sup_testigo_calla(*p.pos())
    for _ in range(200):
        p.actualizar_suplantacion(0.1)
        if not p.sup_disfraz_puesto():
            break
    assert not p.sup_disfraz_puesto() and "policia" not in p.dis()["tienes"]      # te lo quitan
    assert p.j.puntos_busqueda > 0                                               # suplantar a un agente es delito


def test_la_comisaria_no_se_abre_con_el_disfraz(robot):
    p = _disfraz(robot)
    com = p.lugares["comisaria"]
    p.j.x, p.j.y = p.mundo.punto_libre(com.x, com.y)
    p.actualizar_suplantacion(0.1)
    assert not p.sup_disfraz_puesto() and p.j.puntos_busqueda > 0


def test_el_disfraz_apagado_no_se_vende(robot):
    p = _empezar(robot, disfraz_policia="no")
    ropa = next(l for l in p.lugares.values() if l.tipo == "ropa")
    assert not any("policía" in (o.texto() if callable(o.texto) else o.texto) for o in disfraces.opciones_lugar(p, ropa))


# ====================================================================== 3c. la placa de un agente muerto
def _placa(robot, ajustes, **op):
    p = _empezar(robot, sin_policia=False, invulnerable=True, **op)
    ajustes["placa_prob"] = 100
    ag = Persona("policia", *p.mundo.punto_libre(p.j.x + 2, p.j.y))
    ag.tono = 1.3                                                # una agente: la frase va en femenino
    p.personas.append(ag)
    p.danar_persona(ag, 9999)
    assert ag.muerto
    o = next(o for o in p.objetos if o.tipo == S.TIPO_PLACA)
    assert "la agente" in o.nombre
    p.recoger(o)
    assert p.sup_tiene_placa() and o not in p.objetos
    p.limpiar_busqueda(hablar=False)
    p.personas = []
    return p


def test_coger_la_placa_y_requisar_un_coche(robot, ajustes_sup):
    p = _placa(robot, ajustes_sup)
    ajustes_sup["duda_normal"] = 0
    ajustes_sup["uso_visto"] = 0
    x, y = p.mundo.punto_libre(p.j.x + 3, p.j.y)
    v = p.crear_vehiculo("sedan", x, y, 0, "trafico")
    v.ocupado, v.vel = True, 0.0
    assert p.sup_intro()                                          # Intro junto al coche: el menú de la placa
    m = robot.app.pila[-1]
    req = next(o for o in m.opciones if "Requisar" in (o.texto() if callable(o.texto) else o.texto))
    req.accion()
    assert p.j.veh is v and p.j.puntos_busqueda == 0              # sin robo con violencia
    assert any(q.tipo == "civil" for q in p.personas)             # quien conducía se queda en la acera


def test_la_gente_a_veces_duda_y_llama(robot, ajustes_sup):
    p = _placa(robot, ajustes_sup, placa_policia="dudosa")
    ajustes_sup["duda_dudosa"] = 100
    ajustes_sup["duda_llama"] = 100
    q = Persona("civil", *p.mundo.punto_libre(p.j.x + 1, p.j.y))
    q.estado = "quieto"
    p.personas.append(q)
    descubre = p.sup()["placa"]["descubre"]
    p.sup_info(q)
    assert p.sup()["placa"]["descubre"] < descubre                # se sabrá antes


def test_un_agente_de_verdad_te_reconoce_y_empieza_la_busqueda_especial(robot, ajustes_sup):
    p = _placa(robot, ajustes_sup)
    ag = Persona("policia", *p.mundo.punto_libre(p.j.x + 1, p.j.y))
    p.personas.append(ag)
    p.sup_placa_a_policia(ag)
    assert p.sup()["placa"]["descubierta"] and p.sup_caza_activa()
    robot.frames(2)
    assert p.j.estrellas >= S.AJ.entero("caza_nivel_normal")
    # no se deja despistar: aunque la búsqueda bajara, vuelve al mínimo
    p.j.puntos_busqueda = 0.0
    p.actualizar_suplantacion(0.1)
    assert p.j.puntos_busqueda >= combate.UMBRAL[S.AJ.entero("caza_nivel_normal") - 1]
    # arriba del móvil se puede tirar; tirarla la afloja
    from juego.menus import Opcion
    ops = S.opciones_movil(p, Opcion)
    assert len(ops) == 1 and ops[0].ayuda
    ops[0].accion()
    assert not p.sup_caza_activa() and not p.sup_tiene_placa() and not S.opciones_movil(p, Opcion)


def test_tirar_la_placa(robot, ajustes_sup):
    p = _placa(robot, ajustes_sup)
    assert p.sup_tirar_placa() and not p.sup_caza_activa() and not p.sup_tiene_placa()


def test_con_el_tiempo_se_descubre_y_al_acabar_se_afloja(robot, ajustes_sup):
    p = _placa(robot, ajustes_sup, placa_busqueda="suave")
    p.sup()["placa"]["descubre"] = C.ahora(p) - 1
    p.actualizar_suplantacion(0.1)
    assert p.sup_caza_activa() and p.j.puntos_busqueda >= combate.UMBRAL[S.AJ.entero("caza_nivel_suave") - 1]
    p.sup()["caza_hasta"] = C.ahora(p) - 1
    p.actualizar_suplantacion(0.1)
    assert not p.sup_caza_activa()


def test_al_detenerte_se_quedan_la_placa(robot, ajustes_sup):
    p = _placa(robot, ajustes_sup)
    p.cfg["multas"] = False
    p.poner_busqueda(1)
    robot.frames(1)
    p.detener(sin_trato=True)
    assert not p.sup_tiene_placa()


def test_sin_placas_y_en_un_servidor_no_hay(robot, ajustes_sup):
    p = _empezar(robot, sin_policia=False, placa_policia="no")
    ajustes_sup["placa_prob"] = 100
    ag = Persona("policia", *p.mundo.punto_libre(p.j.x + 2, p.j.y))
    p.personas.append(ag)
    p.danar_persona(ag, 9999)
    assert not any(o.tipo == S.TIPO_PLACA for o in p.objetos)
    p.cfg["placa_policia"] = "normal"
    p.en_servidor = True
    assert not S.placa_activa(p) and not S.disfraz_activo(p)
    p.en_servidor = False
