"""Calendario, cuerpos reales, enfermedad ficticia y muerte natural sin crédito ajeno."""
import copy
from types import SimpleNamespace

import pytest

from juego import ciclo_vida as C, config, mochila, necesidades_npc as N
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner


def _base(robot, monkeypatch, realista=True):
    p = _partida(robot, vida_realista=realista, velocidad_edad=1.0,
                 brotes_ficticios=False, brotes_delictivos=False,
                 impuestos_facturas=False, horarios="nada", invulnerable=False,
                 atropellos_realistas=False, bomberos_acuden=False)
    p.personas, p.objetos, p.explosiones = [], [], []
    p.mision = p.trabajo = None
    p.t_poblar = p.t_evento = p.t_policia = 1e9
    p.j.puntos_busqueda = p.j.estrellas = 0
    p.reloj = 0.0
    # Estos casos ejercen enfermedad y muerte elegidas explícitamente; los
    # sucesos aleatorios de otro sistema no forman parte de su condición.
    monkeypatch.setattr(C.random, "random", lambda: 1.0)
    return p


def _persona(p, tipo="civil"):
    q = Persona(tipo, *p.pos(), "Persona con vida propia")
    q.estado, q.hostil, q.activo, q.arma = "quieto", False, False, None
    q.salud = 80.0
    q.dinero = 0
    q.tr_bolsillo = {"dinero": 0, "objetos": [], "municion": 0}
    p.personas.append(q)
    C.cuerpo(p, q)
    return q


def _minutos(p, minutos):
    p.pasar_horas(minutos / 60.0)


def _volver_a_cargar(robot, p):
    datos = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(datos)
    return robot.p


@pytest.mark.parametrize("duracion, minutos", [("normal", 30.), ("muy_largo", 15.)])
def test_duracion_183_mismo_minuto_para_reloj_necesidades_y_vida(robot, monkeypatch, duracion, minutos):
    p = _base(robot, monkeypatch)
    p.cfg["duracion_dia"] = duracion
    q = _persona(p)
    N._preparar(p, q)
    q.hambre = q.sed = q.sueno = q.suciedad = 0
    p.j.hambre = p.j.sed = p.j.sueno = 0
    _poner(p, "envejecimiento_instantaneo")
    p._tiempo(60.)
    assert p.reloj == pytest.approx(minutos)
    assert C.cuerpo(p, q)["minutos_rapidos"] == pytest.approx(minutos)
    assert C.estado(p)["jugador"]["minutos_rapidos"] == pytest.approx(minutos)
    assert q.hambre == pytest.approx(minutos * N.HAMBRE_POR_MINUTO)
    assert q.sueno == pytest.approx(minutos * N.SUENO_POR_MINUTO)
    # Un salto explícito añade minutos de calendario, cualquiera que sea su duración real.
    p.pasar_horas(5 / 60)
    assert p.reloj == pytest.approx(minutos + 5)
    assert C.cuerpo(p, q)["minutos_rapidos"] == pytest.approx(minutos + 5)


def test_ciclo_opciones_normales_y_trucos_apagados_no_crean_vida_ni_plaga(robot, monkeypatch):
    assert config.POR_DEFECTO["vida_realista"] is False
    assert config.POR_DEFECTO["velocidad_edad"] == 1
    assert config.POR_DEFECTO["brotes_ficticios"] is False
    assert config.POR_DEFECTO["brotes_delictivos"] is False
    p = _base(robot, monkeypatch, False)
    assert not p.j.ciclo_vida
    for ident in ("inmortal", "inmunidad_enfermedades", "envejecimiento_instantaneo"):
        assert not p.truco(ident) and not p.truco_guardado(ident)
    p.cfg["permitir_trucos"] = False
    cuerpo = C.cuerpo(p)
    edad = cuerpo["edad_dias"]
    p.truco_hacer("plaga_instantanea")
    p.pasar_horas(48)
    # Otros servicios conservan una identidad canónica aun sin simular edades.
    assert not C.activo(p) and C.estado(p)["tiempo_edad"] == C.estado(p)["tiempo_salud"] == 0
    assert cuerpo["edad_dias"] == edad and not cuerpo["enfermedad"] and not cuerpo.get("agonia")
    assert "envejecimiento_instantaneo" not in p.tru()["activos"]


@pytest.mark.parametrize("velocidad", [.1, 1, 12])
def test_calendario_real_365_dias_edad_ajustable_y_apagado_sin_recuperacion_retroactiva(robot, monkeypatch, velocidad):
    p = _base(robot, monkeypatch)
    q = _persona(p)
    e, c = C.estado(p), C.cuerpo(p, q)
    # La enfermedad social sortea riesgos por identificador y fecha, al margen de C.random.random.
    # El calendario se mide con dos personas sanas durante el año completo.
    social = p.sis.salud_social
    catalogo = [dict(d, riesgo=0) for d in social.catalogo()]
    monkeypatch.setattr(social, "catalogo", lambda: catalogo)
    social.estado(q)["fuma"] = False
    edad_j, edad_q, dia = C.edad(p), C.edad(p, q), p.dia
    p.cfg["velocidad_edad"] = velocidad
    p.pasar_horas(365 * 24)
    assert p.dia == dia + 365
    assert not q.muerto and not c.get("muerto") and not c.get("desaparecido")
    assert C.edad(p) == pytest.approx(edad_j + velocidad)
    assert C.edad(p, q) == pytest.approx(edad_q + velocidad)
    assert c["marca"] == e["tiempo_edad"] == pytest.approx(365 * velocidad)
    def vida():
        # Las prestaciones públicas tienen su propia opción y contabilidad.
        cuerpos = [{k: v for k, v in cuerpo.items() if k != "bienestar"}
                   for cuerpo in (e["jugador"], c)]
        return (cuerpos, e["tiempo_edad"], e["tiempo_salud"],
                p.j.salud, q.salud, p.j.stats.get("muertes", 0))
    antes = copy.deepcopy(vida())
    p.cfg["vida_realista"] = False
    p.pasar_horas(24 * 3)
    assert vida() == antes
    p.cfg["vida_realista"] = True
    p.pasar_horas(24)
    assert C.edad(p) == pytest.approx(edad_j + velocidad + velocidad / 365)
    assert C.edad(p, q) == pytest.approx(edad_q + velocidad + velocidad / 365)


def test_reloj_congelado_y_marmota_no_envejecen_calendario_y_rapido_sigue_solo_minutos_reales(robot, monkeypatch):
    p = _base(robot, monkeypatch)
    q = _persona(p)
    _poner(p, "envejecimiento_instantaneo", "inmortal", "velocidad_mundo")
    p.tru()["velocidad"] = 0
    e, c = C.estado(p), C.cuerpo(p, q)
    p.sis.salud_social.estado(q)
    antes = copy.deepcopy((e, c, p.dia, p.reloj, q.salud))
    robot.frames(40, dt=.05)
    assert (e, c, p.dia, p.reloj, q.salud) == antes
    p.tru()["velocidad"] = 25
    robot.frames(8, dt=.05)
    assert c["minutos_rapidos"] == pytest.approx(.05)
    p.tru()["velocidad"] = 100
    robot.frames(8, dt=.05)
    assert c["minutos_rapidos"] == pytest.approx(.25)
    p.truco_alternar("envejecimiento_instantaneo")
    _poner(p, "dia_marmota")
    edad_q, dia = C.edad(p, q), p.dia
    p.pasar_horas(24 * 3)
    assert p.dia == dia and C.edad(p, q) == edad_q
    p.truco_alternar("dia_marmota")
    p.pasar_horas(24)
    assert p.dia == dia + 1 and C.edad(p, q) == pytest.approx(edad_q + 1 / 365)


@pytest.mark.parametrize("tipo", ["civil", "banda", "policia", "aliado"])
def test_rapido_sesenta_minutos_exactos_muerte_npc_y_jugador_inmortal_no_exime_a_nadie(robot, monkeypatch, tipo):
    p = _base(robot, monkeypatch)
    q = _persona(p, tipo)
    _poner(p, "envejecimiento_instantaneo", "inmortal", "inmunidad_enfermedades")
    c, j = C.cuerpo(p, q), C.cuerpo(p)
    edad_j = j["edad_dias"]
    salud_j, bajas, crimen = p.j.salud, p.j.stats.get("enemigos", 0), p.j.puntos_busqueda
    _minutos(p, 54)
    assert not q.muerto and not c.get("agonia") and q.salud == 80
    _minutos(p, 1)
    assert not q.muerto and c["agonia"]["restante"] == 5 and q.salud == 80
    marca_voz = len(p.app.voz.registro)
    _minutos(p, 1)
    assert 0 < q.salud < 80 and not q.muerto
    assert len(p.app.voz.registro) >= marca_voz
    _minutos(p, 3.99)
    assert not q.muerto and c["agonia"]["restante"] == pytest.approx(.01)
    _minutos(p, .01)
    assert q.muerto and c["muerto"] and c["causa_muerte"] == "vejez"
    assert getattr(q, "_causa_baja_jugador", None) is False
    assert p.j.stats.get("enemigos", 0) == bajas and p.j.puntos_busqueda == crimen
    assert j["edad_dias"] == edad_j and p.j.salud == salud_j and not j.get("muerto")
    assert not j.get("agonia") and not C.estado(p).get("muerte_pendiente")


@pytest.mark.parametrize("fumador", [False, True])
def test_terminal_natural_duele_muere_por_ruta_real_y_deja_solo_bolsillo_finito(robot, monkeypatch, fumador):
    p = _base(robot, monkeypatch)
    q = _persona(p)
    ident = next(iter(mochila.CATALOGO))
    q.dinero, q.arma = 37, "pistola"
    q.tr_bolsillo = {"dinero": 37, "objetos": [ident, {"id": ident}], "municion": 7}
    entrar = N._entrar
    pagos = []
    def pagar_cuidado(partida, actor):
        antes = (q.dinero, q.tr_bolsillo["dinero"])
        hecho = entrar(partida, actor)
        if actor is q and hecho:
            precio = q.necesidades_npc["pagado"]
            assert precio == q.necesidades_npc["oferta"]["precio"]
            assert q.dinero == antes[0] - precio
            assert q.tr_bolsillo["dinero"] == antes[1] - precio
            pagos.append(precio)
        return hecho
    monkeypatch.setattr(N, "_entrar", pagar_cuidado)
    # El hábito pertenece al cuerpo y no depende del UUID aleatorio de la prueba.
    from juego import salud_social as SS
    salud_social = p.sis.salud_social
    salud_social.estado(q)["fuma"] = fumador
    fumar = salud_social.fumar
    tabaco = []
    def pagar_tabaco(actor=None):
        antes = (q.dinero, q.tr_bolsillo["dinero"])
        hecho = fumar(actor)
        if actor is q and hecho:
            precio = SS.AJ.entero("tabaco_precio")
            assert q.dinero == antes[0] - precio
            assert q.tr_bolsillo["dinero"] == antes[1] - precio
            tabaco.append(precio)
        return hecho
    monkeypatch.setattr(salud_social, "fumar", pagar_tabaco)
    c = C.cuerpo(p, q)
    c["limite_dias"] = c["edad_dias"] + 1
    p.pasar_horas(24)
    assert c["agonia"]["causa"] == "vejez" and not q.muerto
    assert q.dinero == q.tr_bolsillo["dinero"] == 37 - sum(pagos) - sum(tabaco)
    assert len(tabaco) == int(fumador)
    assert salud_social.estado(q)["tabaco"] == int(fumador)
    salud = q.salud
    stats, dinero, credito = copy.deepcopy(p.j.stats), p.j.dinero, p.j.puntos_busqueda
    voz, dano = p.voz_persona, p.herir_por_otro
    voces, causas, bolsillo_final = [], [], []
    def oir(actor, sonido, *args, **kw):
        voces.append((actor, sonido))
        return voz(actor, sonido, *args, **kw)
    def herir(actor, cantidad, autor):
        causas.append((actor, cantidad, autor))
        if actor is q and cantidad >= q.salud and not q.muerto:
            assert q.dinero == q.tr_bolsillo["dinero"] == 37 - sum(pagos) - sum(tabaco)
            bolsillo_final.append(q.dinero)
        return dano(actor, cantidad, autor)
    monkeypatch.setattr(p, "voz_persona", oir)
    monkeypatch.setattr(p, "herir_por_otro", herir)
    _minutos(p, 1)
    assert not q.muerto and 0 < q.salud < salud and (q, "dolor") in voces
    _minutos(p, 4)
    assert q.muerto and all(a is q and n > 0 and autor is None for a, n, autor in causas)
    assert p.j.stats == stats and p.j.dinero == dinero and p.j.puntos_busqueda == credito
    assert q.tr_bolsillo == {"dinero": 0, "objetos": [], "municion": 0}
    assert q.dinero == 0 and q.arma is None and q.tr_robo_tomado
    dinero_suelto = [o for o in p.objetos if o.tipo == "dinero"]
    armas = [o for o in p.objetos if o.tipo == "arma"]
    cosas = [o for o in p.objetos if o.tipo == "valor"]
    # El día anterior se pagaron cuidados y, si fuma, tabaco: solo queda ese dinero,
    # no se repone la cartera inicial ni se inventa un premio por morir.
    assert len(bolsillo_final) == 1 and 0 < bolsillo_final[0] < 37
    assert q.necesidades_compras == sum(precio > 0 for precio in pagos)
    assert [o.valor for o in dinero_suelto] == bolsillo_final
    assert [(o.arma, o.valor) for o in armas] == [("pistola", 7)]
    assert [o.item for o in cosas] == [ident, ident]
    objetos = list(p.objetos)
    _minutos(p, 20)
    p.herir_por_otro(q, 1000, None)
    assert p.objetos == objetos and p.j.stats == stats
    p.recoger(dinero_suelto[0])
    assert p.j.dinero == dinero + bolsillo_final[0]
    _minutos(p, 5)
    assert not any(o.tipo == "dinero" for o in p.objetos)


def test_jugador_sin_inmortal_tambien_agota_los_sesenta_minutos_y_solicita_continuacion(robot, monkeypatch):
    p = _base(robot, monkeypatch, False)
    _poner(p, "envejecimiento_instantaneo")
    c = C.cuerpo(p)
    _minutos(p, 55)
    assert c["agonia"]["restante"] == 5 and not c.get("muerto")
    salud = p.j.salud
    _minutos(p, 4.99)
    assert 0 < p.j.salud < salud and not c.get("muerto")
    assert not C.estado(p).get("muerte_pendiente")
    _minutos(p, .01)
    assert c["muerto"] and c["causa_muerte"] == "vejez"
    assert C.estado(p)["muerte_pendiente"] is True
    # La continuación es una transición separada del siguiente fotograma;
    # este callback no usa la muerte por disparo ni cobra una hospitalización.
    assert not p.transicion and p.app.partida is p and p.app.pila[-1] is p


def test_rapido_cuenta_pasajero_real_una_vez_sin_destruir_su_vehiculo(robot, monkeypatch):
    p = _base(robot, monkeypatch)
    q = _persona(p, "banda")
    v = p.crear_vehiculo("utilitario", *p.pos(), 0, None)
    v.pasajeros = [q]
    assert list(N.actores(p)).count(q) == 1
    _poner(p, "envejecimiento_instantaneo", "inmortal")
    _minutos(p, 10)
    assert C.cuerpo(p, q)["minutos_rapidos"] == 10
    _minutos(p, 50)
    assert q.muerto and C.cuerpo(p, q)["muerto"]
    assert not v.muerto and p.j.salud > 0


def test_guardado_real_retiene_id_edad_enfermedad_y_minutos_sin_doblar_ni_migrar_otro_cuerpo(robot, monkeypatch):
    p = _base(robot, monkeypatch, False)
    q = _persona(p)
    _poner(p, "envejecimiento_instantaneo", "inmortal")
    assert C.infectar(p, q, grave=False)
    _minutos(p, 23)
    c = copy.deepcopy(C.cuerpo(p, q))
    p = _volver_a_cargar(robot, p)
    q = next(q for q in p.personas if getattr(q, "ciclo_vida", {}).get("id") == c["id"])
    assert C.cuerpo(p, q) == c
    _minutos(p, 32)
    assert not q.muerto and C.cuerpo(p, q)["agonia"]["restante"] == 5
    p = _volver_a_cargar(robot, p)
    q = next(q for q in p.personas if getattr(q, "ciclo_vida", {}).get("id") == c["id"])
    _minutos(p, 5)
    assert q.muerto and C.cuerpo(p, q)["muerto"]
    p = _volver_a_cargar(robot, p)
    assert not any(getattr(q, "ciclo_vida", {}).get("id") == c["id"] for q in N.actores(p))
    viejo = copy.deepcopy(p.a_dict())
    viejo["jugador"].pop("ciclo_vida", None)
    viejo.pop("necesidades_npc", None)
    p.cargar_dict(viejo)
    assert not p.j.ciclo_vida
    p.cfg["vida_realista"] = True
    nuevo = C.estado(p)
    assert C.edad(p) == 30 and not nuevo["jugador"].get("enfermedad")
    assert nuevo["jugador"]["id"] != c["id"]


def test_rapido_apagado_pausa_el_mismo_cuerpo_y_agonia_incluso_al_guardar(robot, monkeypatch):
    p = _base(robot, monkeypatch, False)
    q = _persona(p)
    _poner(p, "envejecimiento_instantaneo", "inmortal")
    _minutos(p, 20)
    c = copy.deepcopy(C.cuerpo(p, q))
    p.truco_alternar("envejecimiento_instantaneo")
    _minutos(p, 90)
    assert C.cuerpo(p, q) == c
    p = _volver_a_cargar(robot, p)
    q = next(q for q in p.personas if getattr(q, "ciclo_vida", {}).get("id") == c["id"])
    assert C.cuerpo(p, q) == c and not p.truco("envejecimiento_instantaneo")
    _poner(p, "envejecimiento_instantaneo")
    _minutos(p, 37)
    assert C.cuerpo(p, q)["agonia"]["restante"] == 3 and not q.muerto
    p.truco_alternar("envejecimiento_instantaneo")
    antes = copy.deepcopy(C.cuerpo(p, q)), q.salud
    _minutos(p, 60)
    assert (C.cuerpo(p, q), q.salud) == antes
    p = _volver_a_cargar(robot, p)
    q = next(q for q in p.personas if getattr(q, "ciclo_vida", {}).get("id") == c["id"])
    _poner(p, "envejecimiento_instantaneo")
    _minutos(p, 3)
    assert q.muerto and C.cuerpo(p, q)["muerto"]


def test_persona_en_otro_mapa_envejece_y_muere_sin_resucitar_ni_generar_botin_remoto(robot, monkeypatch):
    p = _base(robot, monkeypatch)
    q = _persona(p)
    origen, pose = p.mundo.id, p.pos()
    ident = C.cuerpo(p, q)["id"]
    q.dinero = q.tr_bolsillo["dinero"] = 19
    otro = next(m for m in p.mapas.values() if m.id != origen and m.tipo != "mar")
    x, y = otro.punto_libre(otro.ancho / 2, otro.alto / 2)
    p.cambiar_mapa(otro.id, x, y)
    filas = p._necesidades_npc["mapas"][origen]
    fila = next(f for f in filas if f["cuerpo"].get("ciclo_vida", {}).get("id") == ident)
    c = fila["cuerpo"]["ciclo_vida"]
    edad = c["edad_dias"]
    p.pasar_horas(24)
    assert c["edad_dias"] == edad + 1
    c["limite_dias"] = c["edad_dias"] + 1
    p.pasar_horas(24)
    antes = list(p.objetos)
    _minutos(p, 5)
    assert c["muerto"] and fila["muerto"] and p.objetos == antes
    p = _volver_a_cargar(robot, p)
    p.cambiar_mapa(origen, *pose)
    assert not any(getattr(q, "ciclo_vida", {}).get("id") == ident for q in N.actores(p))


@pytest.mark.parametrize("modo", ["servidor", "pendiente", "amigos", "anfitrion"])
def test_ciclo_todos_los_modos_red_no_mutan_cuerpos_ni_lanzan_acciones(robot, monkeypatch, modo):
    p = _base(robot, monkeypatch)
    q = _persona(p)
    _poner(p, "envejecimiento_instantaneo", "inmortal")
    e = C.estado(p)
    antes = copy.deepcopy((e, C.cuerpo(p, q), p.j.dinero, p.j.puntos_busqueda))
    p.en_servidor = modo == "servidor"
    p.app.enlace = object() if modo == "pendiente" else None
    p.red = SimpleNamespace(conectado=True) if modo == "amigos" else None
    p.servidor = object() if modo == "anfitrion" else None
    try:
        C.paso(p, 100)
        C.dia(p)
        assert not C.infectar(p, q, grave=True)
        assert not C.provocar_brote(p, criminal=True)
        p.truco_hacer("plaga_instantanea")
        assert (e, C.cuerpo(p, q), p.j.dinero, p.j.puntos_busqueda) == antes
    finally:
        p.en_servidor, p.app.enlace, p.red, p.servidor = False, None, None, None


def test_inmunidad_cura_solo_enfermedad_inmortalidad_frena_vejez_sin_curacion_de_salud(robot, monkeypatch):
    p = _base(robot, monkeypatch)
    q = _persona(p)
    assert C.infectar(p, grave=True) and C.infectar(p, q, grave=True)
    _poner(p, "inmunidad_enfermedades", "sin_necesidades")
    salud = p.j.salud = 37
    _minutos(p, 1)
    assert not C.cuerpo(p)["enfermedad"] and C.cuerpo(p, q)["enfermedad"]
    assert p.j.salud == salud
    c = C.cuerpo(p)
    c["limite_dias"] = c["edad_dias"] + 1
    # La cura ya consumió un minuto. Llegar al próximo cambio de día deja
    # los cinco minutos terminales completos; otras pruebas cruzan el plazo.
    p.pasar_horas((1440 - p.reloj) / 60)
    assert p.reloj == 0 and c["agonia"]["causa"] == "vejez"
    assert c["agonia"]["restante"] == 5
    _minutos(p, 1)
    assert c["agonia"]["restante"] == 4 and p.j.salud < salud
    edad, salud = c["edad_dias"], p.j.salud
    _poner(p, "inmortal")
    _minutos(p, 1)
    assert not c.get("agonia") and p.j.salud == salud
    p.pasar_horas(24)
    assert c["edad_dias"] == edad and not c.get("muerto")
    assert C.cuerpo(p, q)["enfermedad"]["dias"] == 2


def test_enfermedad_ficticia_normal_se_cura_o_agota_salud_sin_credito_del_jugador(robot, monkeypatch):
    p = _base(robot, monkeypatch)
    leve, grave = _persona(p), _persona(p)
    assert C.infectar(p, leve) and C.infectar(p, grave, grave=True)
    assert not C.infectar(p, grave, grave=True)
    p.pasar_horas(14 * 24)
    assert not C.cuerpo(p, leve)["enfermedad"] and not leve.muerto
    assert C.cuerpo(p, grave)["agonia"]["causa"] == "enfermedad"
    credito = p.j.stats.get("enemigos", 0), p.j.puntos_busqueda
    _minutos(p, 5)
    assert grave.muerto and not leve.muerto
    assert (p.j.stats.get("enemigos", 0), p.j.puntos_busqueda) == credito
    assert getattr(grave, "_causa_baja_jugador", None) is False


def test_plaga_instantanea_accion_real_respeta_permiso_y_no_inventa_delito(robot, monkeypatch):
    p = _base(robot, monkeypatch, False)
    q = _persona(p)
    antes = p.j.dinero, p.j.puntos_busqueda
    p.cfg["permitir_trucos"] = False
    p.truco_hacer("plaga_instantanea")
    assert not C.cuerpo(p, q)["enfermedad"] and not p.j.ciclo_vida.get("brote")
    p.cfg["permitir_trucos"] = True
    _poner(p, "inmunidad_enfermedades")
    usos = p.tru()["usos"]
    texto = p.truco_hacer("plaga_instantanea")
    assert "Plaga ficticia" in texto and p.tru()["usos"] == usos + 1
    assert C.cuerpo(p, q)["enfermedad"]["origen"] == "truco"
    assert not C.cuerpo(p)["enfermedad"] and C.estado(p)["brote"]["origen"] == "truco"
    assert (p.j.dinero, p.j.puntos_busqueda) == antes


def test_plaga_delictiva_cobra_solo_accion_real_y_npc_no_culpa_al_jugador(robot, monkeypatch):
    p = _base(robot, monkeypatch)
    p.j.dinero = 12000
    assert not C.provocar_brote(p, criminal=True) and p.j.dinero == 12000
    p.cfg["brotes_delictivos"] = True
    assert C.provocar_brote(p, criminal=True)
    assert p.j.dinero == 7000 and p.j.puntos_busqueda == 0
    assert C.estado(p)["brote"]["origen"] == "delictivo"
    q = _persona(p, "policia")
    assert C.provocar_brote(p, criminal=True)
    assert p.j.dinero == 2000 and p.j.puntos_busqueda > 0
    despues = p.j.dinero, p.j.puntos_busqueda
    assert not C.provocar_brote(p, criminal=True)
    assert (p.j.dinero, p.j.puntos_busqueda) == despues
    autor = _persona(p, "banda")
    assert C.provocar_brote(p, autor, criminal=True)
    assert autor.plaga_criminal and not getattr(autor, "provocado", False)
    assert (p.j.dinero, p.j.puntos_busqueda) == despues
    assert C.estado(p)["brote"]["autor"] == C.cuerpo(p, autor)["id"]


def test_testigo_real_necesita_vision_y_altura_de_su_vehiculo_no_solo_cercania(robot, monkeypatch):
    from juego import mundo as M
    p = _base(robot, monkeypatch)
    q = _persona(p, "policia")
    i, j = next((i, j) for i in range(p.mundo.NX - 1) for j in range(p.mundo.NY - 1)
                if p.mundo.superficie((i + .5) * M.B, (j + .5) * M.B) == "pared")
    p.j.x, p.j.y = i * M.B + 8, j * M.B + 25
    q.x, q.y = i * M.B + 25, j * M.B + 8
    assert p.mundo.transitable(*p.pos()) and p.mundo.transitable(q.x, q.y)
    assert q.dist(*p.pos()) < 30 and not p._linea_libre(*p.pos(), q.x, q.y)
    assert C.testigos_brote(p) == []
    q.x, q.y = p.pos()
    assert C.testigos_brote(p) == [q]
    l = next(l for l in p.mundo.lugares.values() if l.tipo in ("comida", "bar"))
    q.necesidades_lugar, q.necesidades_mapa = l.id, l.mapa
    assert N.oculto(p, q) and C.testigos_brote(p) == []
    q.necesidades_lugar = q.necesidades_mapa = None
    p.app.vuelo_en_pruebas, p.cfg["vuelo_real"] = True, True
    v = p.crear_vehiculo("helicoptero", *p.pos(), 0, None)
    v.fase, v.alt, v.pasajeros = "vuelo", 100.0, [q]
    assert C.testigos_brote(p) == []     # el observador está en el helicóptero
    v.pasajeros = []
    p._subir(v, False)
    v.fase, v.alt = "vuelo", 100.0
    assert p.vuelo_alt() == 100 and C.testigos_brote(p) == []
    v.fase, v.alt = "tierra", 0.0
    assert C.testigos_brote(p) == [q]


def test_dormir_cruzando_umbral_natural_cuenta_agonia_despues_de_medianoche(robot, monkeypatch):
    p = _base(robot, monkeypatch)
    q = _persona(p)
    c = C.cuerpo(p, q)
    c["limite_dias"] = c["edad_dias"] + 1
    p.pasar_horas(24 + 4 / 60, dormir=True)
    assert p.dia == 2 and p.reloj == pytest.approx(4)
    assert not q.muerto and c["agonia"]["restante"] == pytest.approx(1)
    p.pasar_horas(1 / 60, dormir=True)
    assert q.muerto and c["muerto"] and p.reloj == pytest.approx(5)


@pytest.mark.parametrize("origen", ["jugador", "npc", "natural"])
def test_enfermedad_terminal_del_jefe_guarda_causa_real_y_no_regala_herencia_al_envenenador(robot, monkeypatch, origen):
    from juego import sucesion_laboral as S
    from pruebas.test_sucesion_laboral import _empleado
    p, lugar, jefe = _empleado(robot)
    p.cfg["vida_realista"] = p.cfg["brotes_delictivos"] = True
    p.cfg["brotes_ficticios"] = False
    p.reloj, p.j.dinero = 0, 10000
    autor = _persona(p, "banda") if origen == "npc" else None
    # Forzar solo el sorteo del brote, conservando su acción y causalidad reales.
    with monkeypatch.context() as m:
        m.setattr(C.random, "random", lambda: 0.0)
        assert C.provocar_brote(p, autor, criminal=origen != "natural")
    monkeypatch.setattr(C.random, "random", lambda: 1.0)
    enfermedad = C.cuerpo(p, jefe)["enfermedad"]
    assert enfermedad["grave"] and enfermedad["causa_jugador"] is (origen == "jugador")
    # La duración completa de 14 días se comprueba arriba. Aquí se guarda la
    # misma enfermedad ya próxima al final para aislar el contrato aún vigente.
    enfermedad["dias"] = 13
    ident = jefe._sucesion_jefe
    p = _volver_a_cargar(robot, p)
    jefe = next(q for q in p.personas if getattr(q, "_sucesion_jefe", None) == ident)
    assert C.cuerpo(p, jefe)["enfermedad"] == enfermedad
    p.pasar_horas(24)
    assert C.cuerpo(p, jefe)["agonia"]["causa"] == "enfermedad" and not jefe.muerto
    _minutos(p, 5)
    registro = S.estados(p)[lugar.id]
    assert jefe.muerto and registro["causa_jugador"] is (origen == "jugador")
    opciones = S.opciones_lugar(p, p.lugares[lugar.id])
    assert opciones and opciones[0].texto.startswith("Robar" if origen == "jugador" else "Heredar")
    assert p.j.stats.get("enemigos", 0) == 0


def test_recinto_envejece_cuerpos_dentro_fuera_y_pasajero_una_vez_con_botin_separado(robot, monkeypatch):
    from juego import combate_interiores as CI
    p = _base(robot, monkeypatch, False)
    p.vehiculos = []
    l = p.lugares["bar_puerto"]
    p.j.x, p.j.y = l.x, l.y
    dentro, fuera, pasajero = [_persona(p) for _ in range(3)]
    dentro.necesidades_lugar, dentro.necesidades_mapa = l.id, l.mapa
    fuera.x, fuera.y = l.x + 20, l.y
    v = p.crear_vehiculo("utilitario", l.x + 30, l.y, 0, None)
    v.pasajeros = [pasajero]
    for q, euros in zip((dentro, fuera, pasajero), (11, 17, 23)):
        q.dinero = q.tr_bolsillo["dinero"] = euros
        C.cuerpo(p, q)["minutos_rapidos"] = 54.9
    _poner(p, "envejecimiento_instantaneo", "inmortal", "velocidad_mundo")
    p.tru()["velocidad"] = 0
    objetos_calle, pose = p.objetos, p.pos()
    assert CI.abrir(p, l)
    escena = p.app.pila[-1]
    assert escena.gente == [dentro]
    antes = [copy.deepcopy(C.cuerpo(p, q)) for q in (dentro, fuera, pasajero)]
    robot.frames(8, dt=.05)
    assert [C.cuerpo(p, q) for q in (dentro, fuera, pasajero)] == antes
    p.tru()["velocidad"] = 100
    robot.frames(8, dt=.05)
    for q in (dentro, fuera, pasajero):
        assert C.cuerpo(p, q)["agonia"]["restante"] == pytest.approx(4.9)
        assert 0 < q.salud < 80
    with escena.contexto():
        p.pasar_horas(5 / 60)
    assert all(q.muerto and C.cuerpo(p, q)["muerto"] for q in (dentro, fuera, pasajero))
    assert [o.valor for o in escena.objetos if o.tipo == "dinero"] == [11]
    assert sorted(o.valor for o in objetos_calle if o.tipo == "dinero") == [17, 23]
    assert not v.muerto and p.j.salud > 0 and p.pos() == pose
    p.app.cerrar(escena)
    assert not getattr(p, "_combate_interior", None) and p.objetos is objetos_calle
    assert CI.abrir(p, l)
    assert [o.valor for o in p.app.pila[-1].objetos if o.tipo == "dinero"] == [11]


def _diagnostico_botin_fuera(p, antes, ident):
    """Datos del lugar y del botín, solo si falla la comprobación."""
    def objeto(o):
        return {k: getattr(o, k, None) for k in ("tipo", "nombre", "valor", "arma", "item", "x", "y")}
    return {"mapa": p.mundo.id, "objetivo": ident,
            "nuevos": [objeto(o) for o in p.objetos if o not in antes],
            "actores": [(q.nombre, q.muerto, getattr(q, "ciclo_vida", {}).get("id")) for q in p.personas],
            "pendientes": copy.deepcopy(p.j.ciclo_vida.get("botin_pendiente", {}))}


def test_social_canonico_guarda_edad_y_muerte_fuera_del_mapa_sin_resucitar_avatar(robot, monkeypatch):
    import json
    from juego import familia_cuidados as F
    p = _base(robot, monkeypatch)
    q = _persona(p)
    pid = p.dato_adulto("personas")[0]["id"]
    q._vida_social_id = pid
    previo = q.ciclo_vida
    previo["edad_dias"] = 64 * C.ANIO
    assert C.cuerpo(p, q) is previo
    r = C.social(p, pid)
    assert r["cuerpo"] is previo and C.edad(p, q) == 64
    q.dinero = q.tr_bolsillo["dinero"] = 29
    q.arma, q.tr_bolsillo["municion"] = "pistola", 7
    ident, origen, pose = previo["id"], p.mundo.id, p.pos()
    # Los recintos se guardan en su puerta exterior; hace falta otra ciudad
    # real para que el avatar siga ausente después de recargar.
    otro = next(m for m in p.mapas.values() if m.id != origen and m.tipo == "ciudad")
    p.cambiar_mapa(otro.id, *otro.punto_libre(otro.ancho / 2, otro.alto / 2))
    assert p.mundo.id == otro.id != origen
    datos = json.loads(json.dumps(p.a_dict()))
    assert datos["jugador"]["mapa"] == otro.id
    p.app.empezar_partida(datos)
    p = robot.p
    assert p.mundo.id == otro.id != origen
    assert not any(getattr(actor, "ciclo_vida", {}).get("id") == ident for actor in N.actores(p))
    r = C.social(p, pid)
    r["cuerpo"]["limite_dias"] = r["cuerpo"]["edad_dias"] + 1
    antes = list(p.objetos)
    p.pasar_horas(24 + 5 / 60)
    assert r["muerto"] and r["cuerpo"]["muerto"] and not F.social_vivo(p, pid)
    assert p.objetos == antes, _diagnostico_botin_fuera(p, antes, ident)
    pendiente = C.estado(p)["botin_pendiente"][ident]
    assert pendiente["mapa"] == origen and pendiente["contenido"]["dinero"] == 29
    assert pendiente["contenido"]["arma"] == "pistola" and pendiente["contenido"]["municion"] == 7
    p = _volver_a_cargar(robot, p)
    p.cambiar_mapa(origen, *pose)
    assert not any(getattr(actor, "ciclo_vida", {}).get("id") == ident for actor in N.actores(p))
    assert [o.valor for o in p.objetos if o.tipo == "dinero" and o.valor == 29] == [29]
    assert [(o.arma, o.valor) for o in p.objetos if o.tipo == "arma" and o.arma == "pistola"] == [("pistola", 7)]
    assert ident not in C.estado(p)["botin_pendiente"]
    objetos = list(p.objetos)
    N.restaurar(p)
    C.soltar_pendientes(p)
    assert p.objetos == objetos and not F.social_vivo(p, pid)


@pytest.mark.parametrize("jugador", [False, True])
def test_muerte_violenta_del_avatar_cierra_su_identidad_social_y_no_repite_botin(robot, monkeypatch, jugador):
    from juego import familia_cuidados as F
    p = _base(robot, monkeypatch)
    q = _persona(p)
    pid = p.dato_adulto("personas")[0]["id"]
    q._vida_social_id = pid
    cuerpo = C.cuerpo(p, q)
    if jugador:
        p.danar_persona(q, 1000)
    else:
        p.herir_por_otro(q, 1000, None)
    assert q.muerto and cuerpo["muerto"] and cuerpo["causa_jugador"] is jugador
    assert C.social(p, pid)["muerto"] and not F.social_vivo(p, pid)
    objetos = list(p.objetos)
    C.baja(p, q, jugador)
    assert p.objetos == objetos
    ident = cuerpo["id"]
    p = _volver_a_cargar(robot, p)
    assert not F.social_vivo(p, pid)
    assert not any(getattr(actor, "ciclo_vida", {}).get("id") == ident for actor in N.actores(p))


@pytest.mark.parametrize("jugador", [False, True])
def test_jefe_y_trabajadores_fuera_del_mapa_mueren_con_causa_y_bolsillo_en_su_sucursal(robot, monkeypatch, jugador):
    from juego import combate_interiores as CI, sucesion_laboral as S
    from pruebas.test_sucesion_laboral import _empleado
    p, l, jefe = _empleado(robot)
    p.cfg["vida_realista"] = True
    p.cfg["brotes_ficticios"] = p.cfg["brotes_delictivos"] = False
    monkeypatch.setattr(C.random, "random", lambda: 1.)
    p.reloj = 0
    jefe.dinero = 31
    jefe.tr_bolsillo = {"dinero": 31, "objetos": [], "municion": 0}
    assert C.infectar(p, jefe, grave=True, causa_jugador=jugador)
    c = C.cuerpo(p, jefe)
    c["enfermedad"]["dias"] = 13
    empleo = p.j.contrato["sucesion_contrato"]
    empleado = next(q for q, f in p._sucesion_empleados.items() if f["lugar"] == l.id)
    obrero = C.cuerpo(p, empleado)
    obrero["limite_dias"] = obrero["edad_dias"] + 1
    ident, origen = c["id"], p.mundo.id
    otro = next(m for m in p.mapas.values() if m.id != origen and m.tipo == "ciudad")
    p.cambiar_mapa(otro.id, *otro.punto_libre(otro.ancho / 2, otro.alto / 2))
    assert p.mundo.id == otro.id != origen
    datos = copy.deepcopy(p.a_dict())
    assert datos["jugador"]["mapa"] == otro.id
    p.app.empezar_partida(datos)
    p = robot.p
    assert p.mundo.id == otro.id != origen and not getattr(p, "_sucesion_actores", {})
    antes = list(p.objetos)
    p.pasar_horas(24 + 5 / 60)
    e = S.estados(p)[l.id]
    assert e["muerto"] and e["causa_jugador"] is jugador and e["beneficiario"] == empleo
    assert any(f.get("muerto") for f in e["empleados"])
    assert p.objetos == antes and not getattr(p, "_sucesion_actores", {}), _diagnostico_botin_fuera(p, antes, ident)
    assert C.estado(p)["botin_pendiente"][ident]["lugar"] == l.id
    p.cambiar_mapa(origen, l.x, l.y)
    assert not any(getattr(q, "_sucesion_jefe", None) == e["id"] for q in p.personas)
    opciones = S.opciones_lugar(p, p.lugares[l.id])
    assert opciones[0].texto.startswith("Robar" if jugador else "Heredar")
    assert CI.abrir(p, p.lugares[l.id])
    escena = p.app.pila[-1]
    with escena.contexto():
        assert [o.valor for o in p.objetos if o.tipo == "dinero"] == [31]
    assert ident not in C.estado(p)["botin_pendiente"]
    p.app.cerrar(escena)
    assert S.adquirir(p, p.lugares[l.id], robar=jugador)
    assert not S.adquirir(p, p.lugares[l.id], robar=jugador)


def test_muerte_natural_jugador_dentro_cierra_recinto_y_continua_en_hospital(robot, monkeypatch):
    from juego import combate_interiores as CI, herencia_personaje as H
    from juego.menus import Dialogo
    from pruebas.test_herencia_personaje import archivos
    p = _base(robot, monkeypatch)
    p.cfg[H.PREFERENCIAS] = {}
    l = p.lugares["bar_puerto"]
    p.j.x, p.j.y = l.x, l.y
    p.j.dinero, p.j.banco = 777, 999
    c = C.cuerpo(p)
    ident = c["id"]
    C._terminal(c, "vejez")
    c["agonia"]["restante"] = .01
    antes = archivos()
    coste = min(p.j.dinero, p.precio("hospital_urgencias", 150))
    assert CI.abrir(p, l)
    escena = p.app.pila[-1]
    robot.frames(1, dt=.05)
    assert escena.terminada and not getattr(p, "_combate_interior", None)
    assert c["muerto"] and C.cuerpo(p)["id"] != ident and C.edad(p) == 18
    assert isinstance(p.app.pila[-1], Dialogo)
    assert p.j.dinero == 777 - coste and p.j.banco == 999 and p.app.partida is p
    assert archivos() == antes and p.j.stats["muertes"] == 1
    robot.saltar_dialogos()
    robot.frames(4, dt=.05)
    assert archivos() == antes and not p.transicion and p.j.stats["muertes"] == 1

def test_testigo_plaga_incapacitado_o_humo_no_ve_a_jugador_inmune(robot, monkeypatch):
    from juego import equipo_especial as E
    p = _base(robot, monkeypatch)
    q = _persona(p, "policia")
    assert C.testigos_brote(p) == [q]
    _poner(p, "inmunidad_equipo_especial")
    p._estallar({"arma": "especial_aturdidora", "x": q.x, "y": q.y, "z": 0,
                 "radio": 8, "dano": 0, "jugador": False})
    assert E.incapacitado(p, q) and not E.incapacitado(p, p.j)
    assert C.testigos_brote(p) == []
    E.paso(p, 8)
    assert C.testigos_brote(p) == [q]
    p._estallar({"arma": "especial_humo", "x": q.x, "y": q.y, "z": 0,
                 "radio": 8, "dano": 0, "jugador": False})
    assert E.vision(p, p.j, q) and not E.vision(p, q, p.j)
    assert C.testigos_brote(p) == []
    E.paso(p, 20)
    assert C.testigos_brote(p) == [q]


def test_espera_larga_intercala_cuidado_real_y_no_termina_comida_despues_de_morir(robot, monkeypatch):
    from pruebas.test_necesidades_npc import _restaurante
    p = _base(robot, monkeypatch)
    l = _restaurante(p)
    q = _persona(p, "banda")
    q.x, q.y = l.x, l.y
    q.hambre, q.dinero = 90, 100
    q.tr_bolsillo["dinero"] = 100
    assert N.persona(p, q, .05)
    a = q.necesidades_npc
    assert a["fase"] == "cuidado" and a["pagado"] > 0 and a["restante"] > .5
    coste, demora = a["pagado"], a["restante"]
    c = C.cuerpo(p, q)
    C._terminal(c, "vejez")
    c["agonia"]["restante"] = .5
    avanzar, terminar = N.avanzar, N._terminar
    tramos, terminados = [], []
    def observar(partida, minutos, catchup=False):
        tramos.append((minutos, q.muerto))
        return avanzar(partida, minutos, catchup=catchup)
    def final(partida, actor):
        terminados.append(actor)
        return terminar(partida, actor)
    monkeypatch.setattr(N, "avanzar", observar)
    monkeypatch.setattr(N, "_terminar", final)
    p.pasar_horas(1)
    assert tramos[0] == (.5, False) and all(muerto for _, muerto in tramos[1:])
    assert sum(minutos for minutos, _ in tramos) == pytest.approx(60)
    assert q.muerto and q not in terminados and a["restante"] == pytest.approx(demora - .5)
    assert q.hambre >= 90 and q.necesidades_compras == 1
    assert C.estado(p)["botin_pendiente"][c["id"]]["contenido"]["dinero"] == 100 - coste


def test_muerte_jugador_interrumpe_espera_larga_sin_cobrar_tiempo_posterior(robot, monkeypatch):
    p = _base(robot, monkeypatch)
    c = C.cuerpo(p)
    C._terminal(c, "vejez")
    c["agonia"]["restante"] = .5
    recreo, intervalos = p.rec_pasar_horas, []
    def registrar(horas):
        intervalos.append(horas)
        return recreo(horas)
    monkeypatch.setattr(p, "rec_pasar_horas", registrar)
    p.pasar_horas(8)
    assert c["muerto"] and C.estado(p)["muerte_pendiente"]
    assert p.dia == 1 and p.reloj == pytest.approx(.5)
    assert intervalos == [pytest.approx(.5 / 60)]


def test_cero_por_ciento_pausa_fotogramas_pero_espera_elegida_avanza_reloj_y_vida(robot, monkeypatch):
    p = _base(robot, monkeypatch)
    q = _persona(p)
    _poner(p, "envejecimiento_instantaneo", "inmortal", "velocidad_mundo")
    p.tru()["velocidad"] = 0
    c, j = C.cuerpo(p, q), C.cuerpo(p)
    p.sis.salud_social.estado(q)
    antes = copy.deepcopy((c, j, p.reloj, q.salud))
    robot.frames(40, dt=.05)
    assert (c, j, p.reloj, q.salud) == antes
    p.pasar_horas(55 / 60, dormir=True)
    assert p.reloj == pytest.approx(55) and c["minutos_rapidos"] == 55
    assert c["agonia"]["restante"] == 5 and not q.muerto
    robot.frames(20, dt=.05)
    assert p.reloj == pytest.approx(55) and c["agonia"]["restante"] == 5
    p.pasar_horas(5 / 60)
    assert p.reloj == pytest.approx(60) and q.muerto and c["muerto"]
    assert not j["muerto"] and p.tru()["velocidad"] == 0


@pytest.mark.parametrize("precio", [5000, 7300])
def test_plaga_delictiva_confirma_y_cobra_tarifa_real_sin_saltar_guardas(robot, monkeypatch, precio):
    import pygame
    from juego.menus import Menu
    p = _base(robot, monkeypatch)
    p.cfg["brotes_delictivos"] = True
    p.datos = dict(p.datos, tarifas=copy.deepcopy(p.datos["tarifas"]))
    tarifa = next(t for t in p.datos["tarifas"] if t["id"] == "plaga_delictiva")
    assert tarifa["precio"] == 5000
    tarifa["precio"] = precio
    p.j.dinero = precio + 17
    C.menu(p)
    principal = p.app.pila[-1]
    assert isinstance(principal, Menu)

    def confirmar():
        principal.i = next(i for i, o in enumerate(principal.opciones) if o.texto.startswith("Provocar una plaga ficticia:"))
        assert principal.opciones[principal.i].texto == f"Provocar una plaga ficticia: {precio} euros"
        robot.tecla(pygame.K_RETURN)
        m = p.app.pila[-1]
        assert isinstance(m, Menu) and m is not principal
        assert m.titulo == f"Provocar una plaga ficticia cuesta {precio} euros y puede perjudicar a toda la población. ¿Continuar?"
        assert [o.texto for o in m.opciones] == ["Sí", "No"]
        return m

    m = confirmar()
    m.i = 1
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is principal and p.j.dinero == precio + 17 and not C.estado(p).get("brote")
    confirmar()
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is principal and p.j.dinero == precio + 17 and not C.estado(p).get("brote")
    p.j.dinero = precio - 1
    confirmar()
    robot.tecla(pygame.K_RETURN)
    assert p.j.dinero == precio - 1 and not C.estado(p).get("brote")
    cuerpo = C.cuerpo(p)
    edad = cuerpo["edad_dias"]
    cuerpo["edad_dias"] = 17 * C.ANIO
    p.j.dinero = precio + 17
    confirmar()
    robot.tecla(pygame.K_RETURN)
    assert p.j.dinero == precio + 17 and not C.estado(p).get("brote")
    cuerpo["edad_dias"] = edad
    confirmar()
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is principal and p.j.dinero == 17
    assert C.estado(p)["brote"]["origen"] == "delictivo"
    assert C.estado(p)["brote"]["causa_jugador"] is True


@pytest.mark.parametrize("precio", [250, 375])
def test_hospital_muestra_y_cobra_tarifa_real_de_fiebre_sin_cobrar_otra_vez(robot, monkeypatch, precio):
    import pygame
    from juego import menus_juego
    from juego.menus import Menu
    p = _base(robot, monkeypatch)
    p.datos = dict(p.datos, tarifas=copy.deepcopy(p.datos["tarifas"]))
    tarifa = next(t for t in p.datos["tarifas"] if t["id"] == "fiebre_brava_tratamiento")
    assert tarifa["precio"] == 250
    tarifa["precio"] = precio
    C.cuerpo(p)["edad_dias"] = 53 * C.ANIO
    cuerpo = C.cuerpo(p)["id"]
    assert C.infectar(p, grave=True)
    enfermedad = copy.deepcopy(C.cuerpo(p)["enfermedad"])
    p.j.salud, p.j.dinero = 43, precio - 1
    l = p.lugares["hospital"]
    p.teletransportar(l.x, l.y)
    menus_juego.lugar(p, l)
    m = p.app.pila[-1]
    assert isinstance(m, Menu)
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith("Tratar la fiebre brava:"))
    assert m.opciones[m.i].texto == f"Tratar la fiebre brava: {precio} euros"
    robot.tecla(pygame.K_RETURN)
    assert p.j.dinero == precio - 1 and C.cuerpo(p)["enfermedad"] == enfermedad and p.j.salud == 43
    p.j.dinero = precio + 17
    robot.tecla(pygame.K_RETURN)
    assert p.j.dinero == 17 and not C.cuerpo(p)["enfermedad"] and p.j.salud == 43
    robot.tecla(pygame.K_RETURN)
    assert p.j.dinero == 17 and not C.cuerpo(p)["enfermedad"] and p.j.salud == 43
    assert C.cuerpo(p)["id"] == cuerpo and C.edad(p) == 53
    assert p.sis.doble_jugador.actor is None


@pytest.mark.parametrize("modo", ["recuperar", "avisar", "no"])
def test_reglas_de_edad_y_brotes_viajan_con_la_partida(robot, monkeypatch, modo):
    from juego import menus_juego, opciones_dep
    p = _base(robot, monkeypatch, realista=False)
    app = robot.app
    guardadas = dict(velocidad_edad=12.0, brotes_ficticios=True, brotes_delictivos=True)
    actuales = dict(velocidad_edad=1.0, brotes_ficticios=False, brotes_delictivos=False)
    for clave, valor in guardadas.items():
        app.cfg[clave] = valor
    assert menus_juego.escribir_ranura(p, "1")
    datos = menus_juego.leer_ranura("1")
    assert {k: datos["opciones_juego"][k] for k in guardadas} == guardadas
    assert not any(k.startswith("truco_") for k in datos["opciones_juego"])
    for clave, valor in actuales.items():
        app.cfg[clave] = valor
    app.cfg["opciones_partida"] = modo
    assert menus_juego.cargar(app, "1")
    esperado = guardadas if modo == "recuperar" else actuales
    assert {k: app.cfg[k] for k in guardadas} == esperado
    assert {k: app.partida.opciones_guardadas[k] for k in guardadas} == guardadas
    if modo != "recuperar":
        assert set(opciones_dep.poner(app, app.partida.opciones_guardadas)) == set(guardadas)
        assert {k: app.cfg[k] for k in guardadas} == guardadas
