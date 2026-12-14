"""Herencias de títulos reales mediante muertes, menús y guardados nativos."""
import copy

import pygame
import pytest

from juego import ciclo_vida as C, familia_cuidados as FC, familia_origen as FO
from juego import infancia_familia as IF, mudanza as MU, menus_lugar as ML
from juego import nucleo_estado as NE, nucleo_espiritu as NS, nucleo_regalos as NG
from juego import patrimonio_epocas as P, venta_casa as VC, mundo_compartido as MC
from juego import herencias_hogares as H, i18n
from juego.menus import Menu
from pruebas.test_infancia_integracion import nueva, elegir
from pruebas.test_infancia_familia_adulta import terminar_familia


def preparar(robot):
    p = nueva(robot)
    p.cfg["heredar_viviendas_familia"] = True
    p.sis.herencias_hogares.preparar()
    fs = {f["parentesco"]: f for f in FO.registros(p)}
    assert set(fs) == {"madre", "padre", "tutora"}
    return p, fs


def fallecer(p, r):
    p.cfg["vida_realista"] = True
    r["cuerpo"]["ultima_decision"] = "rechaza"  # Este caso prueba el desenlace mortal.
    C._terminal(r["cuerpo"], "vejez")
    C.paso(p, C.AGONIA_MINUTOS)
    assert r["cuerpo"]["muerto"] and r["muerto"]


def titulo(p, lid):
    return p.j.comunidad.herencias_hogares["titulos"][lid]


def conyuge(robot, propia=True):
    p = robot.nueva_partida()
    p.cfg["vida_realista"] = False
    p.cfg["brotes_ficticios"] = p.cfg["brotes_delictivos"] = False
    p.cfg["heredar_viviendas_familia"] = True
    p.t_evento = p.t_poblar = 1e9
    pers = next(d for d in p.dato_adulto("personas")
                if MU.vivienda_de(d)["ofrece"] and MU.vivienda_de(d)["propia"] is propia)
    pid = pers["id"]
    p.j.pareja = pid
    p.relacion(pid).update(estado="pareja", compromiso="casados", afinidad=95)
    p.mud()["conocidas"].append(pid)
    p.mud_colocar()
    r = C.social(p, pid)
    l = p.mud_casa_de(pid)
    assert l is not None and l.tipo == MU.TIPO
    return p, pers, r, l


def test_primera_muerte_conserva_cotitular_y_segunda_entrega_una_vez(robot):
    p, fs = preparar(robot)
    antes = list(p.j.propiedades)
    padre = fs["padre"]
    cuerpo, lugar, cosas = padre["cuerpo"], padre["lugar"], copy.deepcopy(padre["fisico"])
    f = titulo(p, "casa_padres")
    assert len(f["duenos"]) == 2 and not f["entregado"]
    fallecer(p, fs["madre"])
    assert p.j.propiedades == antes
    assert sum(bool(d["resuelto"]) for d in f["duenos"].values()) == 1
    assert padre["cuerpo"] is cuerpo and not cuerpo["muerto"] and padre["lugar"] == lugar
    assert padre["fisico"]["tr_bolsillo"] == cosas["tr_bolsillo"]
    fallecer(p, padre)
    assert p.j.propiedades.count("casa_padres") == 1
    recibo, dinero = copy.deepcopy(f["entregado"]), p.j.dinero
    p.sis.herencias_hogares.preparar()
    C.paso(p, 10.)
    assert f["entregado"] == recibo and p.j.propiedades.count("casa_padres") == 1
    assert p.j.dinero == dinero, "La herencia de una vivienda no inventa un pago."


def test_tutora_herencia_infantil_pasa_a_adultez_con_mejoras_y_contrato(robot):
    p, fs = preparar(robot)
    lid = "casa_tutora_familia"
    p.j.muebles[lid] = ["sofa"]
    p.j.almacen[lid] = {"objetos": [{"id": "reloj", "origen": "guardado"}], "dinero": 7, "sust": {}, "armas": {}}
    p.j.alquiladas[lid] = {"renta": 30, "fianza": 60, "nombre": "Inquilino existente", "prox": p.dia + 7}
    bienes = copy.deepcopy((p.j.muebles[lid], p.j.almacen[lid], p.j.alquiladas[lid]))
    fallecer(p, fs["tutora"])
    assert lid in p.j.propiedades
    assert (p.j.muebles[lid], p.j.almacen[lid], p.j.alquiladas[lid]) == bienes
    recibo = copy.deepcopy(titulo(p, lid)["entregado"])
    terminar_familia(p)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = p.app.partida
    p.sis.herencias_hogares.preparar()
    assert p.j.propiedades.count(lid) == 1 and titulo(p, lid)["entregado"] == recibo
    assert (p.j.muebles[lid], p.j.almacen[lid], p.j.alquiladas[lid]) == bienes


@pytest.mark.parametrize("marca", ["desaparecido", "pendiente", "solo_etiqueta"])
def test_ausencia_o_etiqueta_sin_muerte_canonica_no_hereda(robot, marca):
    p, fs = preparar(robot)
    r = fs["tutora"]
    if marca == "solo_etiqueta":
        r["muerto"] = True
    else:
        r[marca] = r["cuerpo"][marca] = True
    p.sis.herencias_hogares.preparar()
    assert "casa_tutora_familia" not in p.j.propiedades
    assert not titulo(p, "casa_tutora_familia")["entregado"]


def test_centro_de_cuidados_y_domicilio_no_son_propiedad(robot):
    p, fs = preparar(robot)
    r, hospital = fs["tutora"], p.lugares["hospital"]
    r.update(lugar=hospital.id, mapa=hospital.mapa, cuidado={"programa": "residencia"})
    fallecer(p, r)
    assert "casa_tutora_familia" in p.j.propiedades and hospital.id not in p.j.propiedades
    hijo = FC._crear(p, "Familiar sin propiedad", 80, hospital, [C.cuerpo(p)["id"]], "adopcion")
    fallecer(p, hijo)
    assert hospital.id not in p.j.propiedades


def test_muerte_conyuge_antes_del_primer_paso_retiene_puerta_real(robot):
    p, pers, r, l = conyuge(robot)
    lid, puerta = l.id, (l.mapa, l.x, l.y)
    assert not p.j.comunidad.herencias_hogares.get("titulos")
    cuerpo = r["cuerpo"]
    fallecer(p, r)  # Sin preparar el subsistema después de casarse.
    assert r["cuerpo"] is cuerpo and p.j.propiedades.count(lid) == 1
    p.j.pareja = p.j.convive = p.j.convive_casa = ""
    p.mud()["conocidas"].clear()
    p.mud_colocar()
    l = p.lugares[lid]
    assert (l.mapa, l.x, l.y) == puerta and l.tipo == "casa"
    p.j.x, p.j.y = l.x, l.y
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    ML.lugar(p, l)
    assert any(o.texto == "Guardar la partida" for o in p.app.pila[-1].opciones)
    while p.app.pila[-1] is not p:
        p.app.cerrar(p.app.pila[-1])
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = p.app.partida
    assert p.j.propiedades.count(lid) == 1
    assert (p.lugares[lid].mapa, p.lugares[lid].x, p.lugares[lid].y) == puerta
    assert p.lugares[lid].tipo == "casa"


def test_alquiler_real_de_conyuge_no_se_hereda(robot):
    p, _, r, l = conyuge(robot, False)
    fallecer(p, r)
    assert l.id not in p.j.propiedades
    assert l.id not in p.j.comunidad.herencias_hogares["titulos"]


@pytest.mark.parametrize("divorciado", [False, True])
def test_titulo_se_conserva_pero_exconyuge_sin_parentesco_no_hereda(robot, divorciado):
    p, pers, r, l = conyuge(robot)
    p.sis.herencias_hogares.preparar()
    f = titulo(p, l.id)
    p.j.pareja = p.j.convive = p.j.convive_casa = ""
    if divorciado:
        p.relacion(pers["id"])["compromiso"] = ""
    fallecer(p, r)
    assert (l.id in p.j.propiedades) is not divorciado
    assert bool(f["entregado"]) is not divorciado


def miembro_familiar(robot, rol="tutora"):
    p, fs = preparar(robot)
    terminar_familia(p)
    r = fs[rol]
    r["confianza"] = 100
    q = next(a for a, f in p._familia_actores.items() if f is r)
    assert p.sis.nucleo.agregar(q)
    p.j.x, p.j.y = q.x, q.y
    return p, r, q


def test_nucleo_conserva_titulo_tras_muerte_fisica(robot):
    p, r, q = miembro_familiar(robot)
    p.cfg["permitir_trucos"] = False
    C._dano_natural(p, q, q.salud + 10)
    assert q.muerto and r["cuerpo"]["muerto"] and NE.estate(p, q)
    p.sis.herencias_hogares.preparar()
    assert "casa_tutora_familia" not in p.j.propiedades
    assert not titulo(p, "casa_tutora_familia")["entregado"]


def test_nucleo_espiritual_y_cuerpo_historico_no_pierden_titularidad(robot):
    p, r, q = miembro_familiar(robot)
    anterior = copy.deepcopy(r["cuerpo"])
    assert NS.entrar(p, q) and NS.reencarnar(p, q)
    assert r["cuerpo"]["id"] != anterior["id"] and NE.historica(p, anterior)
    anterior["muerto"] = True
    assert not p.sis.herencias_hogares.fallecimiento(anterior)
    p.sis.herencias_hogares.preparar()
    assert "casa_tutora_familia" not in p.j.propiedades
    assert len(p.sis.herencias_hogares.legados(q)) == 1


def ofrecer_legado(robot, p, q):
    l = p.lugares[q.necesidades_lugar]
    ML._casa(p, l)
    elegir(p.app, "Regalos y legados voluntarios con ")
    # El dueño elige entre sus pertenencias reales; la prueba fija su elección.
    elegir(p.app, "Preguntar si quiere hacerte un regalo")
    o = p.sis.nucleo_regalos.oferta
    assert o is not None and o["objeto"]["tipo"] == "legado"
    return o


def test_legado_voluntario_confirma_una_vez_sin_mudar_al_donante(robot, monkeypatch):
    p, r, q = miembro_familiar(robot)
    monkeypatch.setattr(NG.random, "choice", lambda filas: next(d for d in filas if d["tipo"] == "legado"))
    lugar, pose, bienes = r["lugar"], (q.x, q.y), copy.deepcopy(r["fisico"])
    o = ofrecer_legado(robot, p, q)
    assert "casa_tutora_familia" not in p.j.propiedades
    m = p.app.pila[-1]
    callback = next(op.accion for op in m.opciones if op.texto == "Aceptar regalo")
    elegir(p.app, "Aceptar regalo")
    assert p.j.propiedades.count("casa_tutora_familia") == 1
    assert r["lugar"] == lugar and (q.x, q.y) == pose and not q.muerto
    assert r["fisico"] == bienes and NE.miembro(p, q)
    callback()
    assert p.j.propiedades.count("casa_tutora_familia") == 1
    assert NE.ficha(p, q)["regalos"]["entregas"] == 1
    assert not p.sis.herencias_hogares.legados(q)


@pytest.mark.parametrize("cambio", ["escape", "cuerpo", "guardar", "espiritu", "jugador_lejos", "familiar_trasladado"])
def test_legado_pendiente_cancelado_o_de_otro_cuerpo_no_entrega(robot, monkeypatch, cambio):
    p, r, q = miembro_familiar(robot)
    monkeypatch.setattr(NG.random, "choice", lambda filas: next(d for d in filas if d["tipo"] == "legado"))
    o = ofrecer_legado(robot, p, q)
    callback = next(op.accion for op in p.app.pila[-1].opciones if op.texto == "Aceptar regalo")
    if cambio == "escape":
        robot.tecla(pygame.K_ESCAPE)
    elif cambio == "cuerpo":
        C.cuerpo(p)["id"] += ":otro"
    elif cambio == "guardar":
        p.a_dict()
    elif cambio == "espiritu":
        assert NS.entrar(p, q) and NS.reencarnar(p, q)
    elif cambio == "jugador_lejos":
        p.j.x += 20
    else:
        r["lugar"] = "hospital"
        q.necesidades_lugar = "hospital"
    callback()
    assert "casa_tutora_familia" not in p.j.propiedades
    assert not titulo(p, "casa_tutora_familia")["entregado"]


def test_venta_nativa_no_restaurada_por_herencia_ni_guardado(robot):
    p, fs = preparar(robot)
    terminar_familia(p)
    # Una propiedad real declarada por datos para este familiar, con precio nativo.
    l = next(l for l in p.lugares.values() if l.tipo == "casa" and l.id not in p.j.propiedades
             and l.id not in ("casa_padres", "casa_tutora_familia") and int(l.get("precio", 0) or 0) > 0)
    fs["tutora"]["propiedades"].append(l.id)
    p.sis.herencias_hogares.preparar()
    q = next(a for a, r in p._familia_actores.items() if r is fs["tutora"])
    fs["tutora"]["cuerpo"]["ultima_decision"] = "rechaza"  # Este caso prueba el desenlace mortal.
    C._dano_natural(p, q, q.salud + 10)
    assert l.id in p.j.propiedades
    otra = p.lugares["casa_tutora_familia"]
    assert VC.se_vende(p, l) and not VC.motivo(p, l, otra)
    assert VC.vender(p, l, otra)
    saldo, recibo = p.j.dinero, copy.deepcopy(titulo(p, l.id)["entregado"])
    assert l.id not in p.j.propiedades
    p.sis.herencias_hogares.preparar()
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = p.app.partida
    p.sis.herencias_hogares.preparar()
    assert l.id not in p.j.propiedades and p.j.dinero == saldo
    assert titulo(p, l.id)["entregado"] == recibo


def test_compra_remota_y_snapshot_no_despojan_a_titular_nucleo(robot):
    p, r, q = miembro_familiar(robot)
    l = p.lugares["casa_tutora_familia"]
    p.j.dinero = 10000000
    P.menu_inmueble(p, l)
    assert not any(o.texto.startswith("Comprar el inmueble:") for o in p.app.pila[-1].opciones)
    saldo = p.j.dinero
    assert not P.comprar(p, l)
    assert p.j.dinero == saldo and l.id not in p.j.propiedades
    P.cartera(p)["titulos"][l.id] = P.ficha(p, l.id)
    P.aplicar(p)
    assert l.id not in p.j.propiedades and not P.propio(p, l.id)
    assert NE.miembro(p, q) and r["propiedades"] == [l.id]


def test_opcion_pausa_muerte_y_estado_de_titulos_es_del_mundo(robot):
    p, fs = preparar(robot)
    p.cfg["heredar_viviendas_familia"] = False
    fallecer(p, fs["tutora"])
    assert "casa_tutora_familia" not in p.j.propiedades
    p.cfg["heredar_viviendas_familia"] = True
    p.sis.herencias_hogares.preparar()
    assert "casa_tutora_familia" in p.j.propiedades
    mundo = MC.capturar(p.j)
    assert mundo["herencias_hogares"] == p.j.comunidad.herencias_hogares
    viejo = copy.deepcopy(p.j.comunidad.herencias_hogares)
    p.j.comunidad.herencias_hogares = {}
    MC.restaurar(p.j, mundo)
    assert p.j.comunidad.herencias_hogares == viejo


def test_editor_de_propiedad_inicial_y_referencia_inexistente(robot):
    from editor import modelo
    from editor.esquema import ESQUEMAS
    p, _ = preparar(robot)
    campo = next(c for c in ESQUEMAS["familiar_infancia"]["campos"] if c["k"] == "propiedades_iniciales")
    assert campo["t"] == "refs" and campo["ref"] == "lugar"
    crudo = {"infancia_familia": copy.deepcopy(p.datos["infancia_familia"])}
    errores, _ = modelo.comprobar(modelo.Mod.desde_crudo(crudo), modelo.Catalogo())
    assert not errores
    crudo["infancia_familia"][0]["propiedades_iniciales"] = ["casa_que_no_existe"]
    errores, _ = modelo.comprobar(modelo.Mod.desde_crudo(crudo), modelo.Catalogo())
    assert any("casa_que_no_existe" in e for e in errores)


def test_cotitular_nucleo_solo_libera_su_parte_por_consentimiento(robot, monkeypatch):
    p, padre, q = miembro_familiar(robot, "padre")
    madre = next(r for r in FO.registros(p) if r["parentesco"] == "madre")
    actor = next(a for a, r in p._familia_actores.items() if r is madre)
    madre["cuerpo"]["ultima_decision"] = "rechaza"  # Este caso prueba el desenlace mortal.
    C._dano_natural(p, actor, actor.salud + 10)
    assert madre["muerto"] and "casa_padres" not in p.j.propiedades
    monkeypatch.setattr(NG.random, "choice", lambda filas: next(d for d in filas if d["tipo"] == "legado"))
    assert NS.entrar(p, q)
    assert p.sis.herencias_hogares.legados(q), "Un espíritu adulto puede consentir sin perder sus derechos."
    ofrecer_legado(robot, p, q)
    elegir(p.app, "Rechazar regalo")
    assert "casa_padres" not in p.j.propiedades and padre["propiedades"] == ["casa_padres"]
    ofrecer_legado(robot, p, q)
    elegir(p.app, "Aceptar regalo")
    assert p.j.propiedades.count("casa_padres") == 1
    assert padre["lugar"] == "casa_padres" and NE.espiritual(p, q) and not q.muerto


def test_compra_nativa_obsoleta_no_paga_ni_quita_un_titulo_ajeno(robot):
    p, r, q = miembro_familiar(robot)
    l = next(l for l in p.lugares.values() if l.tipo == "casa" and l.id not in p.j.propiedades
             and not FO.es_hogar(p, l) and int(l.get("precio", 0) or 0) > 0)
    p.j.dinero = 10000000
    ML._casa(p, l)
    m = p.app.pila[-1]
    comprar = next(op.accion for op in m.opciones if op.texto.startswith("Comprar por"))
    r["propiedades"].append(l.id)
    p.sis.herencias_hogares.preparar()
    saldo = p.j.dinero
    comprar()
    assert p.j.dinero == saldo and l.id not in p.j.propiedades
    assert p.sis.herencias_hogares.ajena(l.id)


def test_regalos_de_visita_no_abren_todos_los_actores_ocultos(robot):
    p, r, q = miembro_familiar(robot)
    assert not NG.menu(p, q), "La visita requiere su propio contexto; no basta estar en el mapa."
    l = p.lugares[r["lugar"]]
    assert p.sis.nucleo_regalos.menu(q, hogar=l)
    padre = next(a for a, f in p._familia_actores.items() if f["parentesco"] == "padre")
    assert not p.sis.nucleo_regalos._visita_valida(padre)
    p.j.x = l.x + 8
    assert not p.sis.nucleo_regalos.disponible(q)


def test_ingles_real_explica_titulo_y_consentimiento_familiar(robot, monkeypatch):
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    i18n.cargar("en")
    try:
        p, r, q = miembro_familiar(robot)
        ML._casa(p, p.lugares[r["lugar"]])
        menu = p.app.pila[-1]
        fila = next(o for o in menu.opciones if o.texto.startswith("Voluntary gifts and bequests with "))
        assert "same relative at their home" in fila.ayuda and "accept or decline" in fila.ayuda
        elegir(p.app, "Voluntary gifts and bequests with ")
        fila = next(o for o in p.app.pila[-1].opciones if "spare ammunition or their share of a home" in o.ayuda)
        assert "every owner has died or given their share" in fila.ayuda
    finally:
        i18n.cargar("es")
