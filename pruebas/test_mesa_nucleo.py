"""Una mesa común, con plazas distintas de las de la infancia y sin cesión de títulos."""
import json

from ayudas import al_juego, elegir
from juego import ciclo_vida as C, cupo_nucleo as CN, nucleo_estado as NE
from juego import menus_trucos as MT, oferta_propietario as OP, trucos as T
from juego import identidad_prision as IP, justicia, necesidades_npc as N, sucesion_laboral as SL
from pruebas.test_nucleo_leal import partida, persona
from pruebas.test_pactos_penal import escena


def test_boton_en_propiedades_con_cupo_agotado(robot):
    p = partida(robot)
    p.j.comunidad.nucleo["cupo_mapa"] = 0
    a, b = (persona(p, confianza=5) for _ in range(2))
    a.hambre, a.sed = 99, 77
    enemigo = persona(p, confianza=4)
    enemigo.hostil = True
    original = list(p.j.propiedades), p.dia, p.j.dinero, p.j.banco
    assert not CN.puede_socializar(p, a)
    MT.menu_principal(p)
    elegir(robot, "Propiedades, negocios y bandas")
    elegir(robot, "Comer y pasar tiempo con todos e invitar al núcleo")
    al_juego(robot)
    assert (p.j.propiedades, p.dia, p.j.dinero, p.j.banco) == original
    for q in (a, b):
        assert NE.ficha(p, q)["plaza_mesa"] and q.ficha["confianza"] == 100
    assert NE.ficha(p, a) is not NE.ficha(p, b)
    assert not a.hambre and not a.sed
    assert not NE.ficha(p, enemigo) and enemigo.ficha["confianza"] == 4
    assert CN.totales(p) == (0, 0, 0)
    ids = set(NE.miembros(p))
    p.truco_hacer("mesa_nucleo")
    assert set(NE.miembros(p)) == ids
    assert not p.sis.nucleo.agregar(persona(p))
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    q = robot.app.partida
    assert set(NE.miembros(q)) == ids and CN.totales(q) == (0, 0, 0)
    assert not q.sis.nucleo.agregar(persona(q))


def test_titular_y_familia(robot):
    p = partida(robot)
    locales = [l for l in p.lugares.values() if OP.comercial(p, l) and OP.cotizar(p, l)]
    l = next(l for l in locales if OP.cotizar(p, l)[0][0] == 'local')
    f = C.estado(p)["familia"]["familiar"] = dict(cuerpo=C.nuevo_cuerpo(p), nombre="Amalia", afecto=3, confianza=11)
    assert p.truco_hacer("mesa_nucleo")
    assert NE.miembro(p, "titular:" + l.id)
    assert NE.ficha(p, f)["familia"] == "familiar"
    assert f["afecto"] == f["confianza"] == 100
    assert l.id not in p.j.propiedades
    assert T.POR_ID["mesa_nucleo"]["donde"] == "solo"

def test_trabajadores_paseantes_y_titulares_tras_el_limite_mundial(robot):
    p = partida(robot)
    l = p.lugares["tienda_paco"]
    p.j.comunidad.nucleo["cupo_mapa"] = 200
    for i in range(200):
        assert p.sis.nucleo._registrar(C.nuevo_cuerpo(p), "Existente")
    empleado = dict(id="caja", nombre="Luis", lugar=l.id)
    jefe = dict(id="planta", lugar=l.id, nombre="Rosa", mapa=l.mapa, empleados=[empleado])
    p.j.honra.setdefault(SL.CLAVE, {})[l.id] = jefe
    q = persona(p, confianza=1)
    a = persona(p, confianza=0)
    vida = C.cuerpo(p, a)
    p.personas.remove(a)
    N._estado(p)["mapas"]["monteferro"] = [N.fila_peaton(p, a)]
    p.j.infancia.datos["fase"] = "transicion"
    texto = p.truco_hacer("mesa_nucleo")
    assert "Plazas extra" in texto
    for ident in (q, vida, "laboral:caja", "laboral:planta", "locutorio:encarna"):
        assert NE.ficha(p, ident)["plaza_mesa"]
    assert NE.ficha(p, vida)["mapa_alta"] == "monteferro"
    assert not NE.miembro(p, "titular:" + l.id)
    assert CN.totales(p) == (200, 200, 0)
    assert not p.sis.nucleo.agregar(persona(p))
    assert not any(m.get("plaza_infancia") for m in NE.miembros(p).values())


def test_personal_fijo_e_internos_con_una_sola_identidad(robot):
    p, s, a, b, i = escena(robot)
    p.cfg["permitir_trucos"] = True
    p.j.comunidad.nucleo["cupo_mapa"] = 0
    for g in (a, b):
        assert CN.historia(p, g) and CN.puede_socializar(p, preso=g.prision_id)
    assert CN.historia(p, i) and CN.puede_socializar(p, preso=i.prision_id)
    p.truco_hacer("mesa_nucleo")
    for q in (a, b, i):
        assert IP.del_nucleo(p, q.prision_id)
        assert NE.ficha(p, q)["prision_id"] == q.prision_id
        assert p.jus_confianza(q.prision_id) == 100
    assert "mf_prision" not in p.j.propiedades


def test_titulo_real_de_interno_y_otro_sin_negocio(robot):
    p = partida(robot)
    r, otro = [IP.registro(p, d) for d in justicia.PRESOS[:2]]
    r["propiedades"] = ["bar_gaviota"]
    p.j.comunidad.nucleo["cupo_mapa"] = 0
    p.truco_hacer("mesa_nucleo")
    m = NE.ficha(p, r)
    assert m and m["plaza_mesa"] and m["prision_id"] == justicia.PRESOS[0]["id"]
    assert not NE.ficha(p, otro)
    assert not NE.miembro(p, "locutorio:encarna") and not NE.miembro(p, "titular:bar_gaviota")
    assert r["propiedades"] == ["bar_gaviota"]


def test_con_trucos_apagados_no_hay_cambios(robot):
    p = partida(robot)
    q = persona(p, confianza=0)
    p.cfg["permitir_trucos"] = False
    p.truco_hacer("mesa_nucleo")
    assert not NE.miembros(p) and q.ficha["confianza"] == 0

def test_primero_invitar_luego_adquirir_y_conservar_una_sola_decision(robot):
    p = partida(robot)
    p.j.comunidad.nucleo["cupo_mapa"] = 1
    a = persona(p, confianza=0)
    p.truco_hacer("mesa_nucleo")
    assert NE.miembro(p, a) and not NE.ficha(p, a).get("plaza_mesa")
    m = NE.miembros(p)
    assert 200 < len(m) and CN.totales(p)[0] == 1
    mapa = p.lugares["bar_gaviota"].mapa
    assert m["locutorio:encarna"]["mapa_alta"] == mapa
    p.truco_hacer("todas_las_propiedades")
    decisiones = {k: e["decision_titular"].copy() for k, e in p.j.empresa.items() if "decision_titular" in e}
    assert "titular:boutique" not in m
    assert decisiones["boutique"]["miembro"] == NE.contacto(p, "valeria")["id"]
    assert decisiones["bar_gaviota"]["miembro"] == "locutorio:encarna"
    assert decisiones["taller_chispas"]["miembro"] == "prision:chispas"
    assert not {"titular:bar_gaviota", "titular:taller_chispas", "prision:el_chispas"} & set(m)
    assert m["prision:chispas"]["prision_id"] == "chispas"
    assert "Kevin" in m["prision:chispas"]["nombre"]
    assert {r["decision"] for r in decisiones.values()} == {"encargado", "planta", "salir"}
    antes = set(m)
    p.truco_hacer("mesa_nucleo")
    p.truco_hacer("todas_las_propiedades")
    assert set(NE.miembros(p)) == antes
    assert decisiones == {k: e["decision_titular"] for k, e in p.j.empresa.items() if "decision_titular" in e}
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    q = p.app.partida
    assert set(NE.miembros(q)) == antes
    assert q.j.empresa["bar_gaviota"]["decision_titular"] == decisiones["bar_gaviota"]

def test_once_internos_originales_y_relevo_en_partida_llena(robot):
    p = partida(robot)
    p.j.comunidad.nucleo.update(cupo_mapa=0)
    assert len(justicia.PRESOS) == 11
    for x in justicia.PRESOS:
        r = IP.registro(p, x)
        assert CN.puede_socializar(p, preso=x["id"])
        assert CN.plaza(p, cuerpo=r["cuerpo"]) == "historia"
    nuevo = dict(justicia.preso_def("chispas"), id="ingreso_chispas_14")
    reemplazo = IP.registro(p, nuevo)
    reemplazo["ingreso_modulo"] = True
    assert not CN.puede_socializar(p, preso=nuevo["id"])
    assert not CN.plaza(p, cuerpo=reemplazo["cuerpo"])
    assert not CN.puede_socializar(p, persona(p, nombre="Kevin Ruiz"))


def test_propietario_generado_y_residente_con_titulo_no_son_sus_empleados(robot):
    p = partida(robot)
    p.j.comunidad.nucleo.update(cupo_mapa=0)
    assert CN.plaza(p, cuerpo={"id": "titular:tienda_paco"}) == "historia"
    assert not CN.plaza(p, cuerpo={"id": "titular:no_existe"})
    q = persona(p, nombre="Paco")
    c = C.cuerpo(p, q)
    assert not CN.puede_socializar(p, q)
    p.j.ciclo_vida.setdefault("residentes", {})["pepe"] = dict(cuerpo=c, propiedades=["tienda_paco"])
    assert CN.puede_socializar(p, q) and p.sis.nucleo.agregar(q)
    assert NE.ficha(p, q)["plaza_historia"]
    assert not CN.puede_socializar(p, persona(p, nombre="Paco"))


def test_taller_pagado_acredita_solo_a_kevin_y_no_cambia_su_condena(robot):
    p = partida(robot)
    l = p.lugares["taller_chispas"]
    vendedor, coste = OP.cotizar(p, l)
    assert vendedor[2] == "prision:chispas"
    assert not IP.expediente(p, "chispas")
    p.j.dinero = coste
    p.truco_hacer("mesa_nucleo")
    titular = IP.expediente(p, "chispas")
    assert titular["nombre"] == "Kevin Ruiz" and titular["cuerpo"]["id"] == "prision:chispas"
    assert OP.PE.comprar(p, l)
    assert titular["peculio"] == coste and p.j.dinero == 0 and not p.jus_preso()
    assert not OP.PE.comprar(p, l) and titular["peculio"] == coste


def test_titulares_e_internos_no_restan_plazas_antes_ni_despues_de_cargar(robot):
    p = partida(robot)
    p.j.comunidad.nucleo["cupo_mapa"] = 1
    interno = IP.registro(p, next(x for x in justicia.PRESOS if x["id"] != "chispas"))
    assert p.sis.nucleo._registrar(interno["cuerpo"], interno["nombre"])
    for ident in ("titular:tienda_paco", "buscado:el_chispas"):
        assert p.sis.nucleo._registrar(C.nuevo_cuerpo(p, 32, ident), "Comerciante")
    assert CN.totales(p) == (0, 0, 0)
    for m in NE.miembros(p).values():
        m.pop("plaza_fija")
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    q = p.app.partida
    assert CN.totales(q) == (0, 0, 0) and len(NE.miembros(q)) == 3
    assert q.sis.nucleo.agregar(persona(q)) and CN.totales(q) == (1, 1, 0)
    assert not q.sis.nucleo.agregar(persona(q))
