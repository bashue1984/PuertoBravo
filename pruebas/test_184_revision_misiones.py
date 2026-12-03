"""1.8.4: lo que salió de revisar y jugar todas las misiones (después del foro 885, el piloto que se paraba en cada punto
de La caja de la huelga). Cada arreglo, comprobado jugando."""
import pygame
import pytest

from juego import extras2, voces
from juego.menus import Menu


def _mision(p, ident):
    return next(m for m in p.datos["misiones"] if m["id"] == ident)


def _sin_condiciones(paso):
    return {k: v for k, v in paso.items() if not k.startswith("si_")}


# ---------------------------------------------------------------- el logro de completarlas todas
def test_el_logro_de_todas_las_misiones_se_puede_conseguir(robot):
    p = robot.nueva_partida()
    claves = {}
    for m in p.datos["misiones"]:
        for q in m["pasos"]:
            if q.get("tipo") == "decision" and q.get("clave") and q.get("opciones"):
                claves[q["clave"]] = {"opcion": 1, "texto": "", "mision": m["id"]}
    p.decisiones.update(claves)
    pendientes = extras2.misiones_por_hacer(p)
    total = len(p.datos["misiones"])
    assert 0 < len(pendientes) < total                          # las de la otra rama ya no cuentan
    assert all(p.cumple_decision(m) for m in pendientes if m.get("si_clave"))
    logro = next(c for i, _, _, c in extras2.LOGROS if i == "todas")
    assert not logro(p)
    p.completadas = [m["id"] for m in pendientes]
    assert extras2.misiones_por_hacer(p) == []
    assert logro(p)                                              # antes pedía tantas como hay en total: imposible


def test_sin_decidir_todavia_cuentan_las_dos_ramas(robot):
    p = robot.nueva_partida()
    p.decisiones.clear()
    ids = {m["id"] for m in extras2.misiones_por_hacer(p)}
    assert "ocs8" in ids                                         # va con la opción 2 de oc_nombre, aún sin decidir
    p.decisiones["oc_nombre"] = {"opcion": 1, "texto": "", "mision": "ocs6"}
    assert "ocs8" not in {m["id"] for m in extras2.misiones_por_hacer(p)}


def test_las_de_adultos_no_cuentan_sin_la_opcion(robot):
    p = robot.nueva_partida()
    p.cfg["adultos"] = False
    adultas = {m["id"] for m in p.datos["misiones"] if m.get("adultos")}
    assert adultas and not adultas & {m["id"] for m in extras2.misiones_por_hacer(p)}


# ---------------------------------------------------------------- balas sin el arma (rv11)
def test_las_balas_de_una_mision_traen_el_arma_si_no_la_llevas(robot):
    p = robot.nueva_partida()
    p.j.armas.pop("pistola", None)
    p.iniciar_mision(dict(_mision(p, "rv11"), pasos=[{"tipo": "dar", "balas": 24, "balas_arma": "pistola"},
                                                       {"tipo": "ir", "texto": "Ve.", "lugar": "ayuntamiento"}], requiere=[]))
    assert "pistola" in p.j.armas and p.j.armas["pistola"]["reserva"] >= 24
    assert "Recibes 24 balas" in robot.dicho()


def test_con_el_arma_las_balas_se_suman_como_antes(robot):
    p = robot.nueva_partida()
    p.dar_arma("pistola", 10)
    antes = p.j.armas["pistola"]["reserva"]
    p.iniciar_mision(dict(_mision(p, "rv11"), pasos=[{"tipo": "dar", "balas": 24, "balas_arma": "pistola"},
                                                       {"tipo": "ir", "texto": "Ve.", "lugar": "ayuntamiento"}], requiere=[]))
    assert p.j.armas["pistola"]["reserva"] == antes + 24


# ---------------------------------------------------------------- el tiempo de cada paso, dicho
def test_un_paso_con_limite_dice_el_tiempo_si_su_texto_no_lo_dice(robot):
    p = robot.nueva_partida()
    m = _mision(p, "s07")                                        # «Coloca la primera antena en la Catedral»: 110 segundos
    p.iniciar_mision(dict(m, pasos=[_sin_condiciones(m["pasos"][1])], requiere=[]))
    assert "Tienes un minuto y 50 segundos." in robot.dicho()


def test_si_el_texto_ya_dice_el_tiempo_no_se_repite(robot):
    p = robot.nueva_partida()
    m = _mision(p, "nk2")                                        # «… en cinco minutos»
    p.iniciar_mision(dict(m, pasos=[_sin_condiciones(m["pasos"][1])], requiere=[]))
    assert "Tienes 5 minutos" not in robot.dicho() and "Tienes" not in robot.dicho().split("cinco minutos")[-1]


def test_con_tiempo_de_mas_se_dice_el_de_verdad(robot):
    p = robot.nueva_partida()
    p.cfg["tiempo_extra"] = 150
    m = _mision(p, "nk2")
    p.iniciar_mision(dict(m, pasos=[_sin_condiciones(m["pasos"][1])], requiere=[]))
    assert "Con el tiempo de más, tienes 7 minutos y 30 segundos." in robot.dicho()


@pytest.mark.parametrize("seg,texto", [(45, "45 segundos"), (60, "un minuto"), (150, "2 minutos y 30 segundos"),
                                       (300, "5 minutos"), (110, "un minuto y 50 segundos")])
def test_tiempo_limite_en_palabras(seg, texto):
    from juego.misiones import tiempo_limite
    assert tiempo_limite(seg) == texto


# ---------------------------------------------------------------- e04: la entrega ya no está al lado
def test_el_helado_hay_que_llevarlo_lejos(robot):
    p = robot.nueva_partida()
    m = _mision(p, "e04")
    robar, entregar = m["pasos"][1], m["pasos"][2]
    a, b = p.lugares[robar["lugar"]], p.lugares[entregar["lugar"]]
    assert ((a.x - b.x) ** 2 + (a.y - b.y) ** 2) ** 0.5 > 150
    p.iniciar_mision(dict(m, pasos=[robar, entregar, {"tipo": "ir", "texto": "Vuelve.", "lugar": "ayuntamiento"}], requiere=[]))
    v = p.mision["veh"]
    p.teletransportar(v.x, v.y)
    v.cerrado = False
    p._subir(v, True, callar=True)
    robot.frames(60)
    assert p.mision["paso"] == 1                                 # subir a la furgoneta ya no entrega


# ---------------------------------------------------------------- cz4: la escena se dice en la decisión
def test_la_mesa_de_la_torre_se_oye_en_la_decision(robot):
    p = robot.nueva_partida()
    m = _mision(p, "cz4")
    p.iniciar_mision(dict(m, pasos=[m["pasos"][2]], requiere=[]))
    cima = robot.app.pila[-1]
    assert isinstance(cima, Menu) and "Los tres te miran" in cima.titulo


# ---------------------------------------------------------------- och3: al señor se le acompaña de verdad
def test_al_senor_del_golpe_de_calor_se_le_acompana(robot):
    p = robot.nueva_partida()
    m = _mision(p, "och3")
    q = m["pasos"][3]
    assert q["tipo"] == "escoltar" and q["destino"] == "oc_hospital"
    l = p.lugares[q["lugar"]]
    p.cambiar_mapa(l.mapa, l.x, l.y)
    p.teletransportar(l.x + 20, l.y)
    p.iniciar_mision(dict(m, pasos=[q], requiere=[]))
    robot.frames(5)
    e = p.mision["escolta"]
    p.teletransportar(e["x"] + 2, e["y"])
    robot.frames(5)
    assert e["contigo"] and "va contigo" in robot.dicho()


# ---------------------------------------------------------------- diálogos que contradecían la decisión
@pytest.mark.parametrize("ident,clave,frase", [("nno1", "nn_cobrador", "Ya sé en qué habitación preguntar"),
                                               ("cdo1", "cd_patron", "Pues ya sé con quién tengo que hablar"),
                                               ("pao1", "pa_albaran", "Explosivos, y con fecha"),
                                               ("ivo1", "iv_luces", "La casa invita")])
def test_el_cierre_suena_solo_con_la_opcion_que_cuadra(robot, ident, clave, frase):
    from juego.menus import Dialogo
    for opcion in (1, 2):
        p = robot.nueva_partida() if opcion == 1 else robot.p
        m = _mision(p, ident)
        p.decisiones.pop(clave, None)
        p.iniciar_mision(dict(m, pasos=m["pasos"][2:], requiere=[], recompensa={}))
        cima = robot.app.pila[-1]
        assert isinstance(cima, Menu)
        cima.i = opcion - 1
        robot.tecla(pygame.K_RETURN)
        cima = robot.app.pila[-1]
        escena = isinstance(cima, Dialogo) and p.mision is not None and p.mision.get("pantalla") is cima
        assert escena == (opcion == 1), opcion
        if escena:
            assert any(frase in ln[1] for ln in m["pasos"][3]["lineas"])
        robot.saltar_dialogos()
        robot.frames(3)
        assert p.mision is None


@pytest.mark.parametrize("ident,antes", [("ocs6", "Me ha dado el nombre"), ("voo1", "Ven luego al convite")])
def test_la_escena_va_antes_de_decidir(robot, ident, antes):
    p = robot.nueva_partida()
    m = _mision(p, ident)
    tipos = [q["tipo"] for q in m["pasos"]]
    assert tipos[2:] == ["dialogo", "decision"]
    assert any(antes in ln[1] for ln in m["pasos"][2]["lineas"])
    assert voces.buscar(ident, 2, 0) is not None                 # su voz va con el paso donde está ahora
    assert voces.buscar(ident, 3, 0) is None


# ---------------------------------------------------------------- al protagonista, como sea
@pytest.mark.parametrize("ident,hombre,mujer", [("m02", "dormilón", "dormilona"), ("nc04", "forastero", "forastera"),
                                                ("nc06", "a ti solo", "a ti sola"), ("nv4", "con un forastero", "con una forastera"),
                                                ("ncf6", "un hijo de esta familia", "una hija de esta familia"), ("ro5", "socio", "socia")])
def test_las_frases_al_protagonista_van_con_su_genero(robot, ident, hombre, mujer):
    from juego import genero
    p = robot.nueva_partida()
    m = _mision(p, ident)
    lineas = [ln[1] for q in m["pasos"] for ln in q.get("lineas", []) if "[" in ln[1]]
    assert any(hombre in genero.resolver(t, "h") for t in lineas), ident
    assert any(mujer in genero.resolver(t, "m") for t in lineas), ident
