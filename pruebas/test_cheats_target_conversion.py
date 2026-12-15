"""Conversión de una elección explícita: dinero una vez, sin una baja ficticia.

Estas pruebas preparan el registro canónico para aislar la liquidación; las
pulsaciones nativas Q/Tab/B se prueban en test_atajos_seleccion.
"""
import copy

import pygame
import pytest

from juego import target_conversion as T, vehicle_conversion as V, cifrado, ciclo_vida as C
from juego import combate_interiores as CI, familia_cuidados as F, sucesion_laboral as S
from juego import desapariciones_noticias as D, seleccion_robo
from juego.entidades import Objeto, Persona
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_cheats_misiones_captura import _inicio, _final
from pruebas.test_sucesion_laboral import _empleado


def _tecla(robot):
    robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)


def _guardar(robot, p, tmp_path):
    archivo = tmp_path / "conversion.pbs"
    cifrado.escribir_json(str(archivo), p.a_dict(), cifrado=True)
    robot.app.empezar_partida(cifrado.leer_json(str(archivo)))
    return robot.p


@pytest.mark.parametrize("tipo", ["civil", "enemigo", "policia"])
def test_q_persona_real_desaparece_una_vez_sin_baja_cuerpo_ni_botin(robot, tipo):
    p = _partida(robot, vida_realista=False)
    _poner(p, "convertir_vehiculo")
    q = Persona(tipo, p.j.x + 2, p.j.y, "Nombre compartido")
    otro = Persona(tipo, p.j.x + 3, p.j.y, q.nombre)
    p.personas += [q, otro]
    q.arma = "pistola"
    salud, stats, objetos, dinero = q.salud, copy.deepcopy(p.j.stats), list(p.objetos), p.j.dinero
    p.fijar(any_=True)
    assert p.objetivo is q
    _tecla(robot)
    assert q not in p.personas and otro in p.personas and q.desaparecido
    assert not q.muerto and q.salud == salud and p.objetos == objetos and not p.explosiones
    assert p.j.stats.get("muertos", 0) == stats.get("muertos", 0) and p.j.estrellas == 0
    assert p.j.dinero == dinero + T.valor(p, q) and not C.cuerpo(p, q)["muerto"]
    recibos = T._registro(p)["recibos"]
    assert len(recibos) == 1 and next(iter(recibos.values()))["euros"] == p.j.dinero - dinero
    noticias = D.eventos(p)
    assert len(noticias) == 1 and noticias[0]["id"] in recibos
    p.objetivo = q
    seleccion_robo.anotar(p, q, "q")
    _tecla(robot)
    assert p.j.dinero == dinero + T.valor(p, q) and len(T._registro(p)["recibos"]) == 1
    assert D.eventos(p) == noticias


@pytest.mark.parametrize("bloqueo", ["opcion", "maestro", "red", "remoto_cero", "retirado"])
def test_no_convierte_objetivo_remoto_caducado_ni_opcion_desactivada(robot, bloqueo):
    p = _partida(robot)
    q = Persona("civil", p.j.x + 2, p.j.y, "Objetivo exacto")
    p.personas.append(q)
    p.objetivo = q
    seleccion_robo.anotar(p, q, "q")
    if bloqueo != "opcion":
        _poner(p, "convertir_vehiculo")
    if bloqueo == "maestro":
        p.cfg["permitir_trucos"] = False
    elif bloqueo == "red":
        p.app.enlace = object()
    elif bloqueo == "remoto_cero":
        q.id_red = 0
    elif bloqueo == "retirado":
        p.personas.remove(q)
    dinero, salud = p.j.dinero, q.salud
    try:
        assert not T.convertir(p)[0]
        assert p.j.dinero == dinero and q.salud == salud and not q.muerto
        assert not getattr(q, "desaparecido", False)
        assert not D.eventos(p)
    finally:
        p.app.enlace = None


@pytest.mark.parametrize("tipo", ["dinero", "valor", "arma", "municion", "mision"])
def test_q_objeto_gps_cosa_valor_nativo_sin_recoger_ni_convertir_objetivo_anterior(robot, tipo):
    p = _partida(robot)
    _poner(p, "convertir_vehiculo", "categorias_objetivo")
    q = Persona("civil", p.j.x + 2, p.j.y, "No seleccionado")
    p.personas.append(q)
    p.objetivo = q
    seleccion_robo.anotar(p, q, "q")
    p.objetos = []
    o = Objeto(tipo, "Paquete exacto", p.j.x + 2, p.j.y)
    o.valor = 17
    if tipo == "valor":
        o.item = "reloj"
    elif tipo in ("arma", "municion"):
        o.arma = "pistola"
    p.objetos.append(o)
    p.tru()["cat_objetivo"] = "objetos"
    dinero, armas = p.j.dinero, copy.deepcopy(p.j.armas)
    esperado = T.valor(p, o)
    robot.tecla(pygame.K_q)
    assert p.objetivo is None and p.gps["cosa"] is o
    _tecla(robot)
    assert o not in p.objetos and o.desaparecido and q in p.personas
    assert p.j.dinero == dinero + esperado and p.j.armas == armas
    assert not getattr(o, "recogido", False)


def test_casete_convertido_no_da_logros_ni_reaparece_guardado_cambio_mapa(robot, tmp_path):
    p = _partida(robot)
    _poner(p, "convertir_vehiculo", "categorias_objetivo")
    o = next(o for o in p.objetos if o.tipo == "casete")
    tag, mapa = o.tag, p.mundo.id
    p.objetivo = None
    p.fijar_gps(o.x, o.y, o.nombre, callar=True)
    p.gps["cosa"] = o
    seleccion_robo.anotar(p, o, "q")
    casetes = list(p.j.casetes)
    assert T.convertir(p)[0] and p.j.casetes == casetes
    p = _guardar(robot, p, tmp_path)
    assert p.j.casetes == casetes and not any(o.tag == tag for o in p.objetos)
    l = next(l for l in p.lugares.values() if l.mapa != mapa)
    p.cambiar_mapa(l.mapa, l.x, l.y)
    p.cambiar_mapa(mapa, 100, 100)
    assert not any(o.tag == tag for o in p.objetos) and T.casete_convertido(p, tag)


def test_conversion_vehiculo_a_pie_no_sube_no_desmonta_ni_paga_otro_igual(robot, monkeypatch):
    p = _partida(robot)
    _poner(p, "convertir_vehiculo")
    v = p.crear_vehiculo("sedan", p.j.x + 2, p.j.y, 0, "aparcado")
    otro = p.crear_vehiculo("sedan", p.j.x + 4, p.j.y, 0, "aparcado")
    p.objetivo = v
    seleccion_robo.anotar(p, v, "q")
    def prohibido(*a, **kw):
        pytest.fail("La conversión a pie no monta ni desmonta al jugador")
    monkeypatch.setattr(p, "_subir", prohibido)
    monkeypatch.setattr(p, "salir_vehiculo", prohibido)
    dinero, pos = p.j.dinero, p.pos()
    _tecla(robot)
    assert p.j.veh is None and p.pos() == pos and v not in p.vehiculos and otro in p.vehiculos
    assert p.j.dinero == dinero + V.quote(p, v)


def test_objetivo_vehicular_mision_convertido_a_pie_sigue_pasos_y_solo_premio_normal(robot):
    p, ms, v, q = _inicio(robot)
    _poner(p, "convertir_vehiculo")
    p.objetivo = v
    seleccion_robo.anotar(p, v, "q")
    dinero = p.j.dinero
    _tecla(robot)
    p.actualizar_mision(.01)
    assert p.j.veh is None and p.mision is ms and not ms.get("captura_prima")
    _final(robot, p)
    assert p.j.dinero == dinero + V.quote(p, v) + 2500


def test_tripulante_objetivo_desaparecido_abandona_mision_sin_baja_ni_premio(robot):
    p, ms, v, q = _inicio(robot)
    _poner(p, "convertir_vehiculo")
    p.objetivo = q
    seleccion_robo.anotar(p, q, "q")
    dinero, salud = p.j.dinero, q.salud
    assert T.convertir(p)[0]
    assert p.mision is None and "m10" not in p.completadas
    assert not q.muerto and q.salud == salud and q.desaparecido
    assert p.j.dinero == dinero + T.valor(p, q)


@pytest.mark.parametrize("reasignada", [False, True])
def test_jefe_interior_desaparece_sin_herencia_ni_resurreccion_en_recarga(robot, tmp_path, reasignada):
    p, l, q = _empleado(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "convertir_vehiculo")
    if reasignada:
        p.cfg["teclas"] = {str(pygame.K_BACKQUOTE): pygame.K_F7}
        p.cfg["teclas_menus"] = False
    registro = p._sucesion_actores[q]
    ident, salud = registro["id"], q.salud
    assert CI.abrir(p, l)
    escena = p.app.pila[-1]
    with escena.contexto():
        p.objetivo = q
        seleccion_robo.anotar(p, q, "q")
    robot.tecla(pygame.K_F7 if reasignada else pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)
    with escena.contexto():
        assert q not in p.personas and q not in escena.gente
    p.app.cerrar(escena)
    assert q not in p.personas and not q.muerto and q.salud == salud
    assert registro["desaparecido"] and not registro["muerto"]
    assert not S._puede(p, l, False) and not S._puede(p, l, True)
    p = _guardar(robot, p, tmp_path)
    S.entrando_mapa(p)
    assert not any(r["id"] == ident for r in p._sucesion_actores.values())
    assert S.estados(p)[l.id]["desaparecido"] and not S.estados(p)[l.id]["muerto"]
    assert not any(r is S.estados(p)[l.id] for _, _, r in C._registros(p))
    if reasignada:
        from juego.menus import Menu
        menu = Menu(p.app, "Menú separado de la escena", [])
        p.app.abrir(menu)
        dinero = p.j.dinero
        robot.tecla(pygame.K_F7, pygame.KMOD_SHIFT)
        assert p.app.pila[-1] is menu and p.j.dinero == dinero and not p.app._teclas_propias()


def test_familiar_real_desaparecido_no_muere_ni_reaparece_en_su_programa(robot, tmp_path):
    p = _partida(robot, vida_realista=False)
    _poner(p, "convertir_vehiculo")
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "hospital")
    p.teletransportar(l.x, l.y)
    f = F.adoptar(p, l, "Familia exacta")
    assert f
    q = next(q for q, r in p._familia_actores.items() if r is f)
    assert CI.abrir(p, l)
    escena = p.app.pila[-1]
    with escena.contexto():
        p.objetivo = q
        seleccion_robo.anotar(p, q, "q")
    _tecla(robot)
    assert q.desaparecido
    p.app.cerrar(escena)
    ident = f["id"]
    p = _guardar(robot, p, tmp_path)
    f = F.registros(p)[ident]
    assert f["desaparecido"] and not f["muerto"] and not f["cuerpo"]["muerto"]
    F.entrando_mapa(p)
    assert not any(r["id"] == ident for r in p._familia_actores.values())


def test_objetivo_seguimiento_desaparece_como_ruta_sin_fabricar_cuerpo(robot):
    from juego import misiones_seguimiento as S
    p = _partida(robot)
    _poner(p, "convertir_vehiculo")
    m = copy.deepcopy(next(m for m in p.datos["misiones"] if m["id"] == "eo1"))
    p.iniciar_mision(m)
    robot.saltar_dialogos()
    o = S.objetivo(p)
    assert o is not None
    p.objetivo = o
    seleccion_robo.anotar(p, o, "q")
    dinero, objetos = p.j.dinero, list(p.objetos)
    assert T.convertir(p)[0]
    assert p.mision is None and "eo1" not in p.completadas and not S.valido(p, o)
    assert p.j.dinero == dinero + T.valor(p, o) and p.objetos == objetos
    assert not hasattr(o, "salud")
    assert len(D.eventos(p)) == 1 and D.eventos(p)[0]["tipo"] == "seguimiento"


def test_cantidad_ficticia_personas_configurable_no_es_su_bolsillo(robot, monkeypatch):
    from juego.trucos import AJ
    p = _partida(robot)
    _poner(p, "convertir_vehiculo")
    monkeypatch.setitem(AJ.n, "conversion_persona_euros", 4321)
    q = Persona("civil", p.j.x + 2, p.j.y, "Persona con su propio bolsillo")
    q.dinero = 37
    p.personas.append(q)
    p.objetivo = q
    seleccion_robo.anotar(p, q, "q")
    dinero = p.j.dinero
    assert T.convertir(p)[0] and p.j.dinero == dinero + 4321
    assert q.dinero == 37 and not q.muerto and not getattr(q, "atracado", False)


def test_editor_guarda_importe_en_mod_cifrado_y_conversion_real_paga_una_vez(robot, tmp_path):
    from editor import modelo
    from editor.esquema import ESQUEMAS
    from juego.trucos import AJ

    p = _partida(robot, vida_realista=False)
    _poner(p, "convertir_vehiculo")
    cat = modelo.Catalogo()
    campo = next(c for c in ESQUEMAS["ajuste_trucos"]["campos"] if c["k"] == "conversion_persona_euros")
    assert campo["t"] == "entero" and campo["defecto"] == 1000
    mod = modelo.Mod()
    fila = modelo.desempaquetar("ajuste_trucos", p.datos["ajustes_trucos"][0])
    mod.secciones["ajustes_trucos"].append(fila)
    # El editor rechaza importes que el cargador nativo no admitiría como tales.
    for invalido in (0, 100000001):
        fila["conversion_persona_euros"] = invalido
        errores, _ = modelo.comprobar(mod, cat)
        assert errores
    fila["conversion_persona_euros"] = 4321
    errores, _ = modelo.comprobar(mod, cat)
    assert not errores, errores
    archivo = str(tmp_path / "importe_conversion.pbm")
    mod.guardar(archivo)
    assert cifrado.esta_cifrado(archivo)
    cargado = modelo.Mod.cargar(archivo)
    assert cargado.secciones["ajustes_trucos"][0]["conversion_persona_euros"] == 4321
    assert not modelo.comprobar(cargado, cat)[0]

    antes_n, antes_l = dict(AJ.n), copy.deepcopy(AJ.l)
    try:
        AJ.configurar(cargado.crudo())
        q = Persona("civil", p.j.x + 2, p.j.y, "Importe editado")
        q.dinero = 37
        p.personas.append(q)
        p.objetivo = q
        seleccion_robo.anotar(p, q, "q")
        dinero = p.j.dinero
        _tecla(robot)
        assert q.desaparecido and not q.muerto and q.dinero == 37
        assert p.j.dinero == dinero + 4321
        recibos = copy.deepcopy(T._registro(p)["recibos"])
        assert len(recibos) == 1 and next(iter(recibos.values()))["euros"] == 4321
        p.objetivo = q
        seleccion_robo.anotar(p, q, "q")
        _tecla(robot)
        assert p.j.dinero == dinero + 4321 and T._registro(p)["recibos"] == recibos
        p = _guardar(robot, p, tmp_path)
        assert p.j.dinero == dinero + 4321 and T._registro(p)["recibos"] == recibos
        p.objetivo = q
        seleccion_robo.anotar(p, q, "q")
        assert not T.convertir(p)[0]
        assert p.j.dinero == dinero + 4321 and T._registro(p)["recibos"] == recibos
    finally:
        AJ.n.clear()
        AJ.n.update(antes_n)
        AJ.l.clear()
        AJ.l.update(antes_l)


def test_barrera_convertida_retira_solo_su_ficha_sin_reaparecer(robot):
    from juego import trucos_obstaculos as O
    p = _partida(robot)
    _poner(p, "convertir_vehiculo", "obstaculos_jugador")
    # El propio constructor nativo valida suelo y crea cada representación.
    x, y = next((x, y) for x in range(40, 250, 5) for y in range(40, 250, 5)
                if p.mundo.transitable(x, y) and p.mundo.transitable(x, y + 4)
                and p.mundo.superficie(x, y + 4) not in ("agua", "mar", "fuera", "pared"))
    p.teletransportar(x, y)
    p.j.rumbo = 0
    O.desplegar(p, "barrera")
    O.desplegar(p, "pinchos")
    objetos = [o for o in p.objetos if getattr(o, "tr_obstaculo", None) is not None]
    assert len(objetos) == 2
    o, otro = objetos
    p.objetivo = o
    seleccion_robo.anotar(p, o, "q")
    assert T.convertir(p)[0]
    O.sincronizar(p)
    assert o not in p.objetos and otro in p.objetos
    assert not any(f["id"] == o.tr_obstaculo for f in O._lista(p))


@pytest.mark.parametrize("pasajero", [False, True])
def test_conductor_real_desaparece_sin_conductor_fantasma_ni_perder_otro_pasajero(robot, pasajero):
    p = _partida(robot)
    _poner(p, "convertir_vehiculo")
    q = Persona("enemigo", *p.pos(), "Conductor real")
    otro = Persona("enemigo", *p.pos(), "Pasajero real")
    q.hostil = otro.hostil = True
    v = p.llegar_en_vehiculo("sedan", [q, otro] if pasajero else [q])
    assert v is not None and v.ocupado and v.pasajeros[0] is q
    p.objetivo = q
    seleccion_robo.anotar(p, q, "q")
    assert T.convertir(p)[0]
    assert v in p.vehiculos and not v.muerto and v.ia == "aparcado" and v.vel == v.vel_obj == 0
    assert v.pasajeros == ([otro] if pasajero else []) and v.ocupado is pasajero and v.hostil is pasajero
    assert not q.muerto and q.desaparecido and not otro.muerto
    if not pasajero:
        v.cerrado = False
        p.teletransportar(v.x, v.y)
        personas = list(p.personas)
        robot.tecla(pygame.K_f)
        assert p.j.veh is v and p.personas == personas


def test_perro_real_desaparece_sin_muerte_y_no_es_recreado_por_guardado(robot, tmp_path):
    p = _partida(robot)
    _poner(p, "convertir_vehiculo")
    p.j.perro = "Compañero exacto"
    q = p.crear_perro()
    salud = q.salud
    p.objetivo = q
    seleccion_robo.anotar(p, q, "q")
    assert T.convertir(p)[0]
    assert p.perro() is None and not p.j.perro and q.desaparecido and not q.muerto and q.salud == salud
    p = _guardar(robot, p, tmp_path)
    assert p.perro() is None and not p.j.perro
