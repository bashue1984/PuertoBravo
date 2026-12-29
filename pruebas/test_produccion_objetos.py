"""Muestras, dinero, tiempo, capacidades y taller nativo de la producción entre épocas."""
import copy
import json

import pytest

from juego import produccion_objetos as P, produccion_anexos as A, produccion_muestras as M
from juego import empresa_temporal as ET, ciclo_vida as C, epocas, taller_modelos as TM
from pruebas.test_historica import partida, pasado, ir
from pruebas.test_empresa_temporal import poner_carga, contenido


def base(robot, monkeypatch, historica=False):
    p = partida(robot, trucos=False, vida_realista=False, suenos_noche=False, horarios="apagado",
                clientela_negocios="no", produccion_temporal=True)
    if historica:
        pasado(p)
    l = p.lugares["pb1929_casa_familiar" if historica else "casa_abuela"]
    ir(p, l.id)
    if l.id not in p.j.propiedades:
        p.j.propiedades.append(l.id)
    p.j.dinero = 50000
    p.j.veh = None
    p.transicion = p.caida = 0
    for k in ("instalacion_horas", "muestra_horas", "horas_unidad", "banco_horas"):
        monkeypatch.setitem(A.AJ.n, k, 0.02)
    assert P.presente(p, l)
    return p, l


def muestra(p, tipo):
    ident, pieza = poner_carga(p, tipo)
    categoria = "objeto" if tipo == "valor" else tipo
    m = next(x for x in M.muestras(p) if x.categoria == categoria and x.ident == ident)
    return m, pieza


@pytest.mark.parametrize("tipo", ["arma", "objeto", "sustancia", "valor", "producto"])
def test_muestra_real_consumida_una_vez_y_estudio_pagado(robot, monkeypatch, tipo):
    p, l = base(robot, monkeypatch)
    m, pieza = muestra(p, tipo)
    dinero, hora = p.j.dinero, p.reloj
    assert P.introducir(p, l, m)
    assert p.j.dinero == dinero - P._coste_muestra(None, m.categoria)[0]
    assert p.reloj > hora
    assert ET.conocido(p, m.categoria, m.ident, "1929") and ET.conocido(p, m.categoria, m.ident, "presente")
    actual = contenido(p, tipo, m.ident)
    if tipo in ("arma", "valor"):
        assert not actual
    elif tipo == "producto":
        assert actual[0] is pieza and pieza["n"] == 2 and pieza["marca"] == "única"
    else:
        assert actual == 6
    saldo, datos = p.j.dinero, copy.deepcopy(ET.consultar(p))
    assert not P.introducir(p, l, m)
    assert (p.j.dinero, ET.consultar(p)) == (saldo, datos)


@pytest.mark.parametrize("motivo", ["dinero", "distancia", "sin_titulo", "interrumpido", "pausado", "cuerpo", "red"])
def test_intento_fallido_no_cobra_ni_consume_ni_descubre(robot, monkeypatch, motivo):
    p, l = base(robot, monkeypatch)
    m, _ = muestra(p, "objeto")
    if motivo == "dinero":
        p.j.dinero = 0
    elif motivo == "distancia":
        p.j.x += 100
    elif motivo == "sin_titulo":
        p.j.propiedades.remove(l.id)
    elif motivo == "interrumpido":
        monkeypatch.setattr(p, "pasar_horas", lambda h: None)
    elif motivo == "pausado":
        monkeypatch.setattr(p, "ritmo_reloj", lambda: 0)
    elif motivo == "cuerpo":
        def cambiar(h):
            p.j.comunidad.ciclo_vida["jugador"] = copy.deepcopy(C.cuerpo(p))
            p.eventos.emitir("pasar_horas", horas=h, dormir=False)
        monkeypatch.setattr(p, "pasar_horas", cambiar)
    else:
        monkeypatch.setattr(p, "online_activo", lambda: True)
    saldo, objetos = p.j.dinero, copy.deepcopy(p.j.objetos)
    ledger = copy.deepcopy(ET.consultar(p))
    assert not P.introducir(p, l, m)
    assert p.j.dinero == saldo and p.j.objetos == objetos and ET.consultar(p) == ledger


def test_producto_stock_real_y_caducidad_sin_refrescar(robot, monkeypatch):
    p, l = base(robot, monkeypatch)
    m, _ = muestra(p, "producto")
    assert P.introducir(p, l, m)
    assert P.material(p, l, 10)
    antes = A.taller(p, l)["material"]
    assert P.fabricar(p, l, "producto", m.ident, 2)
    d = A.taller(p, l)
    assert d["material"] == antes - A.receta(p, "producto", m.ident)["material"] * 2
    salida = d["stock"][0]
    cad = salida["lote"]["cad"]
    n = p._total(p.j.encima)
    assert P.recoger(p, l, salida)
    assert p._total(p.j.encima) == n + 1 and salida["n"] == 1
    assert next(x for x in p.j.encima if x["id"] == m.ident and x["cad"] == cad)["cad"] == cad
    salida["lote"]["cad"] = p.dia
    p.dia += 1
    assert salida["lote"]["cad"] > 0
    assert not P.recoger(p, l, salida) and salida["n"] == 1


def test_capacidad_real_no_pierde_existencias(robot, monkeypatch):
    p, l = base(robot, monkeypatch)
    m, _ = muestra(p, "valor")
    assert P.introducir(p, l, m) and P.material(p, l, 100)
    assert P.fabricar(p, l, m.categoria, m.ident)
    salida = A.taller(p, l)["stock"][0]
    monkeypatch.setattr(p, "moc_libre", lambda: 0)
    assert not P.recoger(p, l, salida) and salida["n"] == 1
    assert not any(x["id"] == m.ident for x in p.j.mochila)


def test_produccion_interrumpida_no_gasta_material(robot, monkeypatch):
    p, l = base(robot, monkeypatch)
    m, _ = muestra(p, "objeto")
    assert P.introducir(p, l, m) and P.material(p, l, 10)
    antes = copy.deepcopy(A.taller(p, l))
    monkeypatch.setattr(p, "pasar_horas", lambda h: None)
    assert not P.fabricar(p, l, m.categoria, m.ident)
    assert A.taller(p, l) == antes


def test_observador_no_estudia_instala_produce_ni_recoge(robot, monkeypatch):
    p, l = base(robot, monkeypatch)
    m, _ = muestra(p, "objeto")
    assert P.introducir(p, l, m) and P.material(p, l, 10)
    assert P.fabricar(p, l, m.categoria, m.ident)
    salida = A.taller(p, l)["stock"][0]
    assert p.sis.espiritu.desbloquear_1929() and p.sis.espiritu.entrar()
    antes = copy.deepcopy(ET.consultar(p)), p.j.dinero, copy.deepcopy(p.j.objetos)
    assert not P.instalar(p, l, True)
    assert not P.fabricar(p, l, m.categoria, m.ident)
    assert not P.recoger(p, l, salida)
    assert not P.material(p, l, 1)
    assert (ET.consultar(p), p.j.dinero, p.j.objetos) == antes


def test_armas_modernas_se_introducen_y_el_banco_nativo_fabrica(robot, monkeypatch):
    p, l = base(robot, monkeypatch, historica=True)
    ident = "minigun"
    assert ident in p.armas_d and not epocas.se_vende_aqui(p, p.armas_d[ident])
    assert not p.sis.taller_armas.encargar(ident, 1)
    p.j.armas[ident] = {"cargador": 3, "reserva": 7, "desgaste": 45}
    m = next(x for x in M.muestras(p) if x.ident == ident)
    tipo = l.tipo
    assert P.introducir(p, l, m)
    assert l.tipo == tipo and A.anexo_armas(p, l)
    assert p.imp_tuyos("taller_armas").count(l) == 1
    p.imp()["locales"].extend([l.id, l.id])
    assert p.imp_tuyos("taller_armas").count(l) == 1
    assert epocas.se_vende_aqui(p, p.armas_d[ident])
    assert p.sis.taller_armas.encargar(ident, 1)
    p.arm()["material"] = A.AJ.entero("arma_material")
    assert p.sis.taller_armas.fabricar(l, 100)
    assert p.arm()["material"] == 0
    assert p.j.taller_armas.stock[ident] == 1
    assert ident not in p.j.armas
    assert not any(x["id"] == ident for x in TM.modelos())


def test_anexo_remoto_era_real_y_mejora_una_vez(robot, monkeypatch):
    p, l = base(robot, monkeypatch)
    remoto = p.lugares["pb1929_casa_familiar"]
    p.j.propiedades.append(remoto.id)
    assert P.instalar(p, remoto)
    assert A.taller(p, remoto)["epoca"] == "1929"
    assert not A.anexo_armas(p, remoto) and not P.presente(p, remoto)
    assert P.instalar(p, remoto, True)
    saldo = p.j.dinero
    assert not P.instalar(p, remoto, True) and p.j.dinero == saldo
    assert remoto.tipo != "taller_armas"
    assert remoto not in p.imp_tuyos("taller_armas")


def test_guardar_cargar_y_cambio_epoca_conservan_stock_sin_copiar(robot, monkeypatch):
    p, l = base(robot, monkeypatch)
    m, _ = muestra(p, "objeto")
    assert P.introducir(p, l, m) and P.material(p, l, 10)
    assert P.fabricar(p, l, "objeto", m.ident)
    original = copy.deepcopy(ET.consultar(p))
    datos = copy.deepcopy(p.a_dict())
    json.dumps(datos, allow_nan=False)
    p.app.empezar_partida(datos)
    q = robot.p
    assert all(ET.consultar(q)[k] == original[k] for k in ("planos", "talleres"))
    pasado(q)
    assert all(ET.consultar(q)[k] == original[k] for k in ("planos", "talleres"))
    assert ET.conocido(q, "objeto", m.ident)
    assert not P.recoger(q, q.lugares[l.id], ET.consultar(q)["talleres"][l.id]["stock"][0])


def test_menu_cerrado_o_cuerpo_cambiado_no_reutiliza_muestra(robot, monkeypatch):
    p, l = base(robot, monkeypatch)
    m, _ = muestra(p, "objeto")
    menu = P.MenuProduccion(p, l)
    p.app.abrir(menu)
    ops = menu.filas()
    fila = next(o for o in ops if "Introducir una muestra" in o.texto)
    p.app.cerrar(menu)
    antes = copy.deepcopy(p.j.objetos), p.j.dinero, copy.deepcopy(ET.consultar(p))
    fila.accion()
    assert (p.j.objetos, p.j.dinero, ET.consultar(p)) == antes


def test_recetas_y_ajustes_en_esquema_nativo(robot, monkeypatch):
    from editor import modelo
    from juego import cifrado, rutas
    import os
    p, l = base(robot, monkeypatch)
    d = cifrado.leer_json(os.path.join(rutas.DATOS, "produccion_objetos.json"))
    mod = modelo.Mod.desde_crudo(d)
    errores, _ = modelo.comprobar(mod, modelo.Catalogo())
    assert not errores
    assert not any("_extra" in x for filas in mod.secciones.values() for x in filas if isinstance(x, dict))
    p.datos["recetas_produccion_objetos"] = [{"id": "b", "categoria": "objeto", "objeto": "botiquin", "material": 7, "horas": 3}]
    assert A.receta(p, "objeto", "botiquin")["material"] == 7


def test_manos_pies_y_platos_no_son_muestras(robot, monkeypatch):
    p, l = base(robot, monkeypatch)
    p.j.armas["pies"] = {"cargador": 0, "reserva": 0}
    p.j.encima.append({"id": "tomates", "plato": "ensalada", "n": 1, "cad": p.dia + 3})
    assert not any(m.ident in ("punos", "pies") or m.clase == "producto" for m in M.muestras(p))
    assert A.receta(p, "arma", "punos") is None and A.receta(p, "arma", "pies") is None


def test_jetpack_activo_no_se_consume_y_el_ultimo_apagado_pierde_su_fuel(robot, monkeypatch):
    from juego import movilidad_personal as MP
    p, l = base(robot, monkeypatch)
    p.j.objetos["jetpack"] = 1
    estado = MP._estado(p)
    estado["combustible"] = 37.
    m = next(x for x in M.muestras(p) if x.ident == "jetpack")
    estado.update(modo="jetpack", fase="vuelo", alt=5., mapa=p.mundo.id)
    p._movilidad_jugador = p.j
    assert MP.activo(p) and not P.introducir(p, l, m)
    assert p.j.objetos["jetpack"] == 1 and estado["combustible"] == 37.
    estado.update(modo="", fase="tierra", alt=0.)
    assert P.introducir(p, l, m)
    assert not p.j.objetos.get("jetpack") and MP._estado(p)["combustible"] == 0.


def test_instalacion_remota_interrumpida_no_cobra(robot, monkeypatch):
    p, l = base(robot, monkeypatch)
    saldo, ledger = p.j.dinero, copy.deepcopy(ET.consultar(p))
    monkeypatch.setattr(p, "pasar_horas", lambda h: p.eventos.emitir("pasar_horas", horas=h / 2, dormir=False))
    assert not P.instalar(p, l)
    assert p.j.dinero == saldo and ET.consultar(p) == ledger


def test_pasada_nocturna_nativa_no_duplica_anexo_y_conserva_modo_antiguo_en_otros(robot, monkeypatch):
    p, l = base(robot, monkeypatch, historica=True)
    p.cfg["taller_armas_modelos"] = "antes"
    assert P.instalar(p, l, True)
    p.imp()["locales"].extend([l.id, l.id])
    monkeypatch.setattr(p, "arm_riesgo", lambda: 0)
    assert not p.imp_motivo()
    # La escopeta de la época sigue su receta y cola nativas.
    ident = next(m["id"] for m in TM.modelos() if epocas.se_vende_aqui(p, p.armas_d[m["id"]]))
    receta = TM.modelo(ident)
    p.arm()["material"] = receta["material"] * 10
    assert p.sis.taller_armas.encargar(ident, 10)
    p.dia_imperio()
    esperadas = int(p.sis.taller_armas.horas() // receta["horas"])
    assert p.j.taller_armas.stock == {ident: esperadas}
    assert p.j.stats["armas_fabricadas"] == esperadas


@pytest.mark.parametrize("modo", ["red", "sin_titulo", "lejos"])
def test_instalacion_remota_respeta_permiso_y_no_exige_cercania(robot, monkeypatch, modo):
    p, l = base(robot, monkeypatch)
    if modo == "red":
        monkeypatch.setattr(p, "online_activo", lambda: True)
    elif modo == "sin_titulo":
        p.j.propiedades.remove(l.id)
    else:
        p.j.x += 100
    antes, ledger = p.j.dinero, copy.deepcopy(ET.consultar(p))
    if modo == "lejos":
        assert P.instalar(p, l) and not P.presente(p, l)
        assert p.j.dinero == antes - A.AJ.entero("instalacion_precio")
    else:
        assert not P.instalar(p, l) and p.j.dinero == antes and ET.consultar(p) == ledger


def encargo(robot, monkeypatch, destino="taller"):
    p, l = base(robot, monkeypatch)
    assert P.instalar(p, l, True)
    p.j.taller_armas.destino["pistola"] = destino
    p.arm()["material"] = 20
    assert p.sis.taller_armas.encargar("pistola", 1)
    assert not ET.conocido(p, "arma", "pistola")
    return p, l, p.j.taller_armas.cola[0]


@pytest.mark.parametrize("destino", ["taller", "banda"])
def test_encargo_autorizado_produce_y_descubre_mientras_observas(robot, monkeypatch, destino):
    p, l, x = encargo(robot, monkeypatch, destino)
    actor = C.cuerpo(p)["id"]
    assert p.sis.espiritu.desbloquear_1929() and p.sis.espiritu.entrar()
    assert not p.sis.taller_armas.encargar("rifle", 1)
    assert len(p.j.taller_armas.cola) == 1
    assert p.sis.taller_armas.fabricar(l, 100)
    stock = p.j.arsenal.armas if destino == "banda" else p.j.taller_armas.stock
    assert stock["pistola"] == 1 and p.arm()["material"] == 18
    plano = ET.consultar(p)["planos"]["arma"]["pistola"]
    assert plano["actor"] == actor and plano["motivo"] == "encargo"
    assert not p.j.taller_armas.cola


def test_encargo_guardado_se_conserva_y_no_autoriza_filas_copiadas(robot, monkeypatch):
    from juego import empresa_encargos as EC
    p, l, x = encargo(robot, monkeypatch)
    copia = copy.deepcopy(x)
    assert not EC.autorizar(p, copia)
    assert not EC.iniciar(p, copia, l, p.arm()["material"] + 2)
    assert EC.preparar(p, copia, l) is None
    datos = copy.deepcopy(p.a_dict())
    json.dumps(datos, allow_nan=False)
    p.app.empezar_partida(datos)
    q = robot.p
    assert q.j.taller_armas.cola[0] == x
    assert q.sis.espiritu.desbloquear_1929() and q.sis.espiritu.entrar()
    assert q.sis.taller_armas.fabricar(q.lugares[l.id], 100)
    assert ET.conocido(q, "arma", "pistola")


def test_sin_debito_o_salida_real_no_hay_descubrimiento(robot, monkeypatch):
    from juego import empresa_encargos as EC
    p, l, x = encargo(robot, monkeypatch)
    assert not EC.iniciar(p, x, l, p.arm()["material"])
    x["horas"] = TM.modelo("pistola")["horas"]
    assert EC.preparar(p, x, l) is None
    x["horas"] = 0.
    assert p.sis.espiritu.desbloquear_1929() and p.sis.espiritu.entrar()
    monkeypatch.setattr(p.sis.taller_armas, "_cambia", lambda mid, n: None)
    p.sis.taller_armas.fabricar(l, 100)
    assert p.arm()["material"] == 18
    assert not p.j.taller_armas.stock and not ET.conocido(p, "arma", "pistola")


def test_cola_retenida_con_otro_cuerpo_guarda_al_actor_original(robot, monkeypatch):
    p, l, x = encargo(robot, monkeypatch)
    actor = C.cuerpo(p)["id"]
    assert p.sis.espiritu.desbloquear_1929() and p.sis.espiritu.entrar()
    assert p.sis.espiritu.reencarnar()
    assert C.cuerpo(p)["id"] != actor
    assert p.j.taller_armas.cola[0] is x
    assert p.sis.taller_armas.fabricar(l, 100)
    plano = ET.consultar(p)["planos"]["arma"]["pistola"]
    assert plano["actor"] == actor and p.j.taller_armas.stock["pistola"] == 1


def test_recibo_en_curso_no_cruza_cuerpo_y_no_se_repite(robot, monkeypatch):
    from juego import empresa_encargos as EC
    p, l, x = encargo(robot, monkeypatch)
    assert p.sis.espiritu.desbloquear_1929() and p.sis.espiritu.entrar()
    original = p.sis.taller_armas._cambia
    recibos = []
    preparar = EC.preparar

    def capturar(*args):
        r = preparar(*args)
        recibos.append(r)
        return r

    def cambiar(mid, n):
        original(mid, n)
        assert p.sis.espiritu.reencarnar()

    monkeypatch.setattr(EC, "preparar", capturar)
    monkeypatch.setattr(p.sis.taller_armas, "_cambia", cambiar)
    p.sis.taller_armas.fabricar(l, 100)
    assert recibos[0] is not None
    assert p.j.taller_armas.stock["pistola"] == 1
    assert not ET.conocido(p, "arma", "pistola")
    assert not EC.confirmar(p, recibos[0])


@pytest.mark.parametrize("clave,valor", [
    ("horas", True), ("horas", float("nan")), ("horas", 99),
    ("material", None), ("material", 0), ("material", True), ("material", "2"), ("material", 99),
    ("numero", True),
])
def test_unidad_guardada_malformada_no_descubre(robot, monkeypatch, clave, valor):
    from juego import empresa_encargos as EC
    p, l, x = encargo(robot, monkeypatch)
    anterior = p.arm()["material"]
    p.arm()["material"] -= 2
    assert EC.iniciar(p, x, l, anterior)
    x["horas"] = TM.modelo("pistola")["horas"]
    x["empresa_unidad"][clave] = valor
    assert EC.preparar(p, x, l) is None
    assert not ET.conocido(p, "arma", "pistola")


def test_taller_de_otra_epoca_o_ajeno_no_consume_ni_produce(robot, monkeypatch):
    p, l, x = encargo(robot, monkeypatch)
    remoto = p.lugares["pb1929_casa_familiar"]
    p.j.propiedades.append(remoto.id)
    assert P.instalar(p, remoto, True)
    material = p.arm()["material"]
    assert not p.sis.taller_armas.fabricar(remoto, 100)
    assert remoto not in p.imp_tuyos("taller_armas")
    p.j.propiedades.remove(l.id)
    assert not p.sis.taller_armas.fabricar(l, 100)
    assert p.arm()["material"] == material and not p.j.taller_armas.stock
    assert p.j.taller_armas.cola[0] is x and x["hechas"] == 0


def test_arma_introducida_llega_al_npc_por_el_arsenal_real(robot, monkeypatch):
    from pruebas.test_185_foro_1012 import _banda
    p, l = base(robot, monkeypatch, historica=True)
    ident = "minigun"
    p.j.armas[ident] = {"cargador": 1, "reserva": 0}
    m = next(x for x in M.muestras(p) if x.ident == ident)
    assert P.introducir(p, l, m)
    p.j.taller_armas.destino[ident] = "banda"
    p.arm()["material"] = A.AJ.entero("arma_material")
    assert p.sis.taller_armas.encargar(ident, 1)
    assert p.sis.taller_armas.fabricar(l, 100)
    assert p.j.arsenal.armas[ident] == 1
    f = _banda(p)[0]
    assert p.sis.arsenal.dar(f, ident)
    assert p.sis.arsenal.arma_de(f) == ident and ident not in p.j.arsenal.armas
    p.sis.arsenal.meter(ident, n=0, balas=1)
    a, blanco = p.crear_aliado(), p.crear_aliado()
    a.bid, a.de_banda, a.arma = f["id"], True, ident
    blanco.x, blanco.y = a.x + 5, a.y
    # La única bala llegó al armero después de entregar el arma vacía.
    equipo = p.sis.arsenal.equipo(f["id"])
    assert p.sis.arsenal.lleva(equipo, ident) == 0
    dano, sonido, _ = p.sis.arsenal.ataque(a, blanco, 0.1)
    assert (dano, sonido) == (0, "recarga")
    assert p.sis.arsenal.lleva(equipo, ident) == 1 and p.j.arsenal.municion[ident] == 0
    dano, sonido, _ = p.sis.arsenal.ataque(a, blanco, 0.1)
    assert dano > 0 and sonido == p.armas_d[ident]["sonido"]
    assert p.sis.arsenal.lleva(equipo, ident) == 0
    assert p.j.arsenal.municion[ident] == 0
