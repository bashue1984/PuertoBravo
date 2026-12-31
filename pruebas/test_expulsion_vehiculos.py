"""El conductor es una persona, no una copia ni una detención automática."""
import pytest

from juego import estacionamiento, estres_personas, expulsion_vehiculos as EV, justicia_npc as J
from juego import policia_personal as PP, vehiculos_inventario as VI
from juego import trucos_policia as TP
from juego import vehiculos_delincuentes as VD
from juego import vehiculos_delincuentes_policia as VDP
from pruebas.test_180_policia import _buscado, _en_coche
from pruebas.test_182_trucos import _poner
from pruebas.test_184_caos import _coche
from pruebas.test_cheats_justicia_npc import _base, _actor
from pruebas.test_cheats_policia import _rebelde
from pruebas.test_rutinas_vehiculos import preparar


def _cerca(p, v, tipo):
    q = _actor(p, tipo)
    q.x, q.y = v.x + .5, v.y
    q.activo = True
    if tipo == "enemigo":
        q.estado, q.hostil = "ataca", True
    return q


def _conductor(p, tipo="civil", modelo="sedan"):
    v = _coche(p, ia="trafico", modelo=modelo)
    assert v.modelo["id"] == modelo
    q = _cerca(p, v, tipo)
    p.personas.remove(q)
    v.conductor, v.pasajeros, q.veh = q, [q], v
    return v, q


def _ladron(p, v):
    q = _cerca(p, v, "civil")
    q.estado, q.hostil = "quieto", False
    p.cfg["sucesos"] = p.cfg["caos_peatones"] = True
    estres_personas.estado(p, q)["actitud_delito"] = "disfruta"
    return q


def test_dos_agentes_no_heredan_el_tiempo_del_coche_ni_de_los_pasos(robot, monkeypatch):
    p = _base(robot)
    v = _en_coche(p)
    _buscado(p, 1)
    agentes = [_cerca(p, v, "policia") for _ in range(2)]
    for a in agentes:
        a.t_arresto = 1.59
    llamadas = []
    monkeypatch.setattr(p, "detener", lambda: llamadas.append(True))
    p.actualizar_personas(2.)
    assert p.j.veh is None and v in p.vehiculos and not llamadas
    assert all(a.t_arresto == 0 for a in agentes)
    for a in agentes:
        a.x, a.y = p.pos()
    for _ in range(12):
        p.j.y += .05
        p.actualizar_personas(.25)
    assert not llamadas
    for _ in range(6):
        p.actualizar_personas(.25)
    assert not llamadas
    p.actualizar_personas(.25)
    assert llamadas == [True]


def test_policia_respeta_estrellas_y_no_detienen(robot):
    p = _base(robot)
    v = _en_coche(p)
    a = _cerca(p, v, "policia")
    p.actualizar_personas(.1)
    assert p.j.veh is v
    p.cfg["permitir_trucos"] = True
    _poner(p, "no_detienen")
    _buscado(p, 1)
    p.actualizar_personas(.1)
    assert p.j.veh is None
    a.x, a.y = p.pos()
    p.actualizar_personas(2.)
    assert not p.j.estrellas and not p.j.stats["detenciones"]


def test_pacifico_avisa_antes_de_sacar_y_no_esposa_al_abrir(robot):
    p = _base(robot)
    v = _en_coche(p)
    v.ventanillas = True
    a = _cerca(p, v, "policia")
    PP.marcar(p, a)
    _buscado(p, 2)
    p.actualizar_personas(19.)
    assert p.j.veh is v and a.pacifico_espera == 19.
    p.actualizar_personas(1.)
    assert p.j.veh is None and not a.hostil and not p.j.stats["detenciones"]


def test_golpe_el_agente_saca_antes_de_poner_las_esposas(robot):
    p = _base(robot)
    v = _en_coche(p)
    _buscado(p, 2)
    a = _cerca(p, v, "policia")
    p._pd_empezar(None)
    assert p.pd_activo()
    a.t_arresto = 1.59
    p.actualizar_personas(.2)
    assert p.j.veh is None and not a.t_arresto and p.pd_activo()
    assert not p.j.stats["detenciones"] and not p.transicion


@pytest.mark.parametrize("caso", ["sin_policia", "sin_busqueda", "sin_estrellas"])
def test_sin_persecucion_no_se_abre_la_puerta(robot, caso):
    p = _base(robot)
    v = _en_coche(p)
    _cerca(p, v, "policia")
    if caso != "sin_estrellas":
        _buscado(p, 1)
    if caso == "sin_busqueda":
        p.cfg["permitir_trucos"] = True
        _poner(p, "sin_busqueda")
    if caso == "sin_policia":
        p.cfg["sin_policia"] = True
    p.actualizar_personas(.1)
    assert p.j.veh is v


def test_el_enemigo_saca_pero_no_roba_un_vehiculo_de_inventario(robot):
    p = _base(robot)
    v = _en_coche(p)
    v.vehiculo_inventario = "sedan"
    q = _cerca(p, v, "enemigo")
    p.actualizar_personas(.1)
    assert p.j.veh is None and v not in p.vehiculos and q in p.personas
    assert VI.registros(p)["sedan"]["modelo"] == "sedan" and not p.j.estrellas


@pytest.mark.parametrize("caso", ["rapido", "vuelo", "lejos", "nucleo", "aliado", "parado", "red", "herido"])
def test_limites_de_la_puerta(robot, caso):
    p = _base(robot)
    v = _en_coche(p)
    q = _cerca(p, v, "enemigo")
    if caso == "rapido":
        v.vel = -10.
    elif caso == "vuelo":
        v.alt = 30.
    elif caso == "lejos":
        q.x += 7.
    elif caso == "nucleo":
        q.ficha = {"confianza": 100}
        q.hostil = False
        assert p.sis.nucleo.agregar(q)
        q.hostil = True
    elif caso == "aliado":
        q.de_banda = True
    elif caso == "red":
        v.tr_id = 15
    elif caso == "herido":
        q.ko = 4.
    p.actualizar_personas(0. if caso == "parado" else .1)
    assert p.j.veh is v


def test_policia_contra_conductor_buscado_respeta_al_pasajero(robot):
    p = _base(robot)
    v, otro = _conductor(p)
    pasajero = _cerca(p, v, "civil")
    p.personas.remove(pasajero)
    v.pasajeros.append(pasajero)
    pasajero.veh = v
    _cerca(p, v, "policia")
    p.actualizar_personas(.1)
    assert v.conductor is otro
    assert J.registrar(p, otro, p.j, testigo=True, evento="golpe")
    p.actualizar_personas(.3)
    assert not v.ocupado and v.conductor is None and otro.veh is None
    assert v.pasajeros == [pasajero] and pasajero.veh is v and pasajero not in p.personas
    assert p.personas.count(otro) == 1 and J.denunciado(p, otro) and not p.j.estrellas


@pytest.mark.parametrize("jugador", [False, True])
def test_hurto_cambia_de_manos_sin_duplicar_ni_inculpar_al_jugador(robot, jugador):
    p = _base(robot)
    v, otro = (_en_coche(p), p.j) if jugador else _conductor(p)
    q = _ladron(p, v)
    p.actualizar_personas(.1)
    assert v.conductor is q and v.pasajeros == [q] and v.ocupado
    assert q.veh is v and q not in p.personas and otro.veh is None
    assert p.personas.count(otro) == (0 if jugador else 1)
    assert not p.j.estrellas and J.denunciado(p, q)


def test_el_ladron_no_desplaza_a_un_miembro_del_nucleo(robot):
    p = _base(robot)
    v = _coche(p, ia="trafico")
    q = _cerca(p, v, "civil")
    q.ficha = {"confianza": 100}
    assert p.sis.nucleo.agregar(q)
    p.personas.remove(q)
    v.conductor, v.pasajeros, q.veh = q, [q], v
    ladron = _ladron(p, v)
    p.actualizar_personas(.1)
    assert v.conductor is q and v.pasajeros == [q] and q.veh is v
    assert ladron in p.personas and not J.denunciado(p, ladron)


def test_propietario_recupera_solo_su_coche_robado(robot):
    p, _, s, r, q, v = preparar(robot)
    v.cerrado = False
    p._subir(v, True)
    q.x, q.y = v.x, v.y
    EV.paso(p, .1, True)
    assert p.j.veh is None and not v.robado and not v.propio
    assert s.propietario(v) is r and p.personas.count(q) == 1 and not J.denunciado(p, q)


def test_enemigo_se_defiende_de_otro_conductor_sin_acusar_al_jugador(robot):
    p = _base(robot)
    v, otro = _conductor(p, "banda")
    q = _cerca(p, v, "enemigo")
    assert J.registrar(p, otro, q, testigo=True, evento="asalto")
    p.actualizar_personas(.1)
    assert otro.veh is None and p.personas.count(otro) == 1 and not v.ocupado
    assert not J.denunciado(p, q) and not p.j.estrellas


def _sin_conductor(p, ia="aparcado", modelo="sedan"):
    v = _coche(p, ia=ia, modelo=modelo)
    assert v.modelo["id"] == modelo
    v.x, v.y = p.mundo.carril("V", 3, 0), 50.
    p.j.x, p.j.y = v.x - 3., v.y - 2.
    if ia == "aparcado":
        v.plaza = "plaza_prueba"
        p.plazas_activas[v.plaza] = v
    else:
        p.ultimo_veh = v
        v.propio = True
    return v


@pytest.mark.parametrize("ia", [None, "aparcado"])
@pytest.mark.parametrize("tipo", ["civil", "banda", "enemigo", "rebelde"])
def test_robo_en_vacio_conduce_de_verdad_y_se_recupera_el_mismo_actor(robot, monkeypatch, ia, tipo):
    p = _base(robot)
    v = _sin_conductor(p, ia)
    if tipo == "civil":
        q = _ladron(p, v)
    elif tipo == "rebelde":
        p.cfg["permitir_trucos"] = True
        q = _rebelde(p, monkeypatch)
        q.x, q.y = v.x + 1., v.y
    else:
        q = _cerca(p, v, tipo)
        q.hostil = True
    v.cerrado = v.con_alarma = True
    p.cfg["parquimetros"] = True
    estacionamiento.paso(p)
    assert v._parquimetro
    origen = v.x, v.y
    p.actualizar_personas(.3)
    assert v.ia == "trafico" and v.ocupado and not v.cerrado and v.alarma
    assert v._parquimetro is None
    assert v.conductor is q and v.pasajeros == [q] and q.veh is v and q not in p.personas
    assert not p.j.estrellas and J.denunciado(p, q)
    assert p.ultimo_veh is not v and v.plaza is None
    if ia:
        assert "plaza_prueba" in p.plazas_usadas and "plaza_prueba" not in p.plazas_activas
    for _ in range(4):
        p.actualizar_vehiculos(.1)
        p.actualizar_personas(.1)
    assert v.dist(*origen) > .01 and (q.x, q.y) == (v.x, v.y)
    if tipo == "rebelde":
        assert not any(getattr(a, "_tr_rebelde_id", None) == q._tr_rebelde_id for a in p.personas)
        assert TP.rebelde(p, q)
    v.vel = 0.
    p.j.x, p.j.y = v.x, v.y
    p.cfg["confirmar_robo"] = False
    p._tomar_mandos(v)
    assert p.j.veh is v and not v.pasajeros and not v.conductor
    assert p.personas.count(q) == 1 and q.veh is None


@pytest.mark.parametrize("caso", ["inventario", "mision", "trabajo", "prestado", "pasajero", "en_marcha",
                                   "red", "en_servidor", "espera", "nucleo", "amigo", "peaton"])
def test_no_se_lleva_un_coche_protegido_o_sin_motivo(robot, caso):
    p = _base(robot)
    v = _sin_conductor(p)
    q = _ladron(p, v)
    if caso == "inventario":
        v.vehiculo_inventario = "sedan"
    elif caso == "mision":
        v.tag = "mision"
    elif caso == "trabajo":
        p.trabajo = {"veh": v, "tipo": "taxi"}
    elif caso == "prestado":
        v.prestado = True
    elif caso == "pasajero":
        a = _cerca(p, v, "civil")
        p.personas.remove(a)
        v.pasajeros, a.veh = [a], v
    elif caso == "en_marcha":
        v.vel = .9
    elif caso == "red":
        v.sv_id = 15
    elif caso == "en_servidor":
        p.en_servidor = True
    elif caso == "nucleo":
        q.ficha = {"confianza": 100}
        assert p.sis.nucleo.agregar(q)
    elif caso == "amigo":
        q.de_banda = True
    elif caso == "peaton":
        p.cfg["caos_peatones"] = False
    EV.paso(p, 0. if caso == "espera" else .3, True)
    assert v.ia == "aparcado" and v in p.vehiculos and not v.ocupado
    assert q in p.personas and not J.denunciado(p, q)


def test_retirada_policial_deja_una_sola_ficha_y_el_sonido_se_aleja(robot):
    p = _base(robot)
    v = _sin_conductor(p)
    a = _cerca(p, v, "policia")
    p.objetivo = v
    assert EV.retirar(p, a, v)
    assert not EV.retirar(p, a, v)
    assert v not in p.vehiculos and p.objetivo is None and v.muerto
    assert not p.plazas_activas.get("plaza_prueba") and "plaza_prueba" in p.plazas_usadas
    assert p.personas.count(a) == 1 and not p.j.estrellas and not J.denunciado(p, a)
    EV.paso(p, .5, True)
    assert len(p._salidas_deposito) == 1
    EV.paso(p, 3., True)
    assert not p._salidas_deposito


def test_retirada_rechaza_coche_ocupado_y_propietario_del_nucleo(robot):
    p, _, s, _, q, v = preparar(robot)
    a = _cerca(p, v, "policia")
    q.ficha = {"confianza": 100}
    assert p.sis.nucleo.agregar(q) and s.protegido(v)
    assert not EV.retirar(p, a, v)
    assert v in p.vehiculos and not v.muerto
    otro = _en_coche(p)
    a.x, a.y = otro.x, otro.y
    assert not EV.retirar(p, a, otro) and p.j.veh is otro


def test_agente_leal_solo_retira_despues_de_la_multa_y_el_segundo_plazo(robot):
    p = _base(robot)
    p.cfg["parquimetros"] = True
    v = _sin_conductor(p, ia=None)
    q = _cerca(p, v, "policia")
    p.actualizar_personas(.3)
    assert v in p.vehiculos and v._parquimetro["multa"] is None
    p.reloj += estacionamiento.GRACIA
    p.actualizar_personas(.3)
    assert v in p.vehiculos and len(estacionamiento.estado(p)["multas"]) == 1
    p.reloj += estacionamiento.RETIRADA
    p.actualizar_personas(.3)
    assert v not in p.vehiculos and p.ultimo_veh is None
    assert not p.j.estrellas and not J.denunciado(p, q)
    assert p.pd_deposito()[-1]["estacionamiento"]


def test_tomar_mandos_de_coche_de_trafico_sin_titulo_no_es_recuperarlo(robot):
    p = _base(robot)
    v, q = _conductor(p)
    p.j.x, p.j.y = v.x, v.y
    p.cfg["confirmar_robo"] = False
    p._tomar_mandos(v)
    assert p.j.veh is v and q.veh is None and p.personas.count(q) == 1
    assert p.j.stats["vehiculos_robados"] == 1


@pytest.mark.parametrize("recuperar", ["a_mano", "esperar"])
def test_rebelde_no_altera_la_matricula_ni_acusa_al_propietario_al_recuperar(robot, monkeypatch, recuperar):
    p = _base(robot)
    v = _sin_conductor(p, ia=None)
    assert p.hacer_mio(v, callar=True)
    p.cfg["permitir_trucos"] = True
    a = _rebelde(p, monkeypatch)
    a.x, a.y = v.x + .5, v.y
    p.actualizar_personas(.3)
    assert v.conductor is a and v.propio and p.mis_vivos() == [v]
    p.actualizar_vehiculos(.1)
    if recuperar == "esperar":
        p.t += 46.
        EV.paso(p, .3, True)
        assert not v.ocupado and v.ia is None
    p.cfg["confirmar_robo"] = False
    p.j.x, p.j.y = v.x, v.y
    p._tomar_mandos(v)
    assert p.j.veh is v and p.mis_vivos() == [v]
    assert a.veh is None and p.personas.count(a) == 1
    assert not p.j.puntos_busqueda and not p.j.estrellas and not p.j.stats["vehiculos_robados"]


def _atropello(p, v, testigo=True):
    victima = _actor(p, "civil", dx=5.)
    antes = victima.salud
    victima.salud -= 4
    with J.con_evento(p, "atropello_prueba", testigo=testigo):
        assert VD.impacto(p, v, victima, antes)
    return victima


@pytest.mark.parametrize("ia", [None, "aparcado"])
def test_vehiculo_solo_denunciado_al_deposito_sin_inventar_conductor_ni_multar(robot, ia):
    p = _base(robot)
    v = _sin_conductor(p, ia)
    p.cfg["parquimetros"] = False
    testigo = _atropello(p, v)
    assert EV.denunciado(p, v)
    a = _cerca(p, v, "policia")
    p.actualizar_personas(.3)
    p.actualizar_personas(.3)
    assert v.muerto and v not in p.vehiculos and v.delitos_vehiculo["neutralizado"]
    assert not p.j.estrellas and not estacionamiento.estado(p)["multas"]
    assert not J.sometido(p, testigo) and not J.denunciado(p, a)
    if ia:
        assert len(estacionamiento.estado(p)["depositos"][p.mundo.id]) == 1
    else:
        ficha, = p.pd_deposito()
        assert ficha["por_delito"] and "delitos_vehiculo" not in ficha["ficha"]


@pytest.mark.parametrize("modelo", ["sedan", "eq_caballo", "eq_carruaje", "helicoptero", "lancha", "platillo_centella"])
@pytest.mark.parametrize("inocente", [True, False])
def test_esposas_solo_para_el_conductor_del_hecho_no_para_el_siguiente(robot, inocente, modelo):
    p = _base(robot)
    v, q = _conductor(p, modelo=modelo)
    testigo = _atropello(p, v)
    assert J.denunciado(p, q) and EV.denunciado(p, v)
    if inocente:
        q.veh = None
        p.personas.append(q)
        q.x += 80
        q = _cerca(p, v, "civil")
        p.personas.remove(q)
        v.conductor, v.pasajeros, q.veh = q, [q], v
    VD.detener(p, v)
    a = _cerca(p, v, "policia")
    a.x, a.y = v.x + 1., v.y + 1.
    puntos = J.nivel(p, q)
    p.actualizar_personas(.3)
    assert q.veh is None and v not in p.vehiculos and p.personas.count(q) == 1
    assert J.sometido(p, q) is not inocente
    assert not J.sometido(p, testigo) and not p.j.estrellas
    if not inocente:
        for _ in range(8):
            p.actualizar_personas(.2)
        custodia = J._estado(q)["custodia"]
        assert custodia["modo"] == "conductor" and custodia["fase"] in ("escolta", "custodia")
        assert J.nivel(p, q) == puntos and len(J._estado(q)["confesables"]) == 1
    assert len(estacionamiento.estado(p)["depositos"][p.mundo.id]) == 1


@pytest.mark.parametrize("modelo", ["eq_caballo", "eq_camello", "eq_cuadriga", "helicoptero", "lancha", "platillo_centella"])
def test_montura_nave_o_embarcacion_estacionadas(robot, modelo):
    p = _base(robot)
    v = _sin_conductor(p, None, modelo)
    v.traido = bool(v.modelo.get("montura"))
    q = _ladron(p, v)
    origen = v.x, v.y
    assert EV.paso(p, .3, True) is q
    for _ in range(4):
        p.actualizar_vehiculos(.1)
    assert v.conductor is q and q.veh is v and (q.x, q.y) == (v.x, v.y) != origen
    if v.traido:
        p.t += 46
        EV.paso(p, .3, True)
        assert v.propio and q.veh is None and v in p.vehiculos and q in p.personas


@pytest.mark.parametrize("campo,valor", [("alt", .2), ("profundidad", .2), ("volando", True), ("fase", "despegue")])
def test_prohibido_sacar_a_un_piloto_en_el_aire_o_bajo_el_agua(robot, campo, valor):
    p = _base(robot)
    v, q = _conductor(p, modelo="lancha" if campo == "profundidad" else "helicoptero")
    setattr(v, campo, valor)
    _atropello(p, v)
    _cerca(p, v, "policia")
    assert EV.paso(p, .3, True) is None
    assert q.veh is v and not J.sometido(p, q)


def test_lancha_en_el_mar_sale_navegando_y_con_su_nuevo_piloto(robot):
    p = _base(robot)
    p.cambiar_mapa("mar", 1000, 1000)
    for viejo in list(p.vehiculos):
        p.quitar_vehiculo(viejo)
    p.personas = []
    v = p.crear_vehiculo("lancha", 1000, 1000, 0, "aparcado")
    q = _cerca(p, v, "enemigo")
    assert EV.paso(p, .3, True) is q and v.ia == "barco"
    p.actualizar_vehiculos(.2)
    assert (v.x, v.y) == (q.x, q.y) != (1000, 1000)
    assert q.veh is v and v.conductor is q


def test_agente_se_acerca_tras_inmovilizar_y_deja_libre_al_pasajero(robot):
    p = _base(robot)
    v, q = _conductor(p, modelo="eq_carruaje")
    viajero = _cerca(p, v, "civil")
    p.personas.remove(viajero)
    v.pasajeros.append(viajero)
    viajero.veh = v
    _atropello(p, v)
    a = _cerca(p, v, "policia")
    a.x, a.y = v.x + 5., v.y
    VDP.paso(p, .2)
    assert VDP.agente(p, a, .2)
    assert v.delitos_vehiculo["neutralizado"] and v.conductor is q
    for _ in range(10):
        if EV.paso(p, .3, True) is a:
            break
        VDP.agente(p, a, .3)
    assert v not in p.vehiculos and J.sometido(p, q)
    assert not J.sometido(p, viajero) and not J.denunciado(p, viajero)
    assert p.personas.count(viajero) == 1 and viajero.veh is None


def test_atropello_sin_testigos_no_permite_incautar_ni_detener(robot):
    p = _base(robot)
    v, q = _conductor(p)
    _atropello(p, v, testigo=False)
    _cerca(p, v, "policia")
    p.actualizar_personas(.3)
    assert not EV.denunciado(p, v) and not J.sometido(p, q)
    assert v.conductor is q and v in p.vehiculos and not p.pd_deposito()
