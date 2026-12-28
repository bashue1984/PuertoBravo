"""El mundo no se congela en los interiores, y la pareja o el hijo secuestrados no están en casa (foro).

- Al pasar horas de golpe (dormir, esperar, comer) se van los que te atacaban en la calle, salvo la policía, tu gente y
  los de una misión; si te buscaban de verdad, uno se queda junto a la puerta y se avisa al salir. La patrulla que
  acudía a la pelea se va con su sirena, y a las demás se les calla (juego/calle_ausencia.py).
- Dentro de un local, con el mundo en pausa, una sirena de la calle calla; el motor de un coche se sigue oyendo por la
  puerta, amortiguado (acustica.callar_dentro, audio.Mezclador.pausar_canal).
- Con la pareja secuestrada no está en casa, el saludo dice que la casa está vacía, la casa no ofrece hablar ni comer,
  no está en su sitio ni coge el móvil; con un hijo, igual. Al volver, todo como antes (familia_peligro.fp_retenido).
"""
from juego import calle_ausencia as CA
from juego import config, convivencia, encuentros
from juego import familia_peligro as FP
from juego import menus_familia
from juego.entidades import Persona, Vehiculo
from juego.menus import Menu, Opcion
from ayudas import partida, texto
from ayudas.menus import opciones_del_menu
from pruebas.test_183_familia_peligro import _hijo, _pareja, _partida, _secuestro


def _hostil(p, tipo, dx, nombre=None, tag=None, estado="ataca"):
    x, y = p.pos()
    q = Persona(tipo, x + dx, y, nombre)
    q.hostil, q.estado, q.tag = True, estado, tag
    p.personas.append(q)
    return q


def _patrulla(p, dx, auxilio):
    x, y = p.pos()
    v = Vehiculo(p.modelos["patrulla"], x + dx, y, 0, "policia")
    v.ocupado = True
    if auxilio:
        v.auxilio = p.t + 60.0
    v.sirena = p.son("sirena", bucle=True, xy=(v.x, v.y), ref=14, maxd=260, vol=0.7)
    p.vehiculos.append(v)
    return v


# ====================================================================== la calle mientras duermes
def test_al_pasar_horas_se_van_los_que_te_atacaban_y_uno_te_espera(robot):
    p = partida(robot)
    x, y = p.pos()
    ribereno = _hostil(p, "banda", 8, "Ribereño")
    pasea = _hostil(p, "banda", 9, estado="pasea")                  # uno de su barrio que no va a por ti: se queda
    rival = _hostil(p, "enemigo", 10, "Rival de prueba", tag="rival")
    represalia = _hostil(p, "enemigo", 11, tag="represalia")
    de_mision = _hostil(p, "enemigo", 12, tag="mision")
    agente = _hostil(p, "policia", 13)
    acude = _patrulla(p, 30, auxilio=True)
    sirena = acude.sirena
    ronda = _patrulla(p, 60, auxilio=False)
    sirena_ronda = ronda.sirena
    p.objetivo = ribereno

    p.pasar_horas(8, dormir=True)

    quedan = [q for q in p.personas if CA.se_retira(q)]
    assert quedan == [rival], [q.nombre for q in quedan]           # de los que te atacaban, solo el que te buscaba
    assert ribereno not in p.personas and represalia not in p.personas and p.objetivo is None
    assert pasea in p.personas and de_mision in p.personas and agente in p.personas
    assert p.sis.calle_ausencia.acecha is rival
    assert rival.dist(x, y) <= CA.AJ("acecho_max") + 3 and rival.t_disparo >= CA.AJ("acecho_espera")
    assert acude not in p.vehiculos and acude.muerto and sirena.parando      # la patrulla de la pelea se ha ido
    assert ronda in p.vehiculos and ronda.sirena is None and sirena_ronda.parando
    robot.frames(2)                                                 # al salir, la calle vuelve a correr: te avisa
    assert "Rival de prueba" in robot.dicho()
    assert p.sis.calle_ausencia.acecha is None


def test_sin_nadie_que_te_buscara_no_queda_nadie_esperando(robot):
    p = partida(robot)
    _hostil(p, "banda", 8, "Ribereño")
    _hostil(p, "civil", 9)
    p.pasar_horas(8, dormir=True)
    assert not [q for q in p.personas if q.hostil and q.estado == "ataca"]
    assert p.sis.calle_ausencia.acecha is None


def test_un_rato_corto_no_retira_a_nadie(robot):
    p = partida(robot)
    q = _hostil(p, "banda", 8)
    p.sis.calle_ausencia._al_pasar_horas(0.5)
    assert q in p.personas


def test_seguir_conserva_perseguidores_y_patrulla_al_pasar_horas(robot, tmp_path):
    p = partida(robot)
    opcion = opciones_del_menu(robot)["calle_ausencia"]
    assert p.cfg["calle_ausencia"] == "acecho"
    opcion.ajuste(-1)
    assert p.cfg["calle_ausencia"] == "seguir"
    assert "Los enemigos entran detrás de ti" in opcion.texto and "prisión" in opcion.ayuda
    ruta = str(tmp_path / "opciones.json")
    cfg = config.Config(ruta)
    cfg["calle_ausencia"] = p.cfg["calle_ausencia"]
    assert cfg.guardar() and config.Config(ruta)["calle_ausencia"] == "seguir"
    enemigo = _hostil(p, "enemigo", 5)
    rival = _hostil(p, "enemigo", 6, tag="rival")
    patrulla = _patrulla(p, 9, auxilio=True)
    p.objetivo = enemigo
    p.pasar_horas(3)
    assert enemigo in p.personas and rival in p.personas and p.objetivo is enemigo
    assert p.sis.calle_ausencia.acecha is None and patrulla in p.vehiculos
    opcion.ajuste(1)
    assert p.cfg["calle_ausencia"] == "acecho"


def test_el_vehiculo_que_traia_enemigos_se_va_con_ellos(robot):
    p = partida(robot)
    gente = [Persona("enemigo", *p.pos(), "Matón de prueba")]
    gente[0].hostil, gente[0].estado, gente[0].tag = True, "ataca", "represalia"
    v = p.llegar_en_vehiculo("utilitario", gente)
    assert v is not None and v.ia == "enemigos"
    p.pasar_horas(8, dormir=True)
    assert v not in p.vehiculos
    assert p.sis.calle_ausencia.acecha is gente[0] and gente[0] in p.personas


# ====================================================================== la sirena fija en la puerta
def test_dentro_de_un_local_la_sirena_calla_y_el_motor_se_oye(robot):
    p = partida(robot)
    local = next(l for l in p.mundo.lugares.values() if l.tipo in ("bar", "casino", "comida", "club"))
    p.entrar_interior(local)
    sirena = p.son("sirena", bucle=True, xy=(local.x + 20, local.y), ref=14, maxd=260)
    motor = p.son("motor_coche", bucle=True, xy=(local.x + 8, local.y))
    p.mez.mundo_pausado = True
    assert sirena.callar_dentro and p.mez.pausar_canal(sirena)
    assert not p.mez.pausar_canal(motor)                           # la calle se sigue oyendo por la puerta
    p.mez.mundo_pausado = False
    assert not p.mez.pausar_canal(sirena)                          # con el mundo en marcha la sirena se mueve: suena
    p.salir_interior()
    p.mez.mundo_pausado = True
    assert p.mez.pausar_canal(sirena)                              # en la calle, con un menú, se pausa como todo


# ====================================================================== la pareja y los hijos secuestrados
def _opciones_casa(p, casa):
    return [texto(o) for o in convivencia.opciones_casa(p, casa, Menu, Opcion)]


def test_la_pareja_secuestrada_no_esta_en_casa_y_vuelve_al_rescatarla(robot):
    p = _partida(robot)
    pers, pid, r = _pareja(p)
    casa = p.lug("casa_abuela")
    p.reloj = 22 * 60                                               # de noche está siempre en casa
    assert p.pareja_en_casa()
    assert "está en casa" in _opciones_casa(p, casa)[0]

    s, banda = _secuestro(p)
    assert p.fp_retenido("pareja", pid) is s and p.fp_retenido("hijo") is None
    assert not p.pareja_en_casa()
    saludo = p.saludo_de_casa(casa)
    assert any(f in saludo for f in FP.AJ.lista("frases_casa_vacia")) and "sigue en manos de" in saludo
    assert not any(f.replace("{n}", pers["nombre"]) in saludo for f in convivencia.AJ.lista("frases_recibe"))
    ops = _opciones_casa(p, casa)
    assert len(ops) == 1 and "sigue en manos de" in ops[0] and "Los tuyos en peligro" in ops[0]
    assert not any(t.startswith(("Hablar", "Comer", "Hacer un plan")) for t in ops)
    assert not encuentros.presente(p, pers) and not encuentros.juntos(p, pers)
    assert not encuentros.cara_a_cara(p, pers) and not encuentros.misma_localidad(p, pers)
    assert "sigue en manos de" in encuentros.donde_txt(p, pers)
    lejos = encuentros.lejos_txt(p, pers)
    assert any(f.replace("{n}", pers["nombre"]) in lejos for f in FP.AJ.lista("frases_no_contesta")), (lejos, FP.AJ.lista("frases_no_contesta"))

    p.fp_vuelve("rescate")                                          # lo que hace el rescate al acabar
    assert p.fp_retenido("pareja", pid) is None
    assert p.pareja_en_casa()
    assert "está en casa" in _opciones_casa(p, casa)[0]
    assert "sigue en manos de" not in p.saludo_de_casa(casa)


def test_el_hijo_secuestrado_no_esta_contigo_y_vuelve(robot):
    p = _partida(robot, secuestro_hijos=True)
    _pareja(p)
    h = _hijo(p)
    assert p.fam_contigo(h)
    s, banda = _secuestro(p, {"tipo": "hijo", "id": h["id"]})
    assert p.fp_retenido("hijo", h["id"]) is s
    assert not p.fam_contigo(h) and not p.fam_en_casa(h)
    assert "sigue en manos de" in menus_familia._custodia_sin_huecos(p, h)
    casa = p.fp_casa()
    ops = [texto(o) for o in menus_familia.opciones_casa(p, casa)]
    assert any("sigue en manos de" in t for t in ops) and not any(t.startswith("Tu familia en casa") for t in ops)
    p.fp_vuelve("rescate")
    assert p.fam_contigo(h) and p.fp_retenido("hijo") is None


def test_la_opcion_decide_si_se_van_y_si_alguien_espera(robot):
    """Con «retirar» se van todos y nadie acecha; con «no», al salir todo sigue donde estaba."""
    p = partida(robot)
    for modo, se_va, acecha in (("retirar", True, False), ("no", False, False), ("acecho", True, True)):
        p.sis.calle_ausencia.acecha = None
        p.cfg["calle_ausencia"] = modo
        q = _hostil(p, "enemigo", 5, tag="represalia")
        p.pasar_horas(3)
        assert (q not in p.personas or p.sis.calle_ausencia.acecha is q) == se_va, modo
        assert (p.sis.calle_ausencia.acecha is q) == acecha, modo
        if q in p.personas:
            p.personas.remove(q)
