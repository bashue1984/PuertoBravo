"""Vida espiritual del núcleo por relojes, actores y guardados nativos."""
import copy

import pytest

from juego import ciclo_vida as C, necesidades_npc as N, nucleo_estado as NE
from juego import nucleo_espiritu as NS
from juego.partida import Partida
from pruebas.test_posesion_estado import host
from pruebas.test_espiritu_acciones import preparar


def escenario(robot):
    p = preparar(robot, True)
    p.cfg["vida_realista"] = True
    p.cfg["brotes_ficticios"] = p.cfg["brotes_delictivos"] = False
    p.cfg["velocidad_edad"] = 1.
    q = host(p)
    q.tipo = "civil"
    q.ficha = {"confianza": 100}
    q.punteria, q.vel = .91, 2.1
    q.salud = 53.
    q.dinero = 43
    q.tr_bolsillo.update(dinero=43, municion=3)
    assert p.sis.nucleo.agregar(q)
    return p, q, NE.ficha(p, q)


def bienes(q):
    return (q.dinero, q.arma, copy.deepcopy(q.tr_bolsillo))


def fuente(p):
    return (p.j.nombre, p.j.apellido, p.j.x, p.j.y, p.j.salud, p.j.dinero,
            copy.deepcopy(p.j.armas), copy.deepcopy(p.j.mochila),
            copy.deepcopy(p.j.comunidad.alma), copy.deepcopy(p.j.hab))


def test_vejez_nativa_usa_umbral_espiritual_sin_baja_ni_botin(robot, monkeypatch):
    p, q, r = escenario(robot)
    c = C.cuerpo(p, q)
    c["edad_dias"], c["limite_dias"] = 90 * C.ANIO, 80 * C.ANIO
    p.dia += 1
    C.dia(p)
    assert not c.get("agonia") and not NE.espiritual(p, q), "CORE_AGE_THRESHOLD"
    antes, alma, identidad = bienes(q), fuente(p), q.id
    llamadas = []
    monkeypatch.setattr(p.sis.doble_jugador, "baja", lambda *a, **kw: llamadas.append("doble"))
    c["edad_dias"] = 100 * C.ANIO - .5
    p.dia += 1
    C.dia(p)
    C.paso(p, 10.)
    assert NE.espiritual(p, q) and not q.muerto and not c.get("muerto")
    assert not c.get("agonia") and not c.get("botin_solto")
    assert q.id == identidad and bienes(q) == antes and fuente(p) == alma
    assert llamadas == [] and r["generacion_forma"] == 1


def test_envejecimiento_instantaneo_transiciona_solo_nucleo(robot):
    p, q, r = escenario(robot)
    otro = host(p)
    otro.tipo = "civil"
    otro.dinero = 97
    otro.tr_bolsillo["dinero"] = 97
    C.cuerpo(p, q)["edad_dias"] = 30 * C.ANIO
    p.j.trucos["activos"].append("envejecimiento_instantaneo")
    C.paso(p, 60.)
    assert NE.espiritual(p, q) and not q.muerto
    assert q.dinero == 43 and q.tr_bolsillo["municion"] == 3
    assert otro.muerto and C.cuerpo(p, otro)["muerto"]
    assert r["generacion_forma"] == 1
    C.paso(p, 60.)
    assert r["generacion_forma"] == 1


def test_inmortalidad_compartida_detiene_edad_pero_permite_eleccion(robot):
    p, q, r = escenario(robot)
    p.j.trucos["activos"].extend(("inmortal", "envejecimiento_instantaneo"))
    c = C.cuerpo(p, q)
    edad = c["edad_dias"]
    p.dia += 10
    C.dia(p)
    C.paso(p, 60.)
    assert c["edad_dias"] == edad and not NE.espiritual(p, q)
    assert NS.entrar(p, q)
    assert NE.espiritual(p, q)


def test_reencarnar_conserva_actor_bienes_habilidades_y_fuente(robot):
    p, q, r = escenario(robot)
    vida = r["vida"]
    anterior = vida["id"]
    patrimonio, alma = bienes(q), fuente(p)
    identidad, posicion = q.id, (q.x, q.y)
    eventos = []
    p.eventos.escuchar("nucleo_espiritu_cambia", lambda **kw: eventos.append(kw))
    assert NS.entrar(p, q)
    assert not NS.entrar(p, q)
    assert NS.reencarnar(p, q)
    assert not NS.reencarnar(p, q)
    assert r["vida"] is vida and C.cuerpo(p, q) is vida, "CORE_SHARED_LIFE"
    assert vida["id"] != anterior and C.edad(p, q) == 18
    assert q.id == identidad and (q.x, q.y) == posicion
    assert q in p.personas and len([a for a in p.personas if getattr(a, "ciclo_vida", {}).get("id") == vida["id"]]) == 1
    assert bienes(q) == patrimonio and fuente(p) == alma
    assert (q.punteria, q.vel) == (.91, 2.1)
    assert r["lealtad"] == 100 and len(r["vinculos"]) == 1
    assert r["generacion_forma"] == 2 and len(eventos) == 2
    assert [e["forma"] for e in eventos] == ["espiritu", "fisica"]
    assert eventos[-1]["cuerpo"] == vida["id"]
    assert NE.ficha(p, anterior) is None and NE.historica(p, anterior) is r


def test_callbacks_no_reviven_despues_de_transicion_completa(robot):
    p, q, r = escenario(robot)
    entrar = NS.opciones(p, q)[0].accion
    assert entrar()
    reencarnar = NS.opciones(p, q)[0].accion
    assert reencarnar()
    assert not entrar() and not reencarnar()
    assert r["generacion_forma"] == 2 and len(r["vinculos"]) == 1


def test_guardado_nuevo_conserva_forma_y_cuerpo_compartido(robot):
    p, q, r = escenario(robot)
    assert NS.entrar(p, q)
    assert NS.reencarnar(p, q)
    assert NS.entrar(p, q)
    ident, necesidad = r["cuerpo"], q.necesidades_id
    antes = bienes(q)
    d = copy.deepcopy(p.a_dict())
    nueva = Partida(p.app, guardado=d)
    p.app.partida = nueva
    p.app.pila[:] = [nueva]
    nueva.intro_pendiente = False
    nueva.al_entrar()
    candidatos = [a for a in nueva.personas if getattr(a, "ciclo_vida", {}).get("id") == ident]
    assert len(candidatos) == 1
    actor = candidatos[0]
    actual = NE.ficha(nueva, actor)
    assert actual is not None and actor.necesidades_id == necesidad
    assert C.cuerpo(nueva, actor) is actual["vida"]
    assert NE.espiritual(nueva, actor) and actual["generacion_forma"] == 3
    assert bienes(actor) == antes and len(actual["vinculos"]) == 1
    assert NS.reencarnar(nueva, actor)
    assert actual["generacion_forma"] == 4 and C.edad(nueva, actor) == 18


def test_fila_archivada_exige_recibo_y_necesidades_exactos(robot):
    p, q, r = escenario(robot)
    N.guardar(p, actores=[q])
    fila = p._necesidades_npc["mapas"][p.mundo.id][0]
    anterior = copy.deepcopy(fila)
    p.personas.remove(q)
    assert NS.entrar(p, r["vida"])
    assert NS.reencarnar(p, r["vida"])
    prueba = copy.deepcopy(fila["nucleo_transicion"])
    assert not NS.instantanea(p, copy.deepcopy(anterior))
    autorizada = copy.deepcopy(anterior)
    autorizada["nucleo_transicion"] = prueba
    assert NS.instantanea(p, autorizada)
    assert autorizada["cuerpo"]["ciclo_vida"] is r["vida"]
    for campo, valor in (("recibo", "desconocido"), ("necesidades_id", "otro")):
        invalida = copy.deepcopy(anterior)
        invalida["nucleo_transicion"] = dict(prueba, **{campo: valor})
        assert not NS.instantanea(p, invalida)
    equivocada = copy.deepcopy(anterior)
    equivocada["nucleo_transicion"] = prueba
    equivocada["cuerpo"]["necesidades_id"] = "otro"
    assert not NS.instantanea(p, equivocada)
    N.restaurar(p)
    actores = [a for a in p.personas if C.cuerpo(p, a).get("id") == r["cuerpo"]]
    assert len(actores) == 1 and bienes(actores[0]) == bienes(q)


def test_fila_sin_prueba_no_restaura_cuerpo_archivado(robot):
    p, q, r = escenario(robot)
    N.guardar(p, actores=[q])
    antigua = copy.deepcopy(p._necesidades_npc["mapas"][p.mundo.id][0])
    p.personas.remove(q)
    assert NS.entrar(p, r["vida"])
    assert NS.reencarnar(p, r["vida"])
    vigente = copy.deepcopy(p._necesidades_npc["mapas"][p.mundo.id][0])
    p._necesidades_npc["mapas"][p.mundo.id] = [antigua]
    N.restaurar(p)
    assert not [a for a in p.personas if getattr(a, "necesidades_id", None) == r["necesidades_id"]], "CORE_ARCHIVE_RECEIPT"
    p._necesidades_npc["mapas"][p.mundo.id] = [vigente]
    N.restaurar(p)
    assert len([a for a in p.personas if getattr(a, "necesidades_id", None) == r["necesidades_id"]]) == 1


def test_era_inactiva_no_envejece_ni_transiciona(robot):
    p, q, r = escenario(robot)
    p.cfg["epoca_presente"] = "pausa"
    pasado = next(mid for mid, m in p.mapas.items() if getattr(m, "epoca", None) == 1929)
    r["vida"]["epoca_vida"] = "1929"
    r["vida"]["edad_dias"] = 100 * C.ANIO - .5
    N.guardar(p, actores=[q], mapa=pasado)
    p.personas.remove(q)
    antes = copy.deepcopy(r["vida"])
    p.j.trucos["activos"].append("envejecimiento_instantaneo")
    p.dia += 5
    C.dia(p)
    C.paso(p, 60.)
    assert r["vida"] == antes
    assert not NS.entrar(p, r["vida"]) and not r.get("espiritual")


def test_npc_normal_no_accede_a_estas_transiciones(robot):
    p = preparar(robot, True)
    q = host(p)
    antes = copy.deepcopy(q.__dict__)
    assert not NS.entrar(p, q) and not NS.reencarnar(p, q)
    assert NS.opciones(p, q) == [] and q.__dict__ == antes


def test_espiritu_npc_actua_y_resiste_dano_sin_trucos_personales(robot):
    p, q, r = escenario(robot)
    p.j.trucos["activos"] = []
    otro = host(p)
    assert NS.entrar(p, q)
    salud = q.salud
    p.herir_por_otro(q, 1000., otro)
    assert q.salud == salud and not q.muerto
    antes = otro.salud
    p.herir_por_otro(otro, 5., q)
    assert otro.salud < antes and NE.espiritual(p, q)


def test_recibo_antiguo_no_reproduce_bienes_de_otra_vida(robot):
    p, q, r = escenario(robot)
    N.guardar(p, actores=[q])
    antigua = copy.deepcopy(p._necesidades_npc["mapas"][p.mundo.id][0])
    p.personas.remove(q)
    assert NS.entrar(p, r["vida"]) and NS.reencarnar(p, r["vida"])
    antigua["nucleo_transicion"] = copy.deepcopy(p._necesidades_npc["mapas"][p.mundo.id][0]["nucleo_transicion"])
    assert NS.entrar(p, r["vida"]) and NS.reencarnar(p, r["vida"])
    assert not NS.instantanea(p, antigua)
    assert r["generacion_forma"] == 4 and len(r["vinculos"]) == 2


def test_control_regresion_detecta_vejez_ordinaria_en_nucleo(robot, monkeypatch):
    monkeypatch.setattr(NS, "vejez", lambda *a, **kw: False)
    with pytest.raises(AssertionError, match="CORE_AGE_THRESHOLD"):
        test_vejez_nativa_usa_umbral_espiritual_sin_baja_ni_botin(robot, monkeypatch)


def test_control_regresion_detecta_copia_de_vida(robot, monkeypatch):
    from juego.nucleo import Nucleo
    nativo = Nucleo.religar
    def copia(self, miembro, anterior, nuevo, recibo):
        valido = nativo(self, miembro, anterior, nuevo, recibo)
        if valido:
            registro = NE.miembros(self.p)[miembro]
            registro["vida"] = copy.deepcopy(registro["vida"])
        return valido
    monkeypatch.setattr(Nucleo, "religar", copia)
    with pytest.raises(AssertionError, match="CORE_SHARED_LIFE"):
        test_reencarnar_conserva_actor_bienes_habilidades_y_fuente(robot)


def test_control_regresion_detecta_restauracion_sin_recibo(robot, monkeypatch):
    monkeypatch.setattr(NS, "instantanea", lambda *a, **kw: True)
    with pytest.raises(AssertionError, match="CORE_ARCHIVE_RECEIPT"):
        test_fila_sin_prueba_no_restaura_cuerpo_archivado(robot)


def test_espiritu_libera_incapacidad_fisica_y_fila_propias(robot):
    from juego import equipo_especial as EE
    p, q, r = escenario(robot)
    q.lesion_npc = {"dolor": 90., "movilidad": .2}
    q.t_gas, q.ko, q.reducido = 12., 20., True
    EE.estado(q).update(aturdido=12., dormido=20.)
    q.control_actor = {"aliento": 2.}
    activos = bienes(q)
    antes = fuente(p)
    N.guardar(p, actores=[q])
    assert NS.entrar(p, q)
    assert q.t_gas == q.ko == 0. and not q.reducido
    assert not q.lesion_npc and not EE.incapacitado(p, q)
    assert q.control_actor["aliento"] == 100.
    fila = p._necesidades_npc["mapas"][p.mundo.id][0]["cuerpo"]
    assert not fila["lesion_npc"]
    assert not any(fila["equipo_especial"].get(k) for k in ("aturdido", "dormido"))
    assert bienes(q) == activos and fuente(p) == antes


def test_espiritu_libera_incapacidad_en_fila_fuera_de_mapa(robot):
    from juego import equipo_especial as EE, reacciones_derrota as RD
    p, q, r = escenario(robot)
    q.lesion_npc = {"dolor": 90.}
    q.t_gas, q.ko, q.reducido = 12., 20., True
    setattr(q, RD.MARCA, True)
    EE.estado(q).update(aturdido=12., dormido=20.)
    N.guardar(p, actores=[q])
    p.personas.remove(q)
    fila = p._necesidades_npc["mapas"][p.mundo.id][0]
    activos = copy.deepcopy(fila["cuerpo"]["tr_bolsillo"])
    assert NS.entrar(p, r["vida"])
    assert not fila["cuerpo"]["lesion_npc"]
    assert not any(fila["cuerpo"]["equipo_especial"].get(k) for k in ("aturdido", "dormido"))
    assert fila["cuerpo"]["tr_bolsillo"] == activos
    N.restaurar(p)
    restaurado = next(a for a in p.personas if getattr(a, "necesidades_id", None) == r["necesidades_id"])
    assert getattr(restaurado, "t_gas", 0.) == getattr(restaurado, "ko", 0.) == 0.
    assert not getattr(restaurado, "reducido", False)
    assert not EE.incapacitado(p, restaurado) and restaurado.activo
    assert getattr(restaurado, RD.MARCA) is True


def test_fila_de_personal_propietaria_religa_solo_con_recibo_exacto(robot):
    p, q, r = escenario(robot)
    lugar = next(l for l in p.mundo.lugares.values() if l.tipo == "tienda")
    q.tag = "interior_tienda"
    q.x, q.y = lugar.x, lugar.y
    fila = {k: copy.deepcopy(getattr(q, k)) for k in N._BASE if hasattr(q, k)}
    fila.update(mapa=lugar.mapa, lugar=lugar.id, rol="cajero", origen="interior_tienda",
                x=q.x, y=q.y, muerto=False, ficha=copy.deepcopy(q.ficha), cuerpo=N.guardar_persona(q))
    p.j.comunidad.interiores["personal"] = {lugar.mapa + "::" + lugar.id: fila}
    anterior = C.cuerpo(p, q)["id"]
    p.personas.remove(q)
    activos = copy.deepcopy(fila["cuerpo"]["tr_bolsillo"])
    assert NS.entrar(p, r["vida"]) and NS.reencarnar(p, r["vida"])
    assert fila["cuerpo"]["ciclo_vida"] is r["vida"]
    assert fila["cuerpo"]["tr_bolsillo"] == activos
    assert fila["nucleo_transicion"]["anterior"] == anterior
    assert NS.instantanea(p, fila)
    adulterada = copy.deepcopy(fila)
    adulterada["cuerpo"]["ciclo_vida"]["id"] = anterior
    adulterada["nucleo_transicion"]["recibo"] = "otro"
    assert not NS.instantanea(p, adulterada)


def test_fila_cedida_o_ajena_no_adquiere_historial_del_nucleo(robot):
    p, q, r = escenario(robot)
    lugar = next(l for l in p.mundo.lugares.values() if l.tipo == "tienda")
    fila = {"mapa": lugar.mapa, "lugar": lugar.id, "rol": "cedido", "origen": "interior_tienda",
            "cuerpo_id": C.cuerpo(p, q)["id"]}
    ajena = {"mapa": lugar.mapa, "lugar": lugar.id, "rol": "cajero", "origen": "desconocido",
             "cuerpo": N.guardar_persona(q)}
    p.j.comunidad.interiores["personal"] = {lugar.mapa + "::" + lugar.id: fila, "ajeno": ajena}
    antes = copy.deepcopy(p.j.comunidad.interiores["personal"])
    assert NS.entrar(p, q) and NS.reencarnar(p, q)
    assert p.j.comunidad.interiores["personal"] == antes


def test_espiritu_intrinseco_conserva_paso_y_punteria_sin_trucos(robot):
    p, q, r = escenario(robot)
    p.j.trucos["activos"] = []
    p.cfg["atropellos_realistas"] = True
    C.cuerpo(p, q)["edad_dias"] = 99 * C.ANIO
    q.hambre = q.sed = q.sueno = 100.
    assert N.paso_total(p, q) < 1. and N.punteria_total(p, q) < 1.
    assert NS.entrar(p, q)
    # Un estado físico antiguo o reinyectado no limita a la forma espiritual.
    q.hambre = q.sed = q.sueno = 100.
    assert N.paso_total(p, q) == N.punteria_total(p, q) == 1.
    assert NE.espiritual(p, q) and not NE.ilimitado(p, q)
    assert p.j.trucos["activos"] == []
